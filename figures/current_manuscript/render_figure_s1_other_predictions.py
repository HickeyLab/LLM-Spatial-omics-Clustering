"""Relabel the existing final prediction column in both Figure S1 panels."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont


BASELINE_COMMIT = "fb17b095c4c14d445fc9415294ddc03849425965"
BASELINE_SHA256 = "b80986103cc01ea29a2a367574ed9b5c5f1ccce8c47dbb47b5921849bcdc04c5"
SIZE = (3420, 2052)
DPI = 600
FONT_PT = 5.5
SUPERSAMPLE = 8
ORIGINAL_LABEL = "Outside vocabulary"
NEW_LABEL = "Other predictions"
LABEL_BOXES = ((1578, 1430, 1635, 1829), (3288, 1430, 3345, 1829))
ORIGINAL_INK_BOXES = ((1584, 1437, 1629, 1827), (3294, 1437, 3339, 1827))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rotated_ink(label, typeface):
    width, height = 500, 80
    mask = Image.new("L", (width * SUPERSAMPLE, height * SUPERSAMPLE))
    drawer = ImageDraw.Draw(mask)
    drawer.text((480 * SUPERSAMPLE, 58 * SUPERSAMPLE), label, font=typeface, fill=255, anchor="rs")
    mask = mask.transpose(Image.Transpose.ROTATE_90)
    return mask.resize((height, width), Image.Resampling.LANCZOS)


def update_label(before, after, box, expected_ink, original_mask, new_mask):
    existing = before.crop(box)
    ink = ImageChops.invert(existing.convert("L")).getbbox()
    actual_ink = tuple(ink[i] + box[i % 2] for i in range(4))
    assert actual_ink == expected_ink
    template_box = original_mask.getbbox()
    replacement_box = new_mask.getbbox()
    offset_x = expected_ink[0] - template_box[0]
    offset_y = expected_ink[1] - template_box[1]
    left, top, right, bottom = replacement_box
    position = (left + offset_x, top + offset_y, right + offset_x, bottom + offset_y)
    assert box[0] <= position[0] < position[2] <= box[2]
    assert box[1] <= position[1] < position[3] <= box[3]
    after.paste("white", box)
    after.paste((0, 0, 0), position[:2], new_mask.crop(replacement_box))
    return position


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--font", type=Path, required=True, help="Arial Regular TrueType font")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verification", type=Path, required=True)
    args = parser.parse_args()
    if digest(args.baseline) != BASELINE_SHA256:
        parser.error("Baseline PNG does not match the pinned Figure S1.")

    font = ImageFont.truetype(str(args.font), FONT_PT * DPI / 72 * SUPERSAMPLE)
    assert font.getname() == ("Arial", "Regular"), font.getname()
    original_mask = rotated_ink(ORIGINAL_LABEL, font)
    new_mask = rotated_ink(NEW_LABEL, font)
    with Image.open(args.baseline) as source:
        assert source.size == SIZE and source.mode == "RGB"
        original = source.copy()
    artwork = original.copy()
    positions = [
        update_label(original, artwork, box, ink, original_mask, new_mask)
        for box, ink in zip(LABEL_BOXES, ORIGINAL_INK_BOXES, strict=True)
    ]
    artwork.save(args.output, optimize=True, **original.info)
    with Image.open(args.output) as saved:
        assert saved.size == original.size and saved.mode == original.mode and saved.info == original.info
        difference = ImageChops.difference(original, saved)
        for box in LABEL_BOXES:
            assert difference.crop(box).getbbox() is not None
            difference.paste("black", box)
        assert difference.getbbox() is None

    report = {
        "baseline_commit": BASELINE_COMMIT,
        "baseline_sha256": BASELINE_SHA256,
        "candidate_sha256": digest(args.output),
        "dimensions_px": SIZE,
        "dpi": original.info["dpi"],
        "edited_tick_text": NEW_LABEL,
        "font": font.getname(), "font_pt": FONT_PT, "rotation_degrees": 90,
        "label_ink_boxes_xyxy": positions, "edit_boxes_xyxy": LABEL_BOXES,
        "pixel_identical_outside_edit_boxes": True,
    }
    args.verification.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
