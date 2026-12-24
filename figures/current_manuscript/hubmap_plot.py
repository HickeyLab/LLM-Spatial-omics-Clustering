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


def canvas(height, number):
    from render_print_figures import WIDTHS, FONT_DIR
    from matplotlib import font_manager
    for filename in ["Arial.ttf", "Arial Bold.ttf"]:
        font_manager.fontManager.addfont(FONT_DIR / filename)
    scale = 648 / WIDTHS[number]
    regular_pt = 6 if number == "S8" else 5
    # Use the same nine-inch layout and type sizes as the manuscript PNGs.
    mpl.rcParams.update({
        "font.family": "Arial", "font.size": regular_pt * scale,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": .5, "axes.titlepad": 5, "axes.titlesize": regular_pt * scale,
        "xtick.major.size": 2, "ytick.major.size": 2,
        "xtick.major.width": .4, "ytick.major.width": .4,
        "xtick.major.pad": 2, "ytick.major.pad": 2, "axes.labelpad": 2,
    })
    fig = Figure(figsize=(9, height / 440), dpi=440, facecolor="white")
    fig.print_scale = scale
    fig.regular_pt = regular_pt
    return fig


def axes(fig, x, y, width, height):
    return fig.add_axes((x, 1 - y - height, width, height))


def panel(fig, x, y, letter):
    fig.text(x, 1 - y, letter, fontsize=8 * fig.print_scale, weight="bold", gid="panel", va="top")


def save(fig, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.text import Text
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    for item in fig.findobj(Text):
        panel_letter = item.get_gid() == "panel"
        item.set_fontsize((8 if panel_letter else fig.regular_pt) * fig.print_scale)
        item.set_weight("bold" if panel_letter else "normal")
    canvas.draw()
    renderer = canvas.get_renderer()
    seen = []
    for item in fig.findobj(Text):
        s = item.get_text()
        if not s or not item.get_visible():
            continue
        is_panel = item.get_gid() == "panel"
        if is_panel and (len(s) != 1 or s not in "ABCD"):
            raise ValueError(f"Unknown panel letter {s}")
        if not np.isclose(item.get_fontsize() / fig.print_scale, 8 if is_panel else fig.regular_pt):
            raise ValueError(f"Unexpected print size for {s}")
        rect = item.get_window_extent(renderer)
        if not (fig.bbox.contains(*rect.p0) and fig.bbox.contains(*rect.p1)):
            raise ValueError(f"Clipped label {s}: {rect}")
        for prev, box in seen:
            if rect.overlaps(box):
                raise ValueError(f"Overlapping text: {s} {rect} and {prev} {box}")
        seen.append((s, rect))
    print(path.name, len(seen), "labels")
    fig.savefig(path, dpi=440, facecolor="white")


def cell_text(value, fmt):
    """Suppress either sign only when the displayed magnitude rounds to zero."""
    text = format(value, fmt)
    if float(text) == 0:
        return text.lstrip("+-")
    return text.replace("-", "−")


def heatmap(fig, rect, table, limit, title, fmt, minimum=0, gap=.018, *,
            show_rows=True, column_pad=3, bar_pad=2, label_pad=2):
    x, y, width, height = rect
    ax = axes(fig, *rect)
    values = table.to_numpy(float)
    if not np.isfinite(values).all():
        raise ValueError("Missing or invalid heatmap values")
    image = ax.imshow(values, aspect="auto", vmin=minimum, vmax=limit, cmap=PALETTE)
    ax.set_xticks(range(len(table.columns)), table.columns)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(table)), table.index if show_rows else [""] * len(table))
    ax.tick_params(length=0, pad=3)
    ax.tick_params(axis="x", pad=column_pad)
    ax.set_xticks(np.arange(len(table.columns) + 1) - .5, minor=True)
    ax.set_yticks(np.arange(len(table) + 1) - .5, minor=True)
    ax.tick_params(which="minor", length=0)
    ax.grid(which="minor", color="white", lw=1.05)
    ax.set_frame_on(False)
    for (row, col), value in np.ndenumerate(values):
        text = cell_text(value, fmt)
        ax.text(col, row, text, ha="center", va="center")
    if title:
        bar = axes(fig, x, y + height + gap, width, min(.011, height * .086))
        fig.colorbar(image, cax=bar, orientation="horizontal").outline.set_visible(False)
        bar.tick_params(pad=bar_pad)
        bar.set_xlabel(title, labelpad=label_pad)
