"""Change the Figure 3C display scale and remove one Figure 3E legend entry."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


BASELINE_COMMIT = "fdede48325dafbedc62d9698afdd725f96912f17"
BASELINE_SHA256 = "c021aae8bee5f14d338863676cfb08001955d448a3aad2363c731086de0ada1e"
SCORES_SHA256 = "ddfa7c9ce1a84e30dfad9b4ec1bfdabbf97ee49d257982572fc4b5ae80dbbb2a"
MODELS = ("Argon", "Opus 5.5", "Astra", "DeepSeek")
METHODS = ("Leiden", "PIXIE", "SpatialSort", "FlowSOM")
BAR_LEFT, BAR_RIGHT = 944, 1384
BAR_SAMPLE_Y = 607
TICK_TOP, TICK_BOTTOM = 613, 618
TICK_LABEL_TOP, TICK_LABEL_BOTTOM = 619, 635
TICK_TEXT = ("0", "0.25", "0.50", "0.75")
LEGEND_ENTRY = (1390, 1407, 1598, 1430)
WHITE = (255, 255, 255)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_scores(path):
    with path.open(newline="") as handle:
        records = list(csv.DictReader(handle))
    scores = {
        (row["model"], row["clustering_method"]): float(row["conditional_macro_f1"])
        for row in records
    }
    assert len(records) == len(scores) == len(MODELS) * len(METHODS)
    assert set(scores) == {(model, method) for model in MODELS for method in METHODS}
    assert all(0 <= score <= 0.75 for score in scores.values())
    return scores


def recolor_tiles(before, after, scores):
    palette = np.asarray(before)[BAR_SAMPLE_Y, BAR_LEFT:BAR_RIGHT]
    width = len(palette) - 1
    tiles = []
    for row, model in enumerate(MODELS):
        for col, method in enumerate(METHODS):
            score = scores[model, method]
            left, top = 946 + 110 * col, 350 + 56 * row
            box = (left, top, left + 107, top + 53)
            old_background = palette[round(score * width)].astype(int)
            new_background = palette[round(score / 0.75 * width)].astype(int)
            original = np.asarray(before.crop(box)).astype(int)
            assert np.array_equal(original[2, 2], old_background), (model, method)
            assert (original <= old_background).all()
            coverage = original.sum(axis=-1) / old_background.sum()
            assert np.abs(original - coverage[..., None] * old_background).max() <= 2
            # Preserve the published black text and its antialiasing.
            remapped = np.rint(original * new_background / old_background).astype(np.uint8)
            after.paste(Image.fromarray(remapped), box)
            tiles.append({
                "model": model, "clustering_method": method,
                "macro_f1": score, "label": f"{score:.3f}",
                "box_xyxy": box, "background_rgb": new_background.tolist(),
            })
    return tiles


def update_colorbar(before, after):
    width = BAR_RIGHT - BAR_LEFT - 1
    original_ticks = [BAR_LEFT + round(width * index / 4) for index in range(5)]
    ticks = [BAR_LEFT + round(width * index / 3) for index in range(4)]
    # Restore the original ramp where the previous tick strokes intersect it.
    after.paste(before.crop((BAR_LEFT, TICK_TOP - 1, BAR_RIGHT, TICK_TOP)), (BAR_LEFT, TICK_TOP))
    after.paste(WHITE, (BAR_LEFT, TICK_TOP + 1, BAR_RIGHT, TICK_BOTTOM))
    after.paste(WHITE, (BAR_LEFT - 25, TICK_LABEL_TOP, BAR_RIGHT + 25, TICK_LABEL_BOTTOM))
    for source_x, target_x in zip(original_ticks, ticks):
        stroke = before.crop((source_x, TICK_TOP, source_x + 1, TICK_BOTTOM))
        assert stroke.getextrema() == ((54, 54),) * 3
        after.paste(stroke, (target_x, TICK_TOP))
        glyph = before.crop((source_x - 25, TICK_LABEL_TOP, source_x + 25, TICK_LABEL_BOTTOM))
        after.paste(glyph, (target_x - 25, TICK_LABEL_TOP))
    return [
        (BAR_LEFT, TICK_TOP, BAR_RIGHT, TICK_BOTTOM),
        (BAR_LEFT - 25, TICK_LABEL_TOP, BAR_RIGHT + 25, TICK_LABEL_BOTTOM),
    ], ticks


def verify(before, saved, tiles, ticks, edit_boxes):
    baseline, candidate = np.asarray(before), np.asarray(saved)
    mask = np.zeros(baseline.shape[:2], dtype=bool)
    for left, top, right, bottom in edit_boxes:
        mask[top:bottom, left:right] = True
    changes = np.any(candidate != baseline, axis=-1)
    assert changes.any() and not changes[~mask].any()
    for tile in tiles:
        left, top, _, _ = tile["box_xyxy"]
        assert list(saved.getpixel((left + 2, top + 2))) == tile["background_rgb"]
    for y in range(TICK_TOP + 1, TICK_BOTTOM):
        assert np.flatnonzero(np.any(candidate[y, BAR_LEFT:BAR_RIGHT] != 255, axis=-1)).tolist() == [
            x - BAR_LEFT for x in ticks
        ]
    assert saved.crop(LEGEND_ENTRY).getextrema() == ((255, 255),) * 3
    return int(changes.sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="Figure 3 PNG from the pinned commit")
    parser.add_argument("--scores", type=Path, required=True, help="Figure 3 retained-cell scores from the pinned commit")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verification", type=Path, required=True)
    args = parser.parse_args()
    assert digest(args.baseline) == BASELINE_SHA256, "Unexpected Figure 3 baseline"
    assert digest(args.scores) == SCORES_SHA256, "Unexpected Figure 3 retained scores"
    with Image.open(args.baseline) as source:
        assert source.size == (1598, 1487) and source.mode == "RGB"
        before = source.copy()
    after = before.copy()
    tiles = recolor_tiles(before, after, read_scores(args.scores))
    colorbar_boxes, ticks = update_colorbar(before, after)
    assert not np.all(np.asarray(before.crop(LEGEND_ENTRY)) == 255)
    after.paste(WHITE, LEGEND_ENTRY)
    after.save(args.output, optimize=True, **before.info)
    edit_boxes = [tile["box_xyxy"] for tile in tiles] + colorbar_boxes + [LEGEND_ENTRY]
    with Image.open(args.output) as saved:
        assert saved.size == before.size and saved.mode == before.mode and saved.info == before.info
        pixels_changed = verify(before, saved, tiles, ticks, edit_boxes)

    report = {
        "baseline_commit": BASELINE_COMMIT,
        "baseline_sha256": BASELINE_SHA256,
        "retained_scores_sha256": SCORES_SHA256,
        "candidate_sha256": digest(args.output),
        "dimensions_px": before.size,
        "panel_3c_domain": [0, 0.75],
        "panel_3c_tick_labels": TICK_TEXT,
        "panel_3c_tick_positions": ticks,
        "panel_3c_values": tiles,
        "panel_3e_removed_legend_entry": "Outside vocabulary",
        "edited_boxes_xyxy": edit_boxes,
        "pixels_changed": pixels_changed,
        "pixels_changed_outside_edited_boxes": 0,
    }
    args.verification.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
