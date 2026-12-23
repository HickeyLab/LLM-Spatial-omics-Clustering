"""Build Figure 4C from the HuBMAP centroids and frozen K=300 assignments."""

import argparse
import csv
import gzip
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

import h5py
import numpy as np
from PIL import Image, ImageDraw

import render_print_figures as printing

DATA = printing.ROOT / "docs/hubmap25"


def primary(filename):
    return [r for r in printing.rows(DATA / filename)
            if r["arm"] == "primary" and r["k"] == "300"]


def select_region():
    regions = primary("astra_fields.csv")
    assert len(regions) == len({r["field"] for r in regions}) == 64

    def score(r):
        return Fraction(int(r["matches"]), int(r["cells"]))

    regions.sort(key=score)
    median = (score(regions[31]) + score(regions[32])) / 2
    chosen = min(regions, key=lambda r: (abs(score(r) - median), score(r), r["field"]))
    print(chosen, "median (%)", float(100 * median))
    return chosen


def points(source, partition, region):
    field = region["field"]
    with np.load(partition, allow_pickle=False) as data:
        mask = data["File_ID"] == field
        ids = data["ID"][mask]
        clusters = data["cluster_names_K300"][data["cluster_codes_K300"][mask]]
        clusters = clusters[np.argsort(ids)]
    with h5py.File(source) as file:
        obs = file["obs"]
        code = list(obs["File_ID/categories"].asstr()[:]).index(field)
        indices = np.flatnonzero(obs["File_ID/codes"][:] == code)

        def values(name):
            return obs[name][indices[0]:indices[-1] + 1][indices - indices[0]]

        order = np.argsort(values("ID"))
        np.testing.assert_array_equal(values("ID")[order], np.sort(ids))
        assert len(np.unique(ids)) == len(ids)
        x, y = (values(axis)[order] for axis in ("x", "y"))
        codes = values("cell_type_update/codes")[order]
        assert min(codes) >= 0
        raw = obs["cell_type_update/categories"].asstr()[:][codes]
    keep = raw != "Noise"
    with gzip.open(DATA / "cluster_reference_counts.csv.gz", "rt") as stream:
        expected = {(r["cluster"], r["reference"]): int(r["count"])
                    for r in csv.DictReader(stream) if r["field"] == field}
    assert Counter(zip(clusters[keep], raw[keep])) == expected
    mapping = json.loads((DATA / "labels.json").read_text())["crosswalk"]
    labels = {r["cluster"]: r["label"] for r in primary("astra_clusters.csv")
              if r["donor"] == region["donor"]}
    assert len(labels) == 300
    truth = np.array([mapping[label] for label in raw[keep]])
    predicted = np.array([labels[c] for c in clusters[keep]])
    assert len(truth) == int(region["cells"])
    assert np.sum(predicted == truth) == int(region["matches"])
    print(len(expected), "cluster and reference counts verified")
    return x[keep], y[keep], truth, predicted


def draw(source, partition, output):
    x, y, truth, predicted = points(source, partition, select_region())
    p = printing.Artwork("4_Continuation")
    # Read the retained key's swatches. Replace the entire map and scale area.
    colors = {name: p.image.getpixel(p.xy(656, 37 + 12.82 * i))
              for i, name in enumerate(printing.CELLS)}
    assert len(set(colors.values())) == 25
    p.clear(0, 0, 640, 377, check=False)
    factor = 290 * p.scale / max(np.ptp(x), np.ptp(y))
    dx = (x - (x.min() + x.max()) / 2) * factor
    dy = (y - (y.min() + y.max()) / 2) * factor
    order = np.random.default_rng(18).permutation(len(x))
    for center, labels in [(167, truth), (471, predicted)]:
        layer = Image.new("RGB", (3000, 3000), "white")
        ink = ImageDraw.Draw(layer)
        for i in order:
            ink.circle((1500 + 2 * dx[i], 1500 - 2 * dy[i]), 6, fill=colors[labels[i]])
        cx, cy = p.xy(center, 190)
        p.image.paste(layer.resize((1500, 1500), Image.Resampling.LANCZOS),
                      (cx - 750, cy - 750))
    start, level = p.xy(19, 351)
    width = round(2000 * factor)
    ImageDraw.Draw(p.image).line((start, level, start + width - 1, level), "black", 6)
    print("scale bar (artwork pixels)", width)
    printing.fig4_Continuation(p)
    output.mkdir(parents=True, exist_ok=True)
    _, issues = p.finish(output)
    if issues:
        raise ValueError(issues)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("partition", type=Path)
    parser.add_argument("output", type=Path)
    draw(**vars(parser.parse_args()))
