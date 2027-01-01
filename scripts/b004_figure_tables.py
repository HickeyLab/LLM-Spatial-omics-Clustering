"""Generate historical tables for Figures 3, S2, S7 and S8 from the B004 annotation replay."""

import argparse
import csv
from pathlib import Path
from statistics import mean

FAMILY = {"openai": "Astra", "anthropic": "Opus", "google": "Argon", "deepseek": "DeepSeek"}
FULL = {"Astra": "GPT-6.3 Astra", "Opus": "Claude Opus 5.5", "Argon": "Gemini 4 Argon",
        "DeepSeek": "DeepSeek V4.1 Flash 1017"}
METHOD = {"leiden": "Leiden", "flowsom": "FlowSOM", "spatialsort": "SpatialSort", "pixie_tiff": "PIXIE"}
ARM = "all_means_fractions"


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def generate(source, out):
    out.mkdir(parents=True, exist_ok=True)
    records = read(source / "annotations.csv")
    all_scores = [r for r in records if r["model"] in FAMILY and r["arm"] == ARM]
    assert len(all_scores) == len({(r["method"], r["model"]) for r in all_scores}) == 16
    assert all(int(r["cells"]) == 63862 for r in all_scores)
    save(out / "figure_3bc_deepseek_scores.csv", [r for r in all_scores if r["model"] == "deepseek"])

    def display(r):
        return dict(r, model=FAMILY[r["model"]],
                    excluded_cells=int(r["cells"]) - int(r["retained_cells"]), clustering_method=METHOD[r["method"]])

    scores = [display(r) for r in all_scores]
    regional = [display(r) for r in read(source / "annotation_fields.csv")
                if r["model"] in FAMILY and r["arm"] == ARM]
    for score in scores:
        pair = [r for r in regional if (r["method"], r["model"]) == (score["method"], score["model"])]
        assert len(pair) == len({r["field"] for r in pair}) == 2
        assert sum(int(r["retained_cells"]) for r in pair) == int(score["retained_cells"])
        for key in ("retained", "retained_macro_f1", "fixed", "macro_f1", "bound"):
            assert abs(mean(float(r[key]) for r in pair) - float(score[key])) < 1e-10
    save(out / "figure_3_retained_scores.csv", scores)
    save(out / "figure_3_retained_scores_by_region.csv", regional)

    recall = [dict(r, model=FAMILY[r["model"]], recall_pct=100 * float(r["recall"]))
              for r in read(source / "recall.csv")
              if r["method"] == "leiden" and r["model"] in FAMILY and r["arm"] == ARM]
    assert len(recall) == 100 and all(int(r["kept"]) > 0 for r in recall)
    matrix = {}
    for r in recall:
        matrix.setdefault(r["label"], {})[r["model"]] = r["recall_pct"]
    assert len(matrix) == 25 and all(set(v) == set(FULL) for v in matrix.values())
    ordered = sorted(matrix, key=lambda k: (-mean(matrix[k].values()), k))
    save(out / "figure_3d_retained_recall.csv", recall)
    save(out / "figure_3d_leiden_recall.csv",
         [dict(label=k, **dict(sorted(matrix[k].items()))) for k in ordered])

    coverage = read(source / "coverage.csv")
    regions = {"768b7adb649959b6a4e354867595032d": "Transverse colon",
               "8da8f27977d946b8c912d42c8827b55c": "Mid-jejunum"}
    assert len(coverage) == 8
    save(out / "figure_s2_coverage.csv", [dict(r, region=regions[r["field"]]) for r in coverage])
    marker = [r for r in records if r["model"] in FAMILY and
              r["arm"] in ("selected_names", "selected_means", "all_means", ARM)]
    assert len(marker) == 64
    save(out / "figure_s8_retained_scores.csv", marker)

    components = []
    for i, row in enumerate(sorted(scores, key=lambda r: -float(r["fixed"])), 1):
        agreement, bound = float(row["fixed"]), float(row["bound"])
        assert 0 <= agreement <= bound <= 100
        components.append(dict(display_rank=i, method=row["clustering_method"], model=FULL[row["model"]],
                               prediction_source="GPT-6.3 Astra rerun" if row["model"] == "Astra" else "Archived prediction", reference_agreement_pct=agreement,
                               cluster_majority_upper_bound_pct=bound, gap_to_upper_bound_pct=bound-agreement,
                               minimum_disagreement_pct=100-bound))
    save(out / "figure_s7_agreement_components.csv", components)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="25-label output of rescore_b004.py")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    generate(args.source, args.out)
