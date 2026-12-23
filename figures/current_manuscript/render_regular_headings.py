"""Typeset regular headings on the verified S4, S10, S11 and S12 artwork."""

import argparse
import hashlib
import io
import subprocess
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "bc050f713d22340679c421373c5770eaeb0dda76"
HASHES = {
    "S4": "6a0fe6d1d9edd859ad26a7f5408c9cd566dc0fc6d9611007ac80f63b8a235261",
    "S10": "ddb07e588ab36acd74c380a1c431ff9fd9dc8aac3d76063f3205d9a44c976136",
    "S11": "3e9bb501d87b54f33865c694bb8cafd6840b50654a00bbdb2ecf40ef5ccfabdb",
    "S12": "1352bd3a183c8c417e56c6552904b9c9e3f17c8072ec55a512e9bb9ce6deffbd",
}
# Bounds in the source PNG, excluding panel letters, ticks and plotted data.
HEADINGS = {
    "S4": [
        ((180, 30, 665, 110), "Dendritic cells"),
        ((180, 1880, 610, 1970), "CD8+ T cells"),
    ],
    "S10": [
        ((650, 3170, 1330, 3250), "B004-A-404 · Mid-jejunum"),
        ((2580, 3170, 3360, 3250), "B004-A-104 · Transverse colon"),
    ],
    "S11": [
        ((x, y, x + 180, y + 62), label)
        for i, label in enumerate(("B004", "B005", "B006", "B008", "B009",
                                   "B010", "B011", "B012", "Mean"))
        for x, y in [(350 + 1220 * (i % 3), 220 + 920 * (i // 3))]
    ] + [
        ((350, 3140, 975, 3210), "Mean regional macro-F1"),
        ((2200, 3140, 2870, 3210), "Mean rare-label recall (%)"),
    ],
    "S12": [
        ((x, 75, x + 180, 145), f"Run {i}")
        for i, x in enumerate((2680, 3150, 3620), start=1)
    ],
}


def text_image(label, size):
    fig = Figure(figsize=(2, .25), dpi=440, facecolor="white")
    canvas = FigureCanvasAgg(fig)
    fig.text(.02, .25, label, family="DejaVu Sans", weight="normal", fontsize=size)
    canvas.draw()
    tile = Image.fromarray(np.asarray(canvas.buffer_rgba()))
    return tile.crop(ImageChops.invert(tile.convert("L")).getbbox())


def render(number, output):
    name = f"Figure_{number}.png"
    source = f"{SOURCE}:figures/current_manuscript/PNG/{name}"
    data = subprocess.check_output(["git", "show", source], cwd=ROOT)
    if hashlib.sha256(data).hexdigest() != HASHES[number]:
        raise ValueError(f"Unexpected source artwork for {number}")
    original = Image.open(io.BytesIO(data))
    result = original.copy()
    for box, label in HEADINGS[number]:
        left, top, right, bottom = ImageChops.invert(original.crop(box).convert("L")).getbbox()
        tile = text_image(label, 9 if number == "S4" else 7)
        if number in ("S10", "S12"):
            left = round((left + right - tile.width) / 2)
        top = round((top + bottom - tile.height) / 2)
        if (min(left, top) < 0 or left + tile.width > box[2] - box[0]
                or top + tile.height > box[3] - box[1]):
            raise ValueError(f"Heading does not fit: {label}")
        result.paste("white", box)
        result.paste(tile, (box[0] + left, box[1] + top))
    delta = ImageChops.difference(original, result)
    for box, label in HEADINGS[number]:
        if not delta.crop(box).convert("RGB").getbbox():
            raise ValueError(f"Unchanged heading: {label}")
        delta.paste(0, box)
    if delta.getbbox(alpha_only=False):
        raise ValueError(f"Changes outside headings in {number}")
    result.save(output / name, dpi=original.info["dpi"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Output directory")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    for number in HEADINGS:
        render(number, args.output)
