"""Render the pooled 25-label Leiden–Opus confusion matrices for Figure S1."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from hubmap_plot import ELIGIBLE, HERE, LABELS, axes, canvas, panel, save


def read_counts(path):
    counts = pd.read_csv(path, index_col=0)
    if (set(counts.index) != LABELS or not counts.index.is_unique
            or list(counts.columns) != [*counts.index, "Outside vocabulary"]):
        raise ValueError("Expected all 25 reference labels and an extra prediction column for Noise")
    values = counts.to_numpy(float)
    if (not np.isfinite(values).all() or (values < 0).any()
            or (values % 1 != 0).any() or values.sum() != ELIGIBLE
            or (values.sum(axis=1) == 0).any()):
        raise ValueError("Expected integer counts for 63,862 cells with all reference labels represented")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts", type=Path, nargs="?", default=HERE / "figure_s1_confusion_counts.csv")
    parser.add_argument("--output", type=Path, required=True, help="Output PNG pathname")
    args = parser.parse_args()
    counts = read_counts(args.counts)
    fractions = 100 * counts.div(counts.sum(axis=1), axis=0)
    fig = canvas(2376)
    for j, (table, title) in enumerate([(counts, "Cell count"), (fractions, "Row fraction (%)")]):
        panel(fig, .006 + j * .498, .01, "AB"[j])
        x = .143 + .495 * j
        ax = axes(fig, x, .13, .348, .605)
        image = ax.imshow(table, aspect="auto", cmap="Reds", vmin=0,
                          vmax=100 if j else counts.to_numpy().max())
        ax.set_xticks(range(len(table.columns)), table.columns, rotation=90)
        ax.set_yticks(range(len(table)), table.index)
        ax.tick_params(length=0, labelsize=5.8)
        ax.set_frame_on(False)
        ax.set_xlabel("Predicted label")
        ax.set_ylabel("Reference label")
        bar = axes(fig, x, .065, .348, .015)
        fig.colorbar(image, cax=bar, orientation="horizontal").outline.set_visible(False)
        bar.set_title(title)
    save(fig, args.output)


if __name__ == "__main__":
    main()
