"""Render Figure S5B and C from the shared-23 Leiden compensation scores."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image


DPI = 600
INK = "#16191b"
BLUE = "#2c8fbf"
GRID = "#e4e6e7"
PALETTE = ("#c86b70", "#fffdfa", "#60a487")
COLOR_LIMIT = 0.6388700666034828
SEGMENTATION_METHODS = (
    "CellSAM", "Mesmer", "InstanSeg", "CellposeCyto3", "CellposeSAM", "MicroSAM",
)
CELL_TYPES = (
    "Cycling TA", "M1 Macrophage", "DC", "NK", "CD57+ Enterocyte",
    "MUC1+ Enterocyte", "Goblet", "TA", "CD4+ T cell", "Plasma", "CD8+ T",
    "Neutrophil", "ICC", "B", "Stroma", "Nerve", "Paneth", "Enterocyte",
    "CD66+ Enterocyte", "Endothelial", "Smooth muscle", "M2 Macrophage",
    "Neuroendocrine",
)
DIMENSIONS = {"B": (3114, 1164), "C": (2868, 2394)}
FONT_SIZE = 5
UNIT_AXES = {
    "B": r"Mean cell-type ΔF1" + "\n" + "within region",
    "C": "Mean regional ΔF1",
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plot_settings():
    for filename in ("Arial.ttf", "Arial Bold.ttf"):
        system_path = Path("/System/Library/Fonts/Supplemental") / filename
        if system_path.is_file():
            fm.fontManager.addfont(str(system_path))
    fonts = {
        weight: fm.findfont(fm.FontProperties(family="Arial", weight=weight),
                            fallback_to_default=False)
        for weight in ("normal", "bold")
    }
    plt.rcParams.update({
        "font.family": "Arial", "font.size": FONT_SIZE, "font.weight": "normal",
        "axes.labelsize": FONT_SIZE, "axes.titlesize": FONT_SIZE,
        "axes.titleweight": "normal", "axes.linewidth": 0.65,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE,
        "pdf.fonttype": 42, "svg.fonttype": "none",
    })
    return {weight: Path(path).name for weight, path in fonts.items()}


def load_leiden(path, output, key):
    """Filter existing summary scores without recalculating or rounding source values."""
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        fieldnames = reader.fieldnames
        rows = [row for row in reader if row["clustering"] == "Leiden"]
    indices = {tuple(row[name] for name in key): row for row in rows}
    assert len(indices) == len(rows)
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return indices


def load_panels(args):
    region_scores = load_leiden(args.regions, args.output / "S5B_regional_Leiden.csv",
                                ("method", "region"))
    interval_scores = load_leiden(args.intervals, args.output / "S5B_intervals_Leiden.csv",
                                  ("method",))
    class_scores = load_leiden(args.cell_types, args.output / "S5C_celltype_Leiden.csv",
                               ("method", "cell_type"))
    regions = sorted({region for _, region in region_scores})
    assert len(regions) == 8
    assert set(region_scores) == {(method, region) for method in SEGMENTATION_METHODS
                                  for region in regions}
    assert set(interval_scores) == {(method,) for method in SEGMENTATION_METHODS}
    assert set(class_scores) == {(method, label) for method in SEGMENTATION_METHODS
                                 for label in CELL_TYPES}
    for method in SEGMENTATION_METHODS:
        row = interval_scores[(method,)]
        values = [float(region_scores[(method, region)]["mean_celltype_delta"])
                  for region in regions]
        assert int(row["n_regions"]) == len(values)
        assert np.isclose(np.mean(values), float(row["mean_region_mean_celltype_delta"]),
                          rtol=0, atol=1e-12)
        assert float(row["ci_low"]) <= np.mean(values) <= float(row["ci_high"])
    for row in class_scores.values():
        assert 1 <= int(row["n_regions"]) <= 8
        assert abs(float(row["mean_difference"])) <= COLOR_LIMIT
    return region_scores, interval_scores, class_scores, regions


def canvas(panel):
    width, height = DIMENSIONS[panel]
    fig = plt.figure(figsize=(width / DPI, height / DPI), dpi=DPI, facecolor="white")
    fig.text(0.006, 0.985, panel, fontweight="bold", fontsize=6.6, ha="left", va="top")
    return fig


def draw_b(region_scores, intervals, regions):
    fig = canvas("B")
    ax = fig.add_axes((0.115, 0.221, 0.855, 0.545))
    ax.set_title("Leiden", pad=3.5)
    for index, method in enumerate(SEGMENTATION_METHODS):
        scores = [float(region_scores[(method, region)]["mean_celltype_delta"])
                  for region in regions]
        ci = intervals[(method,)]
        ax.scatter(index + np.linspace(-0.13, 0.13, len(scores)), scores, s=8,
                   color=BLUE, linewidths=0, zorder=3)
        ax.vlines(index, float(ci["ci_low"]), float(ci["ci_high"]),
                  color=INK, linewidth=0.75, zorder=4)
        ax.scatter(index, float(ci["mean_region_mean_celltype_delta"]),
                   marker="D", color=INK, s=13, linewidths=0, zorder=5)
    ax.axhline(0, color="#a0a4a5", linewidth=0.80, zorder=1)
    ax.set(xlim=(-0.48, 5.48), ylim=(-0.1, 0.1), yticks=np.linspace(-0.1, 0.1, 5),
           xticks=range(len(SEGMENTATION_METHODS)), xticklabels=SEGMENTATION_METHODS,
           ylabel=UNIT_AXES["B"])
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=2.3, pad=2)
    ax.grid(axis="y", color=GRID, linewidth=0.55, zorder=0)
    ax.set_axisbelow(True)
    plt.setp(ax.get_xticklabels(), rotation=29, ha="right", rotation_mode="anchor")
    legend_handles = (
        Line2D([], [], marker="o", markersize=3, markeredgewidth=0, color=BLUE,
               linestyle="None", label="Tissue region"),
        Line2D([], [], marker="D", markersize=3.4, markeredgewidth=0, color=INK,
               linestyle="None", label="Regional mean"),
        Line2D([], [], marker="|", markersize=6, markeredgewidth=0.8, color=INK,
               linestyle="None", label="95% paired-region bootstrap interval"),
    )
    fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.545, 0.998),
               ncol=3, frameon=False, columnspacing=2.2)
    return fig


def draw_c(class_scores):
    fig = canvas("C")
    ax = fig.add_axes((0.255, 0.22, 0.675, 0.71))
    values = np.array([[float(class_scores[(method, label)]["mean_difference"])
                        for method in SEGMENTATION_METHODS] for label in CELL_TYPES])
    cmap = LinearSegmentedColormap.from_list("regional_effect", PALETTE, N=257)
    norm = TwoSlopeNorm(vmin=-COLOR_LIMIT, vcenter=0, vmax=COLOR_LIMIT)
    heatmap = ax.imshow(values, cmap=cmap, norm=norm, interpolation="none", aspect="auto")
    ax.set_title("Leiden", pad=2.8)
    ax.set(xticks=range(len(SEGMENTATION_METHODS)), xticklabels=SEGMENTATION_METHODS,
           yticks=range(len(CELL_TYPES)), yticklabels=CELL_TYPES)
    ax.tick_params(length=0, pad=2)
    ax.spines[:].set_visible(False)
    plt.setp(ax.get_xticklabels(), rotation=40, ha="right", rotation_mode="anchor")
    ax.set_xticks(np.arange(0.5, len(SEGMENTATION_METHODS) - 0.5), minor=True)
    ax.set_yticks(np.arange(0.5, len(CELL_TYPES) - 0.5), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.32)
    ax.tick_params(which="minor", bottom=False, left=False)
    for (row, col), value in np.ndenumerate(values):
        formatted = format(value, ".2f")
        if formatted == "-0.00":
            formatted = "0.00"
        ax.text(col, row, formatted.replace("-", "−"), color=INK, fontsize=FONT_SIZE,
                va="center", ha="center")
    color_axis = fig.add_axes((0.255, 0.078, 0.675, 0.016))
    bar = fig.colorbar(heatmap, cax=color_axis, orientation="horizontal",
                       ticks=np.linspace(-0.6, 0.6, 7))
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=1.8, pad=1.2)
    bar.set_label(UNIT_AXES["C"], labelpad=1.5)
    return fig


def save_panel(fig, panel, output):
    name = f"Figure_S5_part_{panel}"
    temporary_raster = output / f"{name}_rgba.png"
    fig.savefig(temporary_raster, dpi=DPI, facecolor="white")
    fig.savefig(output / f"{name}.pdf", facecolor="white")
    plt.close(fig)
    with Image.open(temporary_raster) as raw:
        raster = raw.convert("RGB")
    temporary_raster.unlink()
    assert raster.size == DIMENSIONS[panel]
    raster.save(output / f"{name}.png", dpi=(DPI, DPI))
    docs = raster.copy()
    docs.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
    docs.save(output / f"{name}_docs.png")
    preview = raster.copy()
    preview.thumbnail((1080, 950), Image.Resampling.LANCZOS)
    preview.save(output / f"{name}_preview.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regions", required=True, type=Path)
    parser.add_argument("--intervals", required=True, type=Path)
    parser.add_argument("--cell-types", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    fonts = plot_settings()
    region_scores, intervals, class_scores, regions = load_panels(args)
    save_panel(draw_b(region_scores, intervals, regions), "B", args.output)
    save_panel(draw_c(class_scores), "C", args.output)
    receipt = {
        "clustering": "Leiden",
        "regions": len(regions),
        "B_regional_points": len(region_scores),
        "B_paired_region_bootstrap_intervals": len(intervals),
        "B_symmetric_limit_f1": 0.1,
        "C_heatmap_cells": len(class_scores),
        "C_cells_fewer_than_eight_regions": sum(
            int(row["n_regions"]) < 8 for row in class_scores.values()
        ),
        "C_color_limit_f1": COLOR_LIMIT,
        "C_palette": PALETTE,
        "segmentation_methods": SEGMENTATION_METHODS,
        "cell_types": CELL_TYPES,
        "dpi": DPI,
        "dimensions_px": DIMENSIONS,
        "fonts": fonts,
        "original_source_sha256": {path.name: sha256(path) for path in (
            args.regions, args.intervals, args.cell_types,
        )},
        "artifacts_sha256": {path.name: sha256(path) for path in
                             sorted(args.output.glob("Figure_S5_part_*"))},
    }
    (args.output / "render_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
