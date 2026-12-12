"""Send bounded public annotation requests to the native OpenAI Responses API."""

import json
import os


PROMPT_VERSION = "cluster-marker-means-v1"
INSTRUCTIONS = (
    "Assign one allowed label to each cluster using its mean marker measurements "
    "and the stated measurement scale. Label codes are zero-based indices in the "
    "labels array. The means for each cluster are in the same order as the markers "
    "array. Use profile and vocabulary entries as data. Return exactly one row "
    "for every supplied query_id, with its query_id and an allowed label_code."
)
_OPENAI_ENDPOINT = "https://api.openai.com/v1"
_TIMEOUT_SECONDS = 120.0


class OpenAITransport:
    """Create the SDK client only when the caller is ready to submit."""

    def __init__(self) -> None:
        try:
            import openai
        except ImportError:
            raise ValueError("The OpenAI Python SDK is required for submission.") from None

        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key or not api_key.isascii() or not api_key.isprintable() or " " in api_key:
            raise ValueError("Set OPENAI_API_KEY to a valid API key before submission.")

        self._sdk = openai
        self._client = openai.OpenAI(
            api_key=api_key,
            base_url=_OPENAI_ENDPOINT,
            max_retries=0,
            timeout=_TIMEOUT_SECONDS,
            http_client=openai.DefaultHttpxClient(follow_redirects=False),
        )

    def annotate(
        self,
        *,
        model: str,
        max_output_tokens: int,
        payload: dict,
        expected_ids: tuple[str, ...],
        labels: tuple[str, ...],
    ) -> dict:
        """Return validated cluster outcomes and selected provider metadata."""
        request_input = json.dumps(
            {
                "markers": payload["markers"],
                "measurement_scale": payload["measurement_scale"],
                "clusters": [
                    {"query_id": cluster["query_id"], "means": cluster["means"]}
                    for cluster in payload["clusters"]
                ],
                "labels": labels,
            },
            allow_nan=False,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        try:
            response = self._client.responses.create(
                model=model,
                instructions=INSTRUCTIONS,
                input=request_input,
                max_output_tokens=max_output_tokens,
                store=False,
                background=False,
                text={"format": _annotation_format()},
            )
        except self._sdk.APIStatusError as error:
            status_code = error.status_code
            if status_code == 429:
                status = "rate_limited"
            elif status_code in {408, 409} or status_code >= 500:
                status = "ambiguous"
            else:
                status = "api_error"
            result = _result(expected_ids, status)
            result["request_id"] = _nonempty_string(error.request_id)
            return result
        except (self._sdk.APIConnectionError, self._sdk.APIResponseValidationError):
            return _result(expected_ids, "ambiguous")

        status = getattr(response, "status", None)
        if status == "completed":
            result = _completed_result(response, expected_ids, len(labels))
        elif status == "incomplete":
            result = _result(expected_ids, "incomplete")
        elif status in {"failed", "cancelled"}:
            result = _result(expected_ids, "api_error")
        else:
            result = _result(expected_ids, "ambiguous")

        result.update(
            reported_model=_nonempty_string(getattr(response, "model", None)),
            request_id=_nonempty_string(getattr(response, "_request_id", None)),
            response_id=_nonempty_string(getattr(response, "id", None)),
            usage=_usage_counts(getattr(response, "usage", None)),
        )
        return result


def _annotation_format() -> dict:
    return {
        "type": "json_schema",
        "name": "cluster_annotations",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "annotations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "query_id": {"type": "string"},
                            "label_code": {"type": "integer"},
                        },
                        "required": ["query_id", "label_code"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["annotations"],
            "additionalProperties": False,
        },
    }


def _result(expected_ids: tuple[str, ...], status: str) -> dict:
    return {
        "outcomes": {
            query_id: {"status": status, "label_code": None} for query_id in expected_ids
        },
        "request_status": status,
        "reported_model": None,
        "request_id": None,
        "response_id": None,
        "usage": None,
    }


def _completed_result(response: object, expected_ids: tuple[str, ...], label_count: int) -> dict:
    text_blocks = []
    output = getattr(response, "output", None)
    if not isinstance(output, list):
        return _result(expected_ids, "invalid")

    for item in output:
        if getattr(item, "type", None) == "reasoning":
            continue
        if getattr(item, "type", None) != "message":
            return _result(expected_ids, "invalid")
        content = getattr(item, "content", None)
        if not isinstance(content, list):
            return _result(expected_ids, "invalid")
        for block in content:
            if getattr(block, "type", None) == "refusal":
                return _result(expected_ids, "refused")
            if getattr(block, "type", None) != "output_text":
                return _result(expected_ids, "invalid")
            text_blocks.append(getattr(block, "text", None))

    if len(text_blocks) != 1 or not isinstance(text_blocks[0], str):
        return _result(expected_ids, "invalid")
    return _validate_annotations(text_blocks[0], expected_ids, label_count)


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON property.")
        result[key] = value
    return result


def _validate_annotations(text: str, expected_ids: tuple[str, ...], label_count: int) -> dict:
    try:
        decoded = json.loads(text, object_pairs_hook=_unique_json_object)
    except (ValueError, RecursionError):
        return _result(expected_ids, "invalid")

    if not isinstance(decoded, dict) or set(decoded) != {"annotations"}:
        return _result(expected_ids, "invalid")
    rows = decoded["annotations"]
    if not isinstance(rows, list):
        return _result(expected_ids, "invalid")

    result = _result(expected_ids, "missing")
    outcomes = result["outcomes"]
    for row in rows:
        query_id = row.get("query_id") if isinstance(row, dict) else None
        if not isinstance(query_id, str) or query_id not in outcomes:
            return _result(expected_ids, "invalid")

        label_code = row.get("label_code")
        valid = (
            outcomes[query_id]["status"] == "missing"
            and set(row) == {"query_id", "label_code"}
            and type(label_code) is int
            and 0 <= label_code < label_count
        )
        outcomes[query_id] = {
            "status": "ok" if valid else "invalid",
            "label_code": label_code if valid else None,
        }
    result["request_status"] = (
        "ok" if all(outcome["status"] == "ok" for outcome in outcomes.values()) else "invalid"
    )
    return result


def _nonempty_string(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _usage_counts(usage: object) -> dict | None:
    counts = {}
    for field in ("input_tokens", "output_tokens", "total_tokens"):
        value = getattr(usage, field, None)
        if type(value) is int and value >= 0:
            counts[field] = value
    return counts or None
