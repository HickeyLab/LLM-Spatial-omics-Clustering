"""Render Figure 3E from the B004 predictions, with a shared physical scale."""

import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/frozen/annotation47_results_20261111"
FIELD = "8da8f27977d946b8c912d42c8827b55c"
FAMILIES = ["google", "anthropic", "openai", "deepseek"]
UM_PER_PIXEL = 0.37744


def maps(art, cells, scores):
    sys.path.insert(0, str(ROOT / "scripts"))
    from b004_astra63 import assignments

    vocab = json.loads((ROOT / "docs/hubmap25/labels.json").read_text())
    crosswalk = vocab["crosswalk"]
    astra = assignments()["leiden", "all_means_fractions"]
    with gzip.open(SOURCE / "reference_cells.csv.gz", "rt") as stream:
        points = [r for r in csv.DictReader(stream)
                  if r["File_ID"] == FIELD and r["truth_label"] != "Noise"]
    assert len(points) == len({r["ID"] for r in points}) == 33262
    assert all(r["split"] == "test" for r in points)
    with (SOURCE / "cluster_predictions.csv").open() as stream:
        calls = [r for r in csv.DictReader(stream)
                 if r["method"] == "leiden" and r["arm"] == "all_means_fractions"]
    reference = [crosswalk[r["truth_label"]] for r in points]
    panels = [reference]
    for family, model in zip(FAMILIES, ["Argon", "Opus", "Astra", "DeepSeek"], strict=True):
        labels = {r["cluster_id"]: crosswalk[r["pred_label"]] for r in calls
                  if r["model_family"] == family}
        if family == "openai":
            assert labels.keys() == astra.keys()
            labels = {key: crosswalk[vocab["original"][value]] for key, value in astra.items()}
        assert len(labels) == 300
        predicted = [labels[r["leiden"]] for r in points]
        # Check each plotted subset against the independently scored field.
        row, = [r for r in scores if r["field"] == FIELD and r["method"] == "leiden"
                and r["model"] == model]
        correct = sum(a == b for a, b in zip(reference, predicted))
        retained = len(points) - predicted.count(None)
        assert retained == int(row["retained_cells"])
        assert abs(correct * 100 / retained - float(row["retained"])) < 1e-9
        panels.append(predicted)

    # Sample the same categorical key used for all five maps.
    palette = {name: art.image.getpixel(art.xy(389 + 137 * (i // 9), 650.6 + 10.2 * (i % 9)))
               for i, name in enumerate(cells)}
    assert len(set(palette.values())) == 25 and (255, 255, 255) not in palette.values()
    x, y = (np.array([float(r[key]) for r in points]) for key in ("x", "y"))
    scale = 553 / np.ptp(x)
    x = (x - (x.max() + x.min()) / 2) * scale
    y = (y - (y.max() + y.min()) / 2) * scale
    order = np.random.default_rng(18).permutation(len(points))
    centers = [(2213, 2183), (2894, 2183), (3575, 2183), (2213, 2876), (2894, 2876)]
    assert art.image.size == (3960, 3684)
    for (cx, cy), labels in zip(centers, panels, strict=True):
        layer = Image.new("RGB", (1800, 1572), "white")
        ink = ImageDraw.Draw(layer)
        for i in order:
            if labels[i] is not None:
                ink.circle((900 + 3 * x[i], 786 - 3 * y[i]), 4.5, fill=palette[labels[i]])
        art.image.paste(layer.resize((600, 524), Image.Resampling.LANCZOS), (cx-300, cy-262))
    art.image.paste("white", (1900, 2447, 2065, 2482))
    bar_width = round(1000 * scale / UM_PER_PIXEL)
    ImageDraw.Draw(art.image).line((1911, 2465, 1911 + bar_width - 1, 2465), "black", 6)
