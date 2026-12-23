"""Rescore the released Table S3 predictions locally. Write CSV to stdout only."""
import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "data/frozen"
BANK = FROZEN / "annotation47_results_20261111"
PROTOCOL = FROZEN / "donor47_results_20261114/scientific_inputs/protocol.json"
PUBLISHED = ROOT / "docs/tables/current_manuscript/Table_S3.csv"
METHODS = {"Leiden": "leiden", "FlowSOM": "flowsom",
           "SpatialSort": "spatialsort", "PIXIE": "pixie_tiff"}
ARMS = ("all_means", "all_means_fractions")
RESTORED = {"ITLN+ Epithelial", "PDPN+ Stromal"}


def mappings():
    protocol = json.loads(PROTOCOL.read_text())
    original = set(json.loads((BANK / "protocol.json").read_text())["ontology"])
    shared = set(protocol["shared23_ontology"])
    lookup = protocol["projection23"]
    excluded = {k for k, v in lookup.items() if v not in shared}
    if set(lookup) != original or excluded != RESTORED | {"Noise"}:
        raise ValueError("Unexpected reference vocabulary")
    old = {k: v for k, v in lookup.items() if v in shared}
    new = {**old, **{name: name for name in RESTORED}}
    if len(set(new.values())) != 25 or len(original) != 28:
        raise ValueError("Unexpected label count")
    return {23: old, 25: new}


def observations():
    # Use the two test regions only, preserving the original cluster IDs.
    counts = defaultdict(Counter)
    with gzip.open(BANK / "reference_cells.csv.gz", "rt", newline="") as data:
        for cell in csv.DictReader(data):
            if cell["split"] == "test":
                for method in METHODS.values():
                    counts[method][cell["File_ID"], cell[method], cell["truth_label"]] += 1
    predictions = defaultdict(dict)
    with (BANK / "cluster_predictions.csv").open(newline="") as data:
        for row in csv.DictReader(data):
            key = row["model"], row["method"], row["arm"]
            if row["cluster_id"] in predictions[key]:
                raise ValueError(f"Duplicate prediction in {key}")
            predictions[key][row["cluster_id"]] = row["pred_label"]
    from b004_astra63 import assignments
    labels = json.loads((BANK / "protocol.json").read_text())["ontology"]
    for (method, arm), calls in assignments().items():
        predictions["GPT-6.3 Astra", method, arm] = {c: labels[l] for c, l in calls.items()}
    return counts, predictions


def score(counts, predictions, mapping):
    totals, retained, correct = Counter(), Counter(), Counter()
    for (region, cluster, reference), n in counts.items():
        if reference not in mapping:
            continue
        totals[region] += n
        prediction = mapping.get(predictions[cluster])
        if prediction is not None:
            retained[region] += n
            if prediction == mapping[reference]:
                correct[region] += n
    if len(totals) != 2 or set(retained) != set(totals):
        raise ValueError("Both test regions must contribute")
    fixed = mean(100 * correct[r] / totals[r] for r in totals)
    conditional = mean(100 * correct[r] / retained[r] for r in totals)
    return sum(totals.values()), fixed, sum(retained.values()), conditional


def preview():
    counts, predictions = observations()
    vocabularies = mappings()
    with PUBLISHED.open(newline="") as data:
        rows = list(csv.reader(data))[1:]
    if len(rows) != 16 or len({tuple(r[:2]) for r in rows}) != 16:
        raise ValueError("Expected all 16 Table S3 comparisons")
    for method, model, *published in rows:
        column = METHODS[method]
        for arm, expected in zip(ARMS, published[:2], strict=True):
            labels = predictions[model, column, arm]
            if not set(labels.values()) <= set(vocabularies[25]) | {"Noise"}:
                raise ValueError("Unknown prediction")
            for size, mapping in vocabularies.items():
                n, fixed, retained, conditional = score(counts[column], labels, mapping)
                if n != {23: 62369, 25: 63862}[size]:
                    raise ValueError("Unexpected test population")
                if size == 25 and f"{conditional:.2f}" != expected:
                    raise ValueError(f"Table S3 mismatch for {method}, {model}, {arm}")
                yield (method, model, arm, size, n, f"{fixed:.6f}",
                       retained, f"{conditional:.6f}")


if __name__ == "__main__":
    results = list(preview())
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("method", "model", "input", "scoring_labels", "eligible_cells",
                     "agreement_pct", "retained_cells", "retained_agreement_pct"))
    writer.writerows(results)
