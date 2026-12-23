"""Draw Figure S8 using the original B004 predictions rescored with 25 labels."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from hubmap_plot import ELIGIBLE, HERE, PALETTE, axes, canvas, panel, save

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
            or not scores.fixed.between(0, 100).all()
            or not scores.retained.between(0, 100).all()):
        raise ValueError("Invalid retained-cell scores for the 63,862 eligible B004 cells")
    # The plotted score averages the two regions equally. Pooled counts use different weights.
    scores["coverage"] = 100 * scores.retained_cells / scores.cells
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=HERE / "figure_s8_retained_scores.csv")
    parser.add_argument("--output", type=Path, required=True, help="Output PNG pathname")
    args = parser.parse_args()
    scores = read_scores(args.scores)
    fig = canvas(2388)
    for col, (metric, title, limit) in enumerate([
        ("fixed", "Agreement, all eligible cells (%)", 80),
        ("retained", "Agreement, retained cells (%)", 80),
        ("coverage", "Cells retained (%)", 100),
    ]):
        x = .165 + .277 * col
        width = .255
        fig.text(x + width / 2, .988, title, weight="normal", ha="center", va="top", fontsize=6.4)
        tables = scores.pivot(index=["model", "method"], columns="arm", values=metric)
        for row, (model, name) in enumerate(MODELS.items()):
            y = .114 + row * .200
            if col == 0:
                panel(fig, .007, y - .002, "ABCD"[row])
                fig.text(.154, 1 - y + .003, name, ha="right", va="bottom", weight="normal")
            ax = axes(fig, x, y, width, .166)
            values = tables.loc[model].loc[list(METHODS), list(ARMS)].to_numpy()
            image = ax.imshow(values, aspect="auto", vmin=0, vmax=limit, cmap=PALETTE)
            ax.set_xticks(range(4), list(ARMS.values()) if row == 0 else [""] * 4)
            ax.xaxis.tick_top()
            ax.set_yticks(range(4), list(METHODS.values()) if col == 0 else [""] * 4)
            ax.tick_params(length=0, labelsize=6.2, pad=2)
            ax.set_xticks(np.arange(5) - .5, minor=True)
            ax.set_yticks(np.arange(5) - .5, minor=True)
            ax.tick_params(which="minor", length=0)
            ax.grid(which="minor", color="white", lw=.9)
            ax.set_frame_on(False)
            for (i, j), value in np.ndenumerate(values):
                ax.text(j, i, f"{value:.1f}", ha="center", va="center", fontsize=6.5)
        bar = axes(fig, x, .91, width, .015)
        fig.colorbar(image, cax=bar, orientation="horizontal", ticks=np.arange(0, limit + 1, 20)).outline.set_visible(False)
        bar.tick_params(labelsize=6.2)
    save(fig, args.output)


if __name__ == "__main__":
    main()
