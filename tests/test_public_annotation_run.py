"""Exercise local annotation state and recovery with a mocked transport."""

from contextlib import closing, redirect_stderr, redirect_stdout
import csv
import hashlib
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from llm_spatial_omics_clustering.annotation import cli, run


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "annotation"
PROFILES = EXAMPLE / "cluster_profiles.csv"
LABELS = EXAMPLE / "labels.json"
REQUEST = "request-0001"


def transport_result(status, query_ids, **provenance):
    return {
        "request_status": status,
        "outcomes": {
            query_id: {"status": status, "label_code": index if status == "ok" else None}
            for index, query_id in enumerate(query_ids)
        },
        **provenance,
    }


def annotate_success(*, expected_ids, **_):
    return transport_result(
        "ok", expected_ids, reported_model="test-model-snapshot", request_id="req_fixture",
        response_id="resp_fixture", usage={"input_tokens": 80, "output_tokens": 21},
    )


class AnnotationRunTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.directory = self.base / "run"

    def prepare(self, **options):
        return run.prepare(
            PROFILES, LABELS, self.directory, scale="example scale", model="test-model", **options
        )

    def read_json(self, filename):
        return json.loads((self.directory / filename).read_text(encoding="utf-8"))

    def rows(self):
        with (self.directory / "annotations.csv").open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_cli_prepare_needs_no_credentials_and_submit_needs_confirmation(self):
        arguments = [
            "prepare", str(PROFILES), "--labels", str(LABELS), "--output",
            str(self.directory), "--scale", "example scale",
        ]
        with patch.dict(os.environ, {}, clear=True), redirect_stdout(StringIO()):
            with patch.object(cli, "submit") as submit:
                self.assertEqual(cli.main(arguments), 0)
                with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as refused:
                    cli.main(["submit", str(self.directory)])
                self.assertEqual(refused.exception.code, 2)
                submit.assert_not_called()
        preview = self.read_json("preview.json")
        self.assertFalse(preview["store"])
        self.assertEqual(preview["cluster_count"], 3)
        self.assertEqual([row["status"] for row in self.rows()], ["pending"] * 3)
        self.assertNotIn('"007"', json.dumps(preview))

    @unittest.skipUnless(importlib.util.find_spec("anndata"), "optional AnnData dependencies")
    def test_paired_csv_and_h5ad_have_identical_provider_previews(self):
        self.prepare()
        h5ad_file = self.base / "profile.h5ad"
        runpy.run_path(str(EXAMPLE / "make_example_h5ad.py"))["write_example"](h5ad_file)
        run.prepare(
            h5ad_file, LABELS, self.base / "h5ad-run", scale="example scale",
            model="test-model", cluster_key="cluster", layer="processed",
        )
        other = json.loads((self.base / "h5ad-run" / "preview.json").read_text(encoding="utf-8"))
        self.assertEqual(self.read_json("preview.json"), other)

    def test_mocked_run_maps_labels_and_records_provenance(self):
        self.prepare()
        provider = Mock()
        provider.annotate.side_effect = annotate_success
        factory = Mock(return_value=provider)
        self.assertEqual(run.submit(self.directory, transport_factory=factory), {REQUEST: "ok"})
        provider.annotate.assert_called_once()
        call = provider.annotate.call_args.kwargs
        self.assertEqual(call["expected_ids"], ("q000001", "q000002", "q000003"))
        self.assertEqual(call["model"], "test-model")
        self.assertEqual(call["labels"], ("T cell", "B cell", "Myeloid cell"))
        self.assertEqual(self.rows(), [
            {"cluster_id": "007", "label": "T cell", "status": "ok"},
            {"cluster_id": "12", "label": "B cell", "status": "ok"},
            {"cluster_id": "04", "label": "Myeloid cell", "status": "ok"},
        ])

        state = self.read_json("run.json")
        self.assertEqual(state["input"]["sha256"], hashlib.sha256(PROFILES.read_bytes()).hexdigest())
        attempt = state["requests"][0]["attempts"][0]
        self.assertEqual(attempt["reported_model"], "test-model-snapshot")
        self.assertEqual(attempt["request_id"], "req_fixture")
        self.assertEqual(attempt["response_id"], "resp_fixture")
        self.assertEqual(attempt["usage"], {"input_tokens": 80, "output_tokens": 21})
        factory.reset_mock()
        self.assertEqual(run.submit(self.directory, transport_factory=factory), {REQUEST: "ok"})
        factory.assert_not_called()

    def test_interruption_holds_the_reserved_request_until_reconciled(self):
        self.prepare(max_requests=2)
        provider = Mock()
        provider.annotate.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            run.submit(self.directory, transport_factory=lambda: provider)
        interrupted = self.read_json("run.json")["requests"][0]
        self.assertEqual(interrupted["status"], "sending")
        self.assertEqual(len(interrupted["attempts"]), 1)
        self.assertEqual([row["status"] for row in self.rows()], ["sending"] * 3)

        factory = Mock(return_value=provider)
        with self.assertRaisesRegex(ValueError, "uncertain outcome"):
            run.submit(self.directory, transport_factory=factory)
        factory.assert_not_called()
        run.reconcile(self.directory, REQUEST, resolution="confirmed-not-processed")
        provider.annotate.side_effect = annotate_success
        self.assertEqual(run.submit(self.directory, transport_factory=factory), {REQUEST: "ok"})
        attempts = self.read_json("run.json")["requests"][0]["attempts"]
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0]["resolution"], "confirmed-not-processed")

    def test_operator_can_close_ambiguous_request_without_resending_it(self):
        self.prepare(batch_size=2, max_requests=2)
        provider = Mock()
        provider.annotate.side_effect = lambda *, expected_ids, **_: transport_result(
            "ambiguous", expected_ids
        )
        factory = Mock(return_value=provider)
        self.assertEqual(
            run.submit(self.directory, transport_factory=factory),
            {REQUEST: "ambiguous", "request-0002": "pending"},
        )
        factory.reset_mock()
        with self.assertRaisesRegex(ValueError, "uncertain outcome"):
            run.submit(self.directory, transport_factory=factory)
        factory.assert_not_called()
        self.assertEqual(
            run.reconcile(self.directory, REQUEST, resolution="close-unresolved"),
            {REQUEST: "unresolved", "request-0002": "pending"},
        )
        provider.annotate.reset_mock()
        provider.annotate.side_effect = annotate_success
        self.assertEqual(
            run.submit(self.directory, transport_factory=factory),
            {REQUEST: "unresolved", "request-0002": "ok"},
        )
        provider.annotate.assert_called_once()
        self.assertEqual(provider.annotate.call_args.kwargs["expected_ids"], ("q000003",))
        self.assertEqual([row["status"] for row in self.rows()], ["unresolved", "unresolved", "ok"])

    def test_rate_limit_resume_skips_completed_requests_and_counts_attempts(self):
        self.prepare(batch_size=1, max_requests=4)
        provider = Mock()
        provider.annotate.side_effect = [
            transport_result("ok", ("q000001",)),
            transport_result("rate_limited", ("q000002",)),
            transport_result("ok", ("q000002",)),
            transport_result("ok", ("q000003",)),
        ]
        self.assertEqual(
            run.submit(self.directory, transport_factory=lambda: provider),
            {REQUEST: "ok", "request-0002": "rate_limited", "request-0003": "pending"},
        )
        self.assertEqual(
            run.submit(self.directory, transport_factory=lambda: provider),
            {REQUEST: "ok", "request-0002": "ok", "request-0003": "ok"},
        )
        self.assertEqual(
            [call.kwargs["expected_ids"] for call in provider.annotate.call_args_list],
            [("q000001",), ("q000002",), ("q000002",), ("q000003",)],
        )
        requests = self.read_json("run.json")["requests"]
        self.assertEqual([len(item["attempts"]) for item in requests], [1, 2, 1])

    def test_tampered_preview_and_exhausted_budget_block_transport(self):
        with self.assertRaisesRegex(ValueError, "above the limit"):
            self.prepare(batch_size=1, max_requests=2)
        self.assertFalse(self.directory.exists())

        self.prepare(max_requests=1)
        original = (self.directory / "preview.json").read_bytes()
        preview = json.loads(original)
        preview["model"] = "changed-model"
        (self.directory / "preview.json").write_text(json.dumps(preview), encoding="utf-8")
        factory = Mock()
        with self.assertRaisesRegex(ValueError, "preview.json changed"):
            run.submit(self.directory, transport_factory=factory)
        factory.assert_not_called()

        (self.directory / "preview.json").write_bytes(original)
        provider = Mock()
        provider.annotate.side_effect = lambda *, expected_ids, **_: transport_result(
            "rate_limited", expected_ids
        )
        run.submit(self.directory, transport_factory=lambda: provider)
        with self.assertRaisesRegex(ValueError, "attempt limit"):
            run.submit(self.directory, transport_factory=factory)
        factory.assert_not_called()

    def test_another_submit_cannot_use_the_same_run_during_a_request(self):
        self.prepare()
        with closing(sqlite3.connect(self.directory / ".lock.sqlite3")) as lock:
            lock.execute("BEGIN EXCLUSIVE")
            factory = Mock()
            with self.assertRaisesRegex(ValueError, "another command"):
                run.submit(self.directory, transport_factory=factory)
            factory.assert_not_called()
