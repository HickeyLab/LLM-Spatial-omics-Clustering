"""Draw Figure S8 using the B004 direct 25-label predictions."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from hubmap_plot import ELIGIBLE, HERE, PALETTE, axes, canvas, panel, save

METHODS = {
    "leiden": "Leiden",
    "pixie_tiff": "PIXIE",
    "spatialsort": "SpatialSort",
    "flowsom": "FlowSOM",
}
MODELS = {v: v for v in ["Helium", "Opus", "Astra", "DeepSeek"]}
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
    if (
        not observed.is_unique
        or len(observed) != len(expected)
        or not expected.isin(observed).all()
    ):
        raise ValueError(
            "Expected all 64 model, method and marker representation combinations"
        )
    assert (
        scores.cells.eq(ELIGIBLE).all() and scores.agreement_pct.between(0, 100).all()
    )
    return scores


def draw(scores, output):
    scores = read_scores(scores)
    # Coordinates use the same 3960-pixel print canvas as the other figures.
    width, height = 3960, 1320
    fig = canvas(height, "S8")
    limit = 80
    tables = scores.pivot(index=["model", "method"], columns="arm", values="agreement_pct")
    for index, model in enumerate(MODELS):
        row, col = divmod(index, 2)
        x, y = 335 + col * 1980, 221 + row * 536
        # The two panels in each column share the marker headings.
        heading = y - (100 if row else 198)
        panel(fig, x / width, heading / height, "ABCD"[index])
        fig.text(
            (x + 795) / width, 1 - (heading + 34) / height,
            model, ha="center", va="center",
        )
        ax = axes(fig, x / width, y / height, 1590 / width, 370 / height)
        values = tables.loc[model].loc[list(METHODS), list(ARMS)].to_numpy()
        image = ax.imshow(values, aspect="auto", vmin=0, vmax=limit, cmap=PALETTE)
        ax.set_xticks(range(4), list(ARMS.values()) if row == 0 else [""] * 4)
        ax.xaxis.tick_top()
        ax.set_yticks(range(4), list(METHODS.values()))
        ax.tick_params(length=0, pad=3)
        ax.set_xticks(np.arange(5) - 0.5, minor=True)
        ax.set_yticks(np.arange(5) - 0.5, minor=True)
        ax.tick_params(which="minor", length=0)
        ax.grid(which="minor", color="white", lw=0.9)
        ax.set_frame_on(False)
        for (i, j), value in np.ndenumerate(values):
            ax.text(j, i, f"{value:.1f}", ha="center", va="center")
    bar = axes(fig, 0.385, (height - 147) / height, 0.432, 36 / height)
    fig.colorbar(
        image, cax=bar, orientation="horizontal", ticks=np.arange(0, limit + 1, 20)
    ).outline.set_visible(False)
    fig.text(
        1100 / width, 115 / height, "Reference agreement (%)", ha="center", va="center"
    )
    save(fig, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=HERE / "figure_s8_scores.csv")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    draw(args.scores, args.output)
