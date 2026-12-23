"""Join the released final answers to the original B004 prompts, without inference."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/hubmap25/b004/astra63"
FROZEN = ROOT / "data/frozen"


def assignments():
    records = json.loads((FROZEN / "annotation47_results_20261111/accepted_requests.json").read_bytes())
    original = {r["request_id"]: r for r in records["records"] if r["family"] == "openai"}
    answers = json.loads((DATA / "responses.json").read_bytes())
    with (DATA / "requests.csv").open(newline="") as stream:
        attempts = list(csv.DictReader(stream))
    assert Counter(r["outcome"] for r in attempts) == {"accepted": 32, "incomplete": 2}
    accepted = [r for r in attempts if r["outcome"] == "accepted"]
    assert {r["request"] for r in accepted} == set(answers) and len(answers) == 32
    assert {r["source_request"] for r in accepted} == set(original) and len(original) == 32
    result = {}
    for row in accepted:
        key = row["source_request"]
        old = original[key]
        request = FROZEN / "reviewer47_results_20261111/request_bodies" / (key + ".json")
        messages = json.loads(request.read_bytes())["messages"]
        raw = json.dumps(messages, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        assert hashlib.sha256(raw.encode()).hexdigest() == row["messages_sha256"] == old["model_visible_messages_sha256"]
        assert (old["method"], old["arm"]) == (row["method"], row["arm"])
        size = int(row["clusters"])
        assert size == old["expected_n"] == len(old["cluster_ids"])
        assert len(json.loads(messages[1]["content"])["label_dictionary"]) == 28
        answer = json.loads(answers[row["request"]])["a"]
        assert sorted(x["i"] for x in answer) == list(range(size))
        group = result.setdefault((old["method"], old["arm"]), {})
        for item in answer:
            cluster = old["cluster_ids"][item["i"]]
            assert cluster not in group and type(item["l"]) is int and 0 <= item["l"] < 28
            group[cluster] = item["l"]
    assert len(result) == 8 and sum(map(len, result.values())) == 2256
    return result
