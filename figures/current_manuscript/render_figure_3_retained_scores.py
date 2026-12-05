"""Render retained-cell agreement, fixed-23 macro-F1, and recall in Figure 3."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

import numpy as np
from PIL import Image, ImageDraw, ImageFont


BASELINE_COMMIT = "bd1465b4bda5277f2fd78ea53b57b1c0288a60bf"
BASELINE_SHA256 = "a8e6c18208f73d10c581d883e7ab39e336be4584c1fb1111101d6c7aa1b8594c"
SIZE = (1598, 1487)
MODELS = ("Argon", "Opus 5.5", "Astra", "DeepSeek")
METHODS = ("Leiden", "PIXIE", "SpatialSort", "FlowSOM")
WHITE = (255, 255, 255)
CREAM = (255, 253, 250)
RED = (200, 107, 112)
GREEN = (96, 164, 135)
D_COLUMNS = ((286, 380), (383, 478), (481, 575), (578, 672))
D_LABEL_X = (90, 279)
FONT_SCALE = 4


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_scores(path, keys):
    with path.open(newline="") as source:
        rows = list(csv.DictReader(source))
    scores = {tuple(row[key] for key in keys): row for row in rows}
    assert len(scores) == len(rows), f"Duplicate score rows in {path.name}"
    for row in rows:
        retained = int(row["retained_cells"])
        excluded = int(row["excluded_cells"])
        assert retained + excluded == int(row["evaluated_cells"])
        assert 0 <= int(row["correct_cells"]) <= retained
    return scores


def color_at(value, midpoint, discrete=False):
    assert 0 <= value <= 1
    if discrete:
        value = min(255, int(value * 256)) / 255
    colors = (RED, midpoint, GREEN)
    side = int(value >= 0.5)
    weight = 2 * value - side
    return tuple(round(a + weight * (b - a)) for a, b in zip(colors[side], colors[side + 1]))


def label_mask(text, font):
    left, top, right, bottom = font.getbbox(text)
    mask = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(mask).text((-left, -top), text, fill=255, font=font)
    mask = mask.crop(mask.getbbox())
    return mask.resize(
        (round(mask.width / FONT_SCALE), round(mask.height / FONT_SCALE)),
        Image.Resampling.LANCZOS,
    )


def paint_scores(image, baseline, scores, font, boxes):
    assert set(scores) == {(model, method) for model in MODELS for method in METHODS}
    palette = [baseline.getpixel((x, 607)) for x in range(944, 1384)]
    results = []
    for panel, x_start, metric, places, center_adjustment in (
        ("3B", 211, "reference_agreement_pct", 1, 3),
        ("3C", 946, "macro_f1", 3, 2),
    ):
        def background(score):
            return (
                color_at(score / 75, WHITE)
                if panel == "3B"
                else palette[round(score * (len(palette) - 1))]
            )

        for row_index, model in enumerate(MODELS):
            for column_index, method in enumerate(METHODS):
                row = scores[model, method]
                old = float(row["published_" + metric])
                score = float(row["conditional_" + metric])
                left = x_start + 110 * column_index
                top = 350 + 56 * row_index
                right, bottom = left + 107, top + 53
                box = (left, top, right, bottom)
                assert baseline.getpixel((left + 2, top + 2)) == background(old), (panel, model, method)
                image.paste(background(score), box)
                text = f"{score:.{places}f}"
                mask = label_mask(text, font)
                location = (
                    round((left + right - mask.width) / 2),
                    round((top + bottom - mask.height) / 2 - center_adjustment),
                )
                image.paste((0, 0, 0), location, mask)
                boxes.append(box)
                results.append({
                    "panel": panel, "model": model, "method": method, "value": score,
                    "label": text, "box_xyxy": box, "background_rgb": background(score),
                })
    return results


def recall_order(recalls, column):
    labels = {label for _, label in recalls}
    assert len(labels) == 23 and set(recalls) == {(model, label) for label in labels for model in MODELS}
    ranks = {}
    for label in labels:
        values = [float(recalls[model, label][column]) for model in MODELS if recalls[model, label][column]]
        ranks[label] = mean(values) if values else -1
    return sorted(labels, key=lambda label: (-ranks[label], label))


def paint_recall(image, baseline, recalls, boxes):
    original_order = recall_order(recalls, "published_recall_pct")
    updated_order = recall_order(recalls, "conditional_recall_pct")
    pixels = np.asarray(baseline)
    has_fill = np.any(pixels[:, 320] != 255, axis=-1)
    has_fill[:702] = False
    has_fill[1413:] = False
    boundaries = np.flatnonzero(has_fill[1:] != has_fill[:-1]) + 1
    intervals = list(zip(boundaries[::2], boundaries[1::2], strict=True))
    assert len(intervals) == 23

    left_label, right_label = D_LABEL_X
    for position, ((top, bottom), old_label) in enumerate(zip(intervals, original_order, strict=True)):
        for model, (left, right) in zip(MODELS, D_COLUMNS, strict=True):
            row = recalls[model, old_label]
            assert baseline.crop((left, top, right, bottom)).getextrema() == tuple(
                (channel, channel) for channel in color_at(float(row["published_recall_pct"]) / 100, CREAM, discrete=True)
            ), (model, old_label)
        y = 716 + position * 31
        assert not np.any(pixels[y + 12:y + 16, left_label:right_label] != 255)
    results = []
    for position, ((top, bottom), label) in enumerate(zip(intervals, updated_order, strict=True)):
        for model, (left, right) in zip(MODELS, D_COLUMNS, strict=True):
            row = recalls[model, label]
            retained = int(row["retained_cells"])
            text = row["conditional_recall_pct"]
            assert bool(text) == bool(retained)
            score = float(text) if text else None
            if retained:
                assert abs(score - 100 * int(row["correct_cells"]) / retained) < 1e-10
            fill = WHITE if score is None else color_at(score / 100, CREAM, discrete=True)
            box = (left, int(top), right, int(bottom))
            image.paste(fill, box)
            boxes.append(box)
            results.append({
                "model": model, "reference_label": label, "value_pct": score,
                "retained_reference_cells": retained, "box_xyxy": box, "background_rgb": fill,
            })

        if original_order[position] != label:
            old_y = 716 + 31 * original_order.index(label)
            new_y = 716 + 31 * position
            old_box = (left_label, old_y - 12, right_label, old_y + 12)
            new_box = (left_label, new_y - 12, right_label, new_y + 12)
            image.paste(baseline.crop(old_box), new_box)
            boxes.append(new_box)
    return original_order, updated_order, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path, help="Baseline Figure 3 PNG from the pinned commit.")
    parser.add_argument("--scores", required=True, type=Path, help="Figure 3B/C score CSV.")
    parser.add_argument("--recall", required=True, type=Path, help="Figure 3D recall CSV.")
    parser.add_argument("--font", required=True, type=Path, help="Arial Regular TrueType font.")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--verification", required=True, type=Path)
    args = parser.parse_args()

    assert digest(args.baseline) == BASELINE_SHA256, "Unexpected Figure 3 baseline"
    with Image.open(args.baseline) as source:
        assert source.size == SIZE and source.mode == "RGB"
        baseline = source.copy()
    image = baseline.copy()
    font = ImageFont.truetype(str(args.font), 20 * FONT_SCALE)
    assert font.getname() == ("Arial", "Regular"), font.getname()

    scores = read_scores(args.scores, ("model", "clustering_method"))
    recalls = read_scores(args.recall, ("model", "reference_label"))
    boxes = []
    cells = paint_scores(image, baseline, scores, font, boxes)
    old_order, new_order, recall_tiles = paint_recall(image, baseline, recalls, boxes)
    image.save(args.output, optimize=True, **baseline.info)
    allowed = np.zeros((image.height, image.width), dtype=bool)
    for left, top, right, bottom in boxes:
        allowed[top:bottom, left:right] = True
    with Image.open(args.output) as saved:
        assert saved.size == baseline.size and saved.mode == baseline.mode and saved.info == baseline.info
        np.testing.assert_array_equal(np.asarray(saved), np.asarray(image))
        difference = np.any(np.asarray(saved) != np.asarray(baseline), axis=-1)
        assert difference.any() and not difference[~allowed].any()
        for cell in cells + recall_tiles:
            left, top, _, _ = cell["box_xyxy"]
            assert saved.getpixel((left + 2, top + 2)) == cell["background_rgb"]

    report = {
        "baseline_commit": BASELINE_COMMIT,
        "baseline_png_sha256": BASELINE_SHA256,
        "candidate_png_sha256": digest(args.output),
        "scores_csv_sha256": digest(args.scores),
        "recall_csv_sha256": digest(args.recall),
        "dimensions_px": SIZE,
        "pixels_changed": int(difference.sum()),
        "pixels_changed_outside_score_tiles_and_reordered_recall_labels": 0,
        "panel_3bc_annotations": cells,
        "panel_3d_original_reference_label_order": old_order,
        "panel_3d_retained_reference_label_order": new_order,
        "panel_3d_moved_reference_label_positions": sum(a != b for a, b in zip(old_order, new_order, strict=True)),
        "panel_3d_recall_tiles": recall_tiles,
        "panel_3d_undefined_recall_tiles": sum(row["value_pct"] is None for row in recall_tiles),
    }
    args.verification.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
