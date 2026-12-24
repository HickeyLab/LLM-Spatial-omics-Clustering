"""Reproduce Table S8's nine-label sensitivity analysis from aggregate counts."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(filename):
    with (HERE / filename).open(newline="") as stream:
        return list(csv.DictReader(stream))


def score():
    protocol = json.loads((HERE / "shared_label_protocol.json").read_text())
    cohorts = protocol["cohorts"]
    shared = set.intersection(*(set(c["primary_vocabulary"]) for c in cohorts.values()))
    assert len(cohorts) == 2 and sorted(shared) == protocol["shared_labels"]
    assert len(shared) == 9
    counts = rows("shared_label_counts.csv")
    supervised = rows("barrett_tonsil_released_transfer.csv")
    primary = {r["Cohort key"]: r for r in rows("Figure_4C_scores.csv")}
    assert set(cohorts) == {r["cohort"] for r in counts}
    for cohort, record in cohorts.items():
        vocabulary = set(record["primary_vocabulary"])
        assert record["status"] == "completed"
        groups = defaultdict(dict)
        predictions = {}
        for r in counts:
            if r["cohort"] != cohort:
                continue
            k, ref = r["cluster"], r["reference"]
            labels = r["original_astra"], r["nine_label_astra"]
            assert labels[0] in vocabulary and labels[1] in shared
            assert predictions.setdefault(k, labels) == labels
            assert ref in vocabulary and ref not in groups[k] and int(r["cells"]) > 0
            groups[k][ref] = int(r["cells"])
        assert len(groups) == 32
        assert set().union(*groups.values()) == vocabulary
        total = sum(sum(g.values()) for g in groups.values())
        n = sum(g.get(label, 0) for g in groups.values() for label in shared)
        old = sum(g.get(predictions[k][0], 0) for k, g in groups.items())
        hits = sum(g.get(predictions[k][1], 0) for k, g in groups.items())
        assert total == int(primary[cohort]["Cells evaluated"])
        assert f"{100 * old / total:.2f}" == primary[cohort]["Leiden–GPT-6.3 Astra"]
        yield cohort, "Leiden–Astra", n, hits, f"{100 * hits / n:.2f}"
        # All supervised predictions already belong to the intersection, so
        # removing out-of-vocabulary references cannot remove correct calls.
        methods = set()
        for r in supervised:
            if r["cohort"] != cohort:
                continue
            method = r["method"]
            assert method not in methods
            methods.add(method)
            assert int(r["eligible_cells"]) == total and int(r["shared_label_cells"]) == n
            correct = int(r["correct_cells"])
            assert 0 <= correct <= n
            assert f"{100 * correct / total:.2f}" == primary[cohort][method]
            pct = f"{100 * correct / n:.2f}"
            assert pct == r["shared_label_agreement_pct"]
            yield cohort, method, n, correct, pct
        assert len(methods) == 6


if __name__ == "__main__":
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(["cohort", "method", "shared_label_cells", "correct_cells",
                     "reference_agreement_pct"])
    output.writerows(score())
