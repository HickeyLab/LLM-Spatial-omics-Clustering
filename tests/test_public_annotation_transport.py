"""Exercise the public OpenAI adapter through the SDK without network access."""

import json
import os
import unittest
from unittest.mock import patch

import httpx
import openai

from llm_spatial_omics_clustering.annotation.transport import OpenAITransport


IDS = ("query_001", "query_002")
PAYLOAD = {
    "markers": ("CD3", "CD20"),
    "measurement_scale": "arcsinh",
    "clusters": [
        {"query_id": IDS[0], "means": (2.0, 1.0), "cluster_id": "local-001"},
        {"query_id": IDS[1], "means": (1.0, 2.0), "cluster_id": "local-002"},
    ],
}
LABELS = ("T cell", "B cell")


class OpenAITransportTests(unittest.TestCase):
    def make_transport(self, handler):
        calls = []

        def mock_send(request):
            calls.append(request)
            return handler(request)

        real_openai = openai.OpenAI

        def make_mock_client(**kwargs):
            kwargs["http_client"].close()
            kwargs["http_client"] = openai.DefaultHttpxClient(
                transport=httpx.MockTransport(mock_send),
                follow_redirects=False,
            )
            return real_openai(**kwargs)

        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_BASE_URL": "https://wrong.example/v1",
        }, clear=True), patch.object(openai, "OpenAI", side_effect=make_mock_client):
            transport = OpenAITransport()
        self.addCleanup(transport._client.close)
        return transport, calls

    def run_response(self, response):
        transport, calls = self.make_transport(lambda _: response)
        result = self.annotate(transport)
        self.assertEqual(len(calls), 1)
        return result, calls[0]

    def annotate(self, transport):
        return transport.annotate(
            model="example-model-snapshot",
            max_output_tokens=256,
            payload=PAYLOAD,
            expected_ids=IDS,
            labels=LABELS,
        )

    def make_response(self, *, rows=None, text=None, status="completed", refusal=False):
        if text is None:
            text = json.dumps({"annotations": [] if rows is None else rows})
        content = (
            {"type": "refusal", "refusal": "withheld synthetic response"}
            if refusal
            else {"type": "output_text", "text": text, "annotations": []}
        )
        return httpx.Response(
            200,
            headers={"x-request-id": "req_fixture"},
            json={
                "object": "response",
                "id": "resp_fixture",
                "created_at": 1700000000,
                "status": status,
                "model": "example-observed-snapshot",
                "output": [
                    {"type": "reasoning", "id": "reasoning_fixture", "summary": []},
                    {
                        "id": "msg_fixture",
                        "role": "assistant",
                        "type": "message",
                        "status": "completed",
                        "content": [content],
                    },
                ],
                "usage": {"input_tokens": 80, "output_tokens": 20, "total_tokens": 100},
            },
        )

    def test_native_direct_request_and_provenance(self):
        result, request = self.run_response(self.make_response(rows=[
            {"query_id": IDS[1], "label_code": 1},
            {"query_id": IDS[0], "label_code": 0},
        ]))
        self.assertEqual(str(request.url), "https://api.openai.com/v1/responses")
        self.assertEqual(request.headers["Authorization"], "Bearer test-key")
        body = json.loads(request.content)
        self.assertEqual(body["model"], "example-model-snapshot")
        self.assertEqual(body["max_output_tokens"], 256)
        self.assertIs(body["store"], False)
        self.assertIs(body["background"], False)
        self.assertIs(body["text"]["format"]["strict"], True)
        self.assertNotIn("local-", body["input"])
        expected_clusters = [
            {"query_id": cluster["query_id"], "means": list(cluster["means"])}
            for cluster in PAYLOAD["clusters"]
        ]
        self.assertEqual(json.loads(body["input"])["clusters"], expected_clusters)
        self.assertEqual(json.loads(body["input"])["labels"], list(LABELS))
        self.assertEqual(result, {
            "outcomes": {
                IDS[0]: {"status": "ok", "label_code": 0},
                IDS[1]: {"status": "ok", "label_code": 1},
            },
            "request_status": "ok",
            "reported_model": "example-observed-snapshot",
            "request_id": "req_fixture",
            "response_id": "resp_fixture",
            "usage": {"input_tokens": 80, "output_tokens": 20, "total_tokens": 100},
        })

    def test_missing_ids_and_invalid_labels_preserve_valid_rows(self):
        for bad, expected in (
            (None, "missing"),
            (True, "invalid"),
            (0.0, "invalid"),
            (2, "invalid"),
            (-1, "invalid"),
            ("T cell", "invalid"),
        ):
            with self.subTest(bad=bad):
                rows = [{"query_id": IDS[0], "label_code": 0}]
                if bad is not None:
                    rows.append({"query_id": IDS[1], "label_code": bad})
                result, _ = self.run_response(self.make_response(rows=rows))
                self.assertEqual(result["request_status"], "invalid")
                self.assertEqual(result["outcomes"], {
                    IDS[0]: {"status": "ok", "label_code": 0},
                    IDS[1]: {"status": expected, "label_code": None},
                })

    def test_duplicate_query_id_is_invalid(self):
        result, _ = self.run_response(self.make_response(rows=[
            {"query_id": IDS[0], "label_code": 0},
            {"query_id": IDS[0], "label_code": 1},
            {"query_id": IDS[1], "label_code": 1},
        ]))
        self.assertEqual(result["request_status"], "invalid")
        self.assertEqual(result["outcomes"][IDS[0]], {"status": "invalid", "label_code": None})
        self.assertEqual(result["outcomes"][IDS[1]], {"status": "ok", "label_code": 1})

    def test_unknown_query_id_and_malformed_json_are_invalid(self):
        cases = (
            self.make_response(rows=[
                {"query_id": IDS[0], "label_code": 0},
                {"query_id": "query_from_unrelated_submission", "label_code": 1},
            ]),
            self.make_response(text='{"annotations": ['),
            self.make_response(text='{"annotations": [], "annotations": []}'),
        )
        for response in cases:
            with self.subTest(response=response):
                result, _ = self.run_response(response)
                self.assertEqual(result["request_status"], "invalid")
                self.assertEqual({row["status"] for row in result["outcomes"].values()}, {"invalid"})

    def test_refusal_incomplete_and_pending_responses(self):
        for response, status in (
            (self.make_response(refusal=True), "refused"),
            (self.make_response(status="incomplete"), "incomplete"),
            (self.make_response(status="queued"), "ambiguous"),
        ):
            with self.subTest(status=status):
                result, _ = self.run_response(response)
                self.assertEqual(result["request_status"], status)
                self.assertEqual({row["status"] for row in result["outcomes"].values()}, {status})
                self.assertEqual(result["response_id"], "resp_fixture")

    def test_http_error_never_retries_and_excludes_provider_body(self):
        for code, expected in (
            (301, "api_error"), (401, "api_error"), (408, "ambiguous"),
            (409, "ambiguous"), (429, "rate_limited"), (500, "ambiguous"),
        ):
            with self.subTest(code=code):
                result, _ = self.run_response(httpx.Response(
                    code,
                    headers={"x-request-id": "req_failure", "Location": "https://wrong.example"},
                    json={"error": {"message": "SYNTHETIC_SENSITIVE_ERROR_BODY"}},
                ))
                self.assertEqual(result["request_status"], expected)
                self.assertEqual(result["request_id"], "req_failure")
                self.assertNotIn("SYNTHETIC_SENSITIVE_ERROR_BODY", json.dumps(result))

    def test_timeout_is_ambiguous_and_does_not_retry(self):
        def handler(request):
            raise httpx.ReadTimeout("fixture timeout", request=request)

        transport, calls = self.make_transport(handler)
        result = self.annotate(transport)
        self.assertEqual(result["request_status"], "ambiguous")
        self.assertEqual(len(calls), 1)

    def test_api_key_is_required(self):
        with patch.dict(os.environ, {"OPENAI_ADMIN_KEY": "test-admin-key"}, clear=True):
            with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
                OpenAITransport()


if __name__ == "__main__":
    unittest.main()
