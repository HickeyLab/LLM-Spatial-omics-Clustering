#!/usr/bin/env python3
"""Render the shared-23 Leiden–Opus 5.5 confusion matrices for Figure S1."""

import argparse
import csv
import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import StrMethodFormatter
import numpy as np
from PIL import Image


WIDTH_IN = 5.70
HEIGHT_IN = 3.42
DPI = 600
TEXT_PT = 5.5
PANEL_PT = 8
EXPECTED_COUNTS_SHA256 = "67aaf148bf91490e92013cc1fb0b63b0751021d052b357f378ccbee811b3d7eb"
OUTSIDE_LABEL = "Outside shared-23"


def read_counts(path):
    with path.open(newline="", encoding="utf-8") as handle:
        header, *rows = csv.reader(handle)
    row_labels = [row[0] for row in rows]
    columns = header[1:]
    counts = np.array([row[1:] for row in rows], dtype="<i8")
    if (
        counts.shape != (23, 24)
        or len(set(row_labels)) != 23
        or columns != row_labels + [OUTSIDE_LABEL]
        or np.any(counts < 0)
    ):
        raise ValueError("Expected the frozen 23-by-24 matrix with the outside-label column last.")
    if hashlib.sha256(counts.tobytes()).hexdigest() != EXPECTED_COUNTS_SHA256:
        raise ValueError("Figure S1 counts differ from the canonical pooled test-field scores.")
    supports = counts.sum(axis=1)
    if np.any(supports <= 0) or counts.sum() != 62_369:
        raise ValueError("Unexpected reference supports or eligible-cell denominator.")
    return row_labels, counts, 100 * counts / supports[:, None]


def draw_panel(fig, panel, data, title, maximum, ticks, formatter, labels, palette, fonts):
    regular, bold = fonts
    panel_left = panel * WIDTH_IN / 2
    left = panel_left + 0.80
    width = 1.92
    bottom = 1.055
    height = width * data.shape[0] / data.shape[1]
    top = bottom + height
    center = left + width / 2
    ax = fig.add_axes((left / WIDTH_IN, bottom / HEIGHT_IN, width / WIDTH_IN, height / HEIGHT_IN))
    heatmap = ax.imshow(data, cmap=palette, vmin=0, vmax=maximum, interpolation="nearest")
    ax.set_yticks(range(len(labels)), labels, fontproperties=regular)
    ax.set_xticks(
        range(data.shape[1]),
        [*labels, "Outside shared vocabulary"],
        fontproperties=regular,
        rotation=90,
        ha="right",
        va="center",
        rotation_mode="anchor",
    )
    ax.tick_params(axis="both", length=0, pad=2, colors="black")
    for spine in ax.spines.values():
        spine.set_linewidth(0.42)
        spine.set_color("#444444")

    scale_ax = fig.add_axes((left / WIDTH_IN, (top + 0.206) / HEIGHT_IN, width / WIDTH_IN, 0.045 / HEIGHT_IN))
    scale = fig.colorbar(heatmap, cax=scale_ax, orientation="horizontal", ticks=ticks, format=formatter)
    scale.outline.set_linewidth(0.36)
    scale.outline.set_edgecolor("#444444")
    scale.ax.tick_params(length=1.45, width=0.38, pad=1.1, colors="black")
    for tick in scale.ax.get_xticklabels():
        tick.set_fontproperties(regular)

    fig.text((panel_left + 0.065) / WIDTH_IN, (top + 0.31) / HEIGHT_IN, "AB"[panel],
             fontproperties=bold, ha="left", va="center")
    fig.text(center / WIDTH_IN, (top + 0.31) / HEIGHT_IN, title,
             fontproperties=regular, ha="center", va="center")
    fig.text((panel_left + 0.06) / WIDTH_IN, (bottom + height / 2) / HEIGHT_IN,
             "Reference label", fontproperties=regular, ha="center", va="center", rotation=90)
    fig.text(center / WIDTH_IN, 0.075 / HEIGHT_IN, "Model-assigned label",
             fontproperties=regular, ha="center", va="center")
    return ax, scale.ax, heatmap


def verify_layout(fig, grid_axes):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boundary = fig.bbox
    labels = [
        text for text in fig.findobj(plt.Text)
        if text.get_visible() and text.get_text()
    ]
    for text in labels:
        expected = PANEL_PT if text in fig.texts and text.get_text() in {"A", "B"} else TEXT_PT
        if text.get_fontsize() != expected:
            raise ValueError(f"Text size differs from {TEXT_PT} pt: {text.get_text()}")
        box = text.get_window_extent(renderer)
        if not (boundary.contains(box.x0, box.y0) and boundary.contains(box.x1, box.y1)):
            raise ValueError(f"Text crosses the figure boundary: {text.get_text()}")
    boxes = [label.get_window_extent(renderer) for label in labels]
    for index, box in enumerate(boxes):
        for other_index, other in enumerate(boxes[index + 1:], start=index + 1):
            if box.overlaps(other):
                raise ValueError(f"Overlapping text: {labels[index].get_text()} / {labels[other_index].get_text()}")
        if any(box.overlaps(axis.get_window_extent(renderer)) for axis in grid_axes):
            raise ValueError(f"Text crosses a matrix: {labels[index].get_text()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts", type=Path, help="Verified wide confusion matrix CSV")
    parser.add_argument("--output", type=Path, required=True, help="Native 600 dpi PNG pathname")
    parser.add_argument("--font-dir", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    args = parser.parse_args()

    labels, counts, fractions = read_counts(args.counts)
    fonts = tuple(FontProperties(fname=args.font_dir / name, size=size)
                  for name, size in (("Arial.ttf", TEXT_PT), ("Arial Bold.ttf", PANEL_PT)))
    for font in fonts:
        if not Path(font.get_file()).is_file():
            raise FileNotFoundError(font.get_file())
    palette = LinearSegmentedColormap.from_list("white_red", ("#FFFFFF", "#B2182B"), N=256)
    fig = plt.figure(figsize=(WIDTH_IN, HEIGHT_IN), dpi=DPI, facecolor="white")
    a, a_scale, a_image = draw_panel(
        fig, 0, counts, "Counts", int(counts.max()), (0, 2000, 4000, 6662),
        StrMethodFormatter("{x:,.0f}"), labels, palette, fonts,
    )
    b, b_scale, b_image = draw_panel(
        fig, 1, fractions, "Row fractions (%)", 100, (0, 25, 50, 75, 100),
        StrMethodFormatter("{x:.0f}%"), labels, palette, fonts,
    )
    np.testing.assert_array_equal(a_image.get_array(), counts)
    np.testing.assert_allclose(b_image.get_array().sum(axis=1), 100, atol=1e-12, rtol=0)
    verify_layout(fig, (a, b, a_scale, b_scale))
    fig.savefig(args.output, dpi=DPI, facecolor="white")
    plt.close(fig)

    with Image.open(args.output) as figure:
        figure.convert("RGB").save(args.output, dpi=(DPI, DPI), optimize=True)
    with Image.open(args.output) as figure:
        size = figure.size
        dpi = figure.info["dpi"]
    if size != (round(WIDTH_IN * DPI), round(HEIGHT_IN * DPI)) or any(
        not abs(value - DPI) < 0.01 for value in dpi
    ):
        raise ValueError(f"Unexpected native PNG geometry: {size}, {dpi}")


if __name__ == "__main__":
    main()
