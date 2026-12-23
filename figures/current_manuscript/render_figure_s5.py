"""Draw Figure S5B–C from the 25-label paired Leiden compensation results."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from hubmap_plot import HERE, LABELS, axes, canvas, heatmap, panel, save

METHODS = ["CellSAM", "Mesmer", "InstanSeg", "CellposeCyto3", "CellposeSAM", "MicroSAM"]


def load_panels(args):
    regions = pd.read_csv(args.regions).pivot(index="region", columns="method", values="mean")
    intervals = pd.read_csv(args.intervals).set_index("method")
    scores = pd.read_csv(args.cell_types)
    types = scores.pivot(index="label", columns="method", values="mean")
    if (not intervals.index.is_unique or len(regions) != 8 or set(types.index) != LABELS
            or any(set(cols) != set(METHODS) for cols in [regions.columns, intervals.index, types.columns])
            or not scores["size"].between(1, 8).all() or not intervals["n"].eq(25).all()):
        raise ValueError("Expected six methods, eight paired regions and 25 reference labels")
    if not all(np.isfinite(t.to_numpy()).all() for t in [regions, intervals, types]):
        raise ValueError("Missing or invalid compensation scores")
    if not np.allclose(regions.mean(), intervals.loc[regions.columns, "mean"], rtol=0, atol=1e-10):
        raise ValueError("Regional averages differ from the supplied bootstrap summaries")
    return regions[METHODS], intervals, types[METHODS]


def draw_b(regions, intervals):
    fig = canvas(9 * 440 * 1164 / 3375, "S5_part_B")
    panel(fig, .012, .02, "B")
    ax = axes(fig, .115, .14, .87, .74)
    for i, method in enumerate(METHODS):
        points = regions[method]
        row = intervals.loc[method]
        ax.scatter(i + np.linspace(-.14, .14, len(points)), points, s=14, c="#166ab2",
                   label="Tissue region" if i == 0 else None)
        ax.plot([i, i], [row.lo, row.hi], color="#53606b", lw=1.2,
                label="95% paired-region bootstrap interval" if i == 0 else None)
        ax.scatter(i, row["mean"], marker="D", s=25, c="#253747",
                   label="Regional mean" if i == 0 else None)
    ax.set_xticks(range(len(METHODS)), METHODS)
    ax.axhline(0, c="#96a6b2", lw=.7)
    ax.set_ylabel("Mean cell-type F1 change")
    ax.grid(axis="y", color=".92")
    ax.legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, 1))
    return fig


def draw_c(types):
    fig = canvas(9 * 440 * 2394 / 3375, "S5_part_C")
    panel(fig, .012, .018, "C")
    ranked = types.loc[types.mean(axis=1).sort_values(ascending=False).index]
    limit = max(.1, np.ceil(abs(ranked.to_numpy()).max() * 10) / 10)
    heatmap(fig, (.195, .082, .79, .807), ranked, limit, "Mean change in F1", ".2f",
            minimum=-limit, gap=.025)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regions", type=Path, default=HERE / "figure_s5_regional_f1_changes.csv")
    parser.add_argument("--intervals", type=Path, default=HERE / "figure_s5_f1_change_intervals.csv")
    parser.add_argument("--cell-types", type=Path, default=HERE / "figure_s5_cell_type_f1_changes.csv")
    parser.add_argument("--output", type=Path, required=True, help="Output directory")
    args = parser.parse_args()
    regions, intervals, types = load_panels(args)
    save(draw_b(regions, intervals), args.output / "Figure_S5_part_B.png")
    save(draw_c(types), args.output / "Figure_S5_part_C.png")


if __name__ == "__main__":
    main()
