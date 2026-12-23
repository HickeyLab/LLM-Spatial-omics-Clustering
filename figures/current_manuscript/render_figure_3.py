"""Render B–D from all eligible B004 cells, using the published A and E panels."""

import argparse
import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from hubmap_plot import ELIGIBLE, HERE, LABELS, PALETTE, axes, canvas, heatmap, panel

SOURCE_SHA256 = "a74797c9f1b009e17a73a538c3550dc6c899de8446724ce4060d7a634472f999"
MODELS = ["Argon", "Opus", "Astra", "DeepSeek"]
METHODS = ["Leiden", "PIXIE", "SpatialSort", "FlowSOM"]


def read_tables():
    scores = pd.read_csv(HERE / "figure_3_retained_scores.csv")
    counts = pd.read_csv(HERE / "figure_3d_retained_recall.csv")
    if (len(scores) != 16 or not scores.cells.eq(ELIGIBLE).all()
            or not (scores.retained_cells + scores.excluded_cells).eq(ELIGIBLE).all()
            or not scores.correct.between(0, scores.retained_cells).all()
            or not scores.fixed.between(0, 100).all()
            or not scores.macro_f1.between(0, 1).all()):
        raise ValueError("Inconsistent Figure 3 scores")
    if (set(counts.label) != LABELS or len(counts) != 100
            or not counts.cells.gt(0).all() or not counts.correct.between(0, counts.kept).all()
            or not counts.groupby("label").cells.nunique().eq(1).all()):
        raise ValueError("Inconsistent reference counts")
    leiden = scores[scores.method == "leiden"].set_index("model")
    for key, col in [("cells", "cells"), ("kept", "retained_cells"), ("correct", "correct")]:
        if not counts.groupby("model")[key].sum().equals(leiden[col].sort_index()):
            raise ValueError("Recall counts disagree with Leiden scores")
    # The saved 'recall' field uses only retained cells. All reference cells
    # of each type contribute to the denominator in the primary analysis.
    counts["all_cell_recall"] = 100 * counts.correct / counts.cells
    recall = counts.pivot(index="label", columns="model", values="all_cell_recall")[MODELS]
    return scores, recall.loc[recall.mean(axis=1).sort_values(ascending=False).index]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Figure 3 from 257f3b3")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--recall", type=Path, required=True)
    args = parser.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the published Figure 3 from 257f3b3")
    scores, recall = read_tables()
    fig = canvas(3684)
    for x, letter, metric, limit, title, fmt in [
        (.122, "B", "fixed", 80, "Reference agreement (%)", ".1f"),
        (.617, "C", "macro_f1", .8, "Macro-F1", ".3f"),
    ]:
        panel(fig, x - .112, .19, letter)
        table = scores.pivot(index="model", columns="clustering_method", values=metric)
        heatmap(fig, (x, .239, .345, .147), table.loc[MODELS, METHODS], limit, title, fmt)
    panel(fig, .01, .466, "D")
    ax = axes(fig, .153, .511, .271, .415)
    image = ax.imshow(recall.to_numpy(), aspect="auto", vmin=0, vmax=100, cmap=PALETTE)
    ax.set_xticks(range(4), MODELS)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(recall)), recall.index)
    ax.tick_params(length=0, labelsize=6, pad=3)
    ax.set_xticks(np.arange(5) - .5, minor=True)
    ax.set_yticks(np.arange(len(recall) + 1) - .5, minor=True)
    ax.tick_params(which="minor", length=0)
    ax.grid(which="minor", color="white", lw=.7)
    ax.set_frame_on(False)
    bar = axes(fig, .153, .942, .271, .011)
    fig.colorbar(image, cax=bar, orientation="horizontal").outline.set_visible(False)
    bar.set_xlabel("Recall (%)", fontsize=6)
    bar.tick_params(labelsize=6)
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=440)
    plot = Image.open(buf)
    source = Image.open(args.source)
    assert plot.size == source.size == (3960, 3684)
    for box in [(0, 0, 3960, 680), (1830, 1690, 3960, 3684)]:
        plot.paste(source.crop(box), box)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    plot.save(args.output, dpi=(440, 440))
    recall.to_csv(args.recall)


if __name__ == "__main__":
    main()
