"""Draw Figure S8 using the original B004 predictions rescored with 25 labels."""

import argparse
from pathlib import Path

import pandas as pd

from hubmap_plot import ELIGIBLE, HERE, canvas, heatmap, panel, save

METHODS = {"leiden": "Leiden", "pixie_tiff": "PIXIE", "spatialsort": "SpatialSort", "flowsom": "FlowSOM"}
MODELS = {"google": "Argon", "anthropic": "Opus", "openai": "Astra", "deepseek": "DeepSeek"}
ARMS = {
    "selected_names": "Selected\nnames",
    "selected_means": "Selected\nmeans",
    "all_means": "All\nmeans",
    "all_means_fractions": "Means +\nfractions",
}


def read_scores(path):
    scores = pd.read_csv(path)
    keys = ["model", "method", "arm"]
    expected = pd.MultiIndex.from_product([MODELS, METHODS, ARMS], names=keys)
    observed = scores.set_index(keys).index
    if not observed.is_unique or len(observed) != len(expected) or not expected.isin(observed).all():
        raise ValueError("Expected all 64 model, method and marker representation combinations")
    if (not scores.cells.eq(ELIGIBLE).all()
            or not scores.retained_cells.between(1, ELIGIBLE).all()
            or not scores.correct.between(0, scores.retained_cells).all()
            or not scores.retained.between(0, 100).all()):
        raise ValueError("Invalid retained-cell scores for the 63,862 eligible B004 cells")
    # The plotted score averages the two regions equally. Pooled counts use different weights.
    return scores.pivot(index=["model", "method"], columns="arm", values="retained")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=HERE / "figure_s8_retained_scores.csv")
    parser.add_argument("--output", type=Path, required=True, help="Output PNG pathname")
    args = parser.parse_args()
    scores = read_scores(args.scores)
    fig = canvas(9 * 440 * 2352 / 3900)
    for j, (model, name) in enumerate(MODELS.items()):
        x = .15 + (j % 2) * .495
        y = .123 + (j // 2) * .466
        panel(fig, x - .136, y - .109, "ABCD"[j])
        fig.text(x + .17, 1 - (y - .079), name, ha="center", weight="normal")
        table = scores.loc[model].loc[list(METHODS), list(ARMS)]
        table = table.rename(index=METHODS, columns=ARMS)
        heatmap(fig, (x, y, .338, .31), table, 80, "Reference agreement (%)" if j > 1 else "", ".1f")
    save(fig, args.output)


if __name__ == "__main__":
    main()
