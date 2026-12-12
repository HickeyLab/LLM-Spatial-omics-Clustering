"""Prepare, submit, and recover a local annotation run."""

from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile
from uuid import uuid4

from .profiles import load_csv, load_h5ad
from .transport import INSTRUCTIONS, PROMPT_VERSION, OpenAITransport


DEFAULT_MODEL = "gpt-6.1-terra"
FORMAT_VERSION = 1
MAX_PAYLOAD_BYTES = 160_000
FINAL_FAILURES = {"ambiguous", "unresolved", "api_error", "refused", "incomplete"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n"


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _file_digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


@contextmanager
def _atomic_writer(path):
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
    ) as handle:
        temporary = Path(handle.name)
        try:
            yield handle
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def _write_json(path, value):
    with _atomic_writer(path) as handle:
        handle.write(_json(value))


def _validate_text(value, name, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{name} must contain 1 to {maximum} characters")
    if any(ord(character) < 32 for character in value):
        raise ValueError(f"{name} cannot contain control characters")


def _load_labels(path):
    raw = path.read_bytes()
    labels = json.loads(raw)
    if not isinstance(labels, list) or not 2 <= len(labels) <= 256:
        raise ValueError("provide a JSON array of 2 to 256 labels")
    for label in labels:
        _validate_text(label, "label", 200)
    if len({label.strip().casefold() for label in labels}) != len(labels):
        raise ValueError("labels must be distinct, ignoring case and surrounding spaces")
    return labels, hashlib.sha256(raw).hexdigest()


def _read_profiles(path, cluster_key, layer):
    suffix = path.suffix.lower()
    if suffix == ".csv":
        if cluster_key is not None or layer is not None:
            raise ValueError("omit --cluster-key and --layer for CSV input")
        return load_csv(path), {"format": "csv", "aggregation": "provided marker means"}
    if suffix != ".h5ad":
        raise ValueError("input must use the .csv or .h5ad extension")
    if not cluster_key or not layer:
        raise ValueError("AnnData input requires --cluster-key and --layer (X or a named layer)")
    metadata = {
        "format": "h5ad",
        "cluster_key": cluster_key,
        "layer": layer,
        "aggregation": "arithmetic mean of selected values by cluster",
    }
    return load_h5ad(path, cluster_key=cluster_key, layer=layer), metadata


def _batch_payloads(profiles, scale, labels, batch_size):
    clusters = [
        {"query_id": f"q{index:06d}", "means": means}
        for index, means in enumerate(profiles.means, start=1)
    ]
    payloads = []
    for start in range(0, len(clusters), batch_size):
        payload = {
            "markers": profiles.markers,
            "measurement_scale": scale,
            "clusters": clusters[start : start + batch_size],
        }
        if len(_json({"profiles": payload, "labels": labels}).encode("utf-8")) > MAX_PAYLOAD_BYTES:
            raise ValueError("a prepared request exceeds 160 kB; use a smaller --batch-size")
        payloads.append(payload)
    return payloads, dict(zip((row["query_id"] for row in clusters), profiles.cluster_ids, strict=True))


def prepare(
    source, label_file, directory, *, scale, model, cluster_key=None, layer=None,
    batch_size=25, max_requests=40, max_output_tokens=2048,
):
    """Write a reviewable plan and create a new run without contacting OpenAI."""
    _validate_text(scale, "measurement scale", 200)
    _validate_text(model, "model", 100)
    for name, value, minimum, maximum in (
        ("batch size", batch_size, 1, 50),
        ("request limit", max_requests, 1, 200),
        ("output token limit", max_output_tokens, 256, 8192),
    ):
        if not minimum <= value <= maximum:
            raise ValueError(f"{name} must be between {minimum} and {maximum}")
    labels, labels_sha = _load_labels(label_file)
    source_sha = _file_digest(source)
    profiles, input_metadata = _read_profiles(source, cluster_key, layer)
    if _file_digest(source) != source_sha:
        raise ValueError("the input file changed during preparation; prepare it again")

    payloads, cluster_ids = _batch_payloads(profiles, scale, labels, batch_size)
    if len(payloads) > max_requests:
        raise ValueError(f"the input needs {len(payloads)} requests, above the limit of {max_requests}")
    preview = {
        "provider": "openai",
        "api": "responses",
        "model": model,
        "prompt_version": PROMPT_VERSION,
        "instructions": INSTRUCTIONS,
        "labels": labels,
        "cluster_count": len(cluster_ids),
        "prepared_request_count": len(payloads),
        "max_requests": max_requests,
        "max_output_tokens_per_request": max_output_tokens,
        "store": False,
        "requests": payloads,
    }
    state = {
        "schema_version": FORMAT_VERSION,
        "run_id": str(uuid4()),
        "created_at": _now(),
        "input": {
            **input_metadata,
            "sha256": source_sha,
            "labels_sha256": labels_sha,
            "measurement_scale": scale,
            "markers": list(profiles.markers),
        },
        "preview_sha256": _digest(preview),
        "cluster_ids": cluster_ids,
        "requests": [
            {"id": f"request-{index:04d}", "status": "pending", "attempts": [], "outcomes": {}}
            for index in range(1, len(payloads) + 1)
        ],
    }
    directory.mkdir()
    _write_json(directory / "preview.json", preview)
    _save(directory, state, preview)
    return preview


@contextmanager
def _locked(directory):
    if not (directory / "run.json").is_file():
        raise ValueError("choose an existing run directory that contains run.json")
    connection = sqlite3.connect(directory / ".lock.sqlite3", timeout=0)
    try:
        try:
            connection.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise ValueError("another command is using this run directory") from None
            raise
        yield
    finally:
        connection.close()


def _load(directory):
    state = json.loads((directory / "run.json").read_text(encoding="utf-8"))
    preview = json.loads((directory / "preview.json").read_text(encoding="utf-8"))
    if state["schema_version"] != FORMAT_VERSION:
        raise ValueError("this version cannot open the recorded run format")
    if _digest(preview) != state["preview_sha256"]:
        raise ValueError("preview.json changed after preparation; restore it or prepare a new run")
    if preview["prompt_version"] != PROMPT_VERSION or preview["instructions"] != INSTRUCTIONS:
        raise ValueError("use the version that prepared this run to submit or reconcile it")
    return state, preview


def _save(directory, state, preview):
    _write_json(directory / "run.json", state)
    labels = preview["labels"]
    with _atomic_writer(directory / "annotations.csv") as handle:
        writer = csv.writer(handle)
        writer.writerow(("cluster_id", "label", "status"))
        for request, payload in zip(state["requests"], preview["requests"], strict=True):
            for cluster in payload["clusters"]:
                query_id = cluster["query_id"]
                outcome = request["outcomes"].get(query_id, {})
                label_code = outcome.get("label_code")
                label = labels[label_code] if label_code is not None else ""
                writer.writerow(
                    (state["cluster_ids"][query_id], label, outcome.get("status", request["status"]))
                )


def _attempt_count(state):
    return sum(len(request["attempts"]) for request in state["requests"])


def _status(state):
    return {request["id"]: request["status"] for request in state["requests"]}


def submit(directory, *, transport_factory=OpenAITransport):
    """Send pending requests once, or resume after a confirmed rate-limit rejection."""
    with _locked(directory):
        state, preview = _load(directory)
        requests = state["requests"]
        if any(request["status"] in ("sending", "ambiguous") for request in requests):
            raise ValueError("resolve requests with an uncertain outcome before submitting again")
        candidates = [
            (request, payload)
            for request, payload in zip(requests, preview["requests"], strict=True)
            if request["status"] in ("pending", "rate_limited")
        ]
        if not candidates:
            _save(directory, state, preview)
            return _status(state)
        if _attempt_count(state) + len(candidates) > preview["max_requests"]:
            raise ValueError("sending the remaining requests would exceed this run's attempt limit")

        transport = transport_factory()
        for request, payload in candidates:
            attempt = {"started_at": _now()}
            request["attempts"].append(attempt)
            request["status"] = "sending"
            request["outcomes"] = {}
            _save(directory, state, preview)

            result = transport.annotate(
                model=preview["model"],
                max_output_tokens=preview["max_output_tokens_per_request"],
                payload=payload,
                expected_ids=tuple(cluster["query_id"] for cluster in payload["clusters"]),
                labels=tuple(preview["labels"]),
            )
            request["status"] = result["request_status"]
            request["outcomes"] = result["outcomes"]
            attempt.update({key: value for key, value in result.items() if key != "outcomes"})
            attempt["finished_at"] = _now()
            _save(directory, state, preview)
            if request["status"] in FINAL_FAILURES or request["status"] == "rate_limited":
                break
        return _status(state)


def reconcile(directory, request_id, *, resolution):
    """Record an operator's reconciliation without making an API request."""
    with _locked(directory):
        state, preview = _load(directory)
        request = next((item for item in state["requests"] if item["id"] == request_id), None)
        if request is None or request["status"] not in ("sending", "ambiguous"):
            raise ValueError("choose a request in the sending or ambiguous state")
        if resolution not in ("confirmed-not-processed", "close-unresolved"):
            raise ValueError("choose a supported reconciliation outcome")
        request["attempts"][-1]["resolution"] = resolution
        request["attempts"][-1]["resolved_at"] = _now()
        request["status"] = "pending" if resolution == "confirmed-not-processed" else "unresolved"
        request["outcomes"] = {}
        _save(directory, state, preview)
        return _status(state)
