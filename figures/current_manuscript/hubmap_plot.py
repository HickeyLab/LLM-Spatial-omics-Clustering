"""Shared plotting conventions for the 25-label supplementary panels."""

import json
from pathlib import Path

import matplotlib as mpl
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure

HERE = Path(__file__).resolve().parent
LABELS = set(json.loads((HERE.parents[1] / "docs/hubmap25/labels.json").read_text())["choices"])
ELIGIBLE = 63_862
PALETTE = LinearSegmentedColormap.from_list("rg", ["#d86b71", "#f8f9f7", "#6db19b"])


def canvas(height):
    # Use the same nine-inch layout and type sizes as the manuscript PNGs.
    mpl.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 7,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": .5, "axes.titlepad": 5, "axes.titlesize": 7,
        "xtick.major.size": 2, "ytick.major.size": 2,
        "xtick.major.width": .4, "ytick.major.width": .4,
        "xtick.major.pad": 2, "ytick.major.pad": 2, "axes.labelpad": 2,
    })
    return Figure(figsize=(9, height / 440), dpi=120, facecolor="white")


def axes(fig, x, y, width, height):
    return fig.add_axes((x, 1 - y - height, width, height))


def panel(fig, x, y, letter):
    fig.text(x, 1 - y, letter, fontsize=11, weight="bold", va="top")


def save(fig, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(path, dpi=440, facecolor="white")


def cell_text(value, fmt):
    """Suppress either sign only when the displayed magnitude rounds to zero."""
    text = format(value, fmt)
    if float(text) == 0:
        return text.lstrip("+-")
    return text.replace("-", "−")


def heatmap(fig, rect, table, limit, title, fmt, minimum=0, gap=.018, *,
            size=7, show_rows=True, column_pad=3, bar_pad=2, label_pad=2):
    x, y, width, height = rect
    ax = axes(fig, *rect)
    values = table.to_numpy(float)
    if not np.isfinite(values).all():
        raise ValueError("Missing or invalid heatmap values")
    image = ax.imshow(values, aspect="auto", vmin=minimum, vmax=limit, cmap=PALETTE)
    ax.set_xticks(range(len(table.columns)), table.columns)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(table)), table.index if show_rows else [""] * len(table))
    ax.tick_params(length=0, labelsize=size, pad=3)
    ax.tick_params(axis="x", pad=column_pad)
    ax.set_xticks(np.arange(len(table.columns) + 1) - .5, minor=True)
    ax.set_yticks(np.arange(len(table) + 1) - .5, minor=True)
    ax.tick_params(which="minor", length=0)
    ax.grid(which="minor", color="white", lw=1.05)
    ax.set_frame_on(False)
    for (row, col), value in np.ndenumerate(values):
        text = cell_text(value, fmt)
        ax.text(col, row, text, fontsize=size, ha="center", va="center")
    if title:
        bar = axes(fig, x, y + height + gap, width, min(.011, height * .086))
        fig.colorbar(image, cax=bar, orientation="horizontal").outline.set_visible(False)
        bar.tick_params(labelsize=size, pad=bar_pad)
        bar.set_xlabel(title, fontsize=size, labelpad=label_pad)
