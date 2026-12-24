"""Join the released final answers to the original B004 prompts, without inference."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/hubmap25/b004/astra63"
FROZEN = ROOT / "data/frozen"
REVIEW = FROZEN / "reviewer47_results_20261111"
CONTROLS = FROZEN / "astra_prompt_controls_results_20261115"


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def _join(original, bodies, prefix, expected):
    answers = json.loads((DATA / (prefix + "responses.json")).read_bytes())
    with (DATA / (prefix + "requests.csv")).open(newline="") as stream:
        attempts = list(csv.DictReader(stream))
    assert Counter(r["outcome"] for r in attempts) == expected
    accepted = [r for r in attempts if r["outcome"] == "accepted"]
    assert {r["request"] for r in accepted} == set(answers) and len(answers) == len(accepted)
    assert {r["source_request"] for r in accepted} == set(original) and len(original) == len(accepted)
    labels = json.loads((DATA.parents[1] / "labels.json").read_bytes())["original"]
    assert len(labels) == 28
    result = {}
    for row in accepted:
        key = row["source_request"]
        old = original[key]
        if key in bodies:
            body = bodies[key]
            assert digest(body) == old["native_body_sha256"]
        else:
            body = json.loads((REVIEW / "request_bodies" / (key + ".json")).read_bytes())
            assert digest(body["messages"]) == old["model_visible_messages_sha256"]
        messages = body["messages"]
        assert digest(messages) == row["messages_sha256"]
        assert (old["method"], old["arm"]) == (row["method"], row["arm"])
        size = int(row["clusters"])
        assert size == old["expected_n"] == len(old["cluster_ids"])
        prompt = json.loads(messages[1]["content"])
        assert prompt["label_dictionary"] == {str(i): v for i, v in enumerate(labels)}
        assert prompt["query_case_ids"] == list(range(size))
        answer = json.loads(answers[row["request"]])["a"]
        assert sorted(x["i"] for x in answer) == list(range(size))
        group = result.setdefault((old["method"], old["arm"]), {})
        for item in answer:
            cluster = old["cluster_ids"][item["i"]]
            assert cluster not in group and type(item["l"]) is int and 0 <= item["l"] < 28
            group[cluster] = item["l"]
    return result


def assignments():
    """Both all-marker inputs, including the blinded baseline in Table S5."""
    records = json.loads((FROZEN / "annotation47_results_20261111/accepted_requests.json").read_bytes())
    original = {r["request_id"]: r for r in records["records"] if r["family"] == "openai"}
    result = _join(original, {}, "", {"accepted": 32, "incomplete": 2})
    assert len(result) == 8 and sum(map(len, result.values())) == 2256
    return result


def control_assignments():
    """Selected names and means in Figure S8C and the two Leiden prompt controls."""
    records = json.loads((REVIEW / "accepted_requests.json").read_bytes())["records"]
    original = {r["request_id"]: r for r in records
                if r["family"] == "openai" and r["arm"] in ("selected_names", "selected_means")}
    controls = json.loads((CONTROLS / "requests.json").read_bytes())
    original.update({r["request_id"]: r for r in controls})
    with (CONTROLS / "requests.jsonl").open() as stream:
        bodies = {r["custom_id"]: r["body"] for r in map(json.loads, stream)}
    assert set(bodies) == {r["request_id"] for r in controls} and len(bodies) == 8
    result = _join(original, bodies, "control_", {"accepted": 40})
    assert len(result) == 10 and sum(map(len, result.values())) == 2856
    return result
