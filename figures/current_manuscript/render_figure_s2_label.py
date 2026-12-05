"""Update the axis wording on the frozen 600 dpi Figure S2 artwork.

Use the image at figures/current_manuscript/PNG/Figure_S2.png in commit
d6820ad874b56585578916a8db66b899d82a3b57 as the baseline. The original
plot, points, and panel layout remain as drawn in that image.
"""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

BASELINE_SHA256 = "fc909983404c84fcd0b5a776882196ea825bc27e81446abdb47ff507239a642f"
BASELINE_SIZE = (3900, 2130)
LABEL_BAND = (1600, 1767, 2650, 1885)
OLD_LABEL_BOUNDS = (1910, 1802, 2341, 1850)
DISPLAY_WIDTH_INCHES = 5.69
LABEL_SIZE_AT_DISPLAY_PT = 5.5
NEW_LABEL = "Evaluated cells excluded (%)"
DEFAULT_FONT = Path("/System/Library/Fonts/Supplemental/Arial.ttf")


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(source, destination, arial_font):
    if checksum(source) != BASELINE_SHA256:
        raise ValueError("Expected the frozen Figure S2 PNG from the Dec. 5 publication snapshot.")

    with Image.open(source) as opened:
        original = opened.convert("RGB")
        dpi = opened.info["dpi"]
    assert original.size == BASELINE_SIZE

    band = original.crop(LABEL_BAND)
    white_band = Image.new("RGB", band.size, "white")
    local_box = ImageChops.difference(band, white_band).getbbox()
    assert local_box
    old_bounds = tuple(value + LABEL_BAND[index % 2] for index, value in enumerate(local_box))
    assert old_bounds == OLD_LABEL_BOUNDS

    # Match the typography at the recorded manuscript placement width.
    antialias_scale = 4
    font_pixels = LABEL_SIZE_AT_DISPLAY_PT * original.width / (DISPLAY_WIDTH_INCHES * 72)
    font = ImageFont.truetype(str(arial_font), round(font_pixels * antialias_scale))
    left, top, right, bottom = font.getbbox(NEW_LABEL)
    padding = antialias_scale * 3
    alpha = Image.new("L", (right - left + 2 * padding, bottom - top + 2 * padding))
    ImageDraw.Draw(alpha).text((padding - left, padding - top), NEW_LABEL, fill=255, font=font)
    alpha = alpha.resize(
        (round(alpha.width / antialias_scale), round(alpha.height / antialias_scale)),
        Image.Resampling.LANCZOS,
    )
    alpha = alpha.crop(alpha.getbbox())
    center_x = (old_bounds[0] + old_bounds[2]) / 2
    center_y = (old_bounds[1] + old_bounds[3]) / 2
    text_x = round(center_x - alpha.width / 2)
    text_y = round(center_y - alpha.height / 2)
    assert LABEL_BAND[0] < text_x < text_x + alpha.width < LABEL_BAND[2]
    assert LABEL_BAND[1] < text_y < text_y + alpha.height < LABEL_BAND[3]

    revised = original.copy()
    revised.paste("white", LABEL_BAND)
    revised.paste("black", (text_x, text_y, text_x + alpha.width, text_y + alpha.height), alpha)
    differences = ImageChops.difference(original, revised).getbbox()
    assert differences
    assert all(LABEL_BAND[i] <= differences[i] for i in (0, 1))
    assert all(differences[i] <= LABEL_BAND[i] for i in (2, 3))
    revised.save(destination, dpi=dpi, optimize=True)
    with Image.open(destination) as readback:
        assert readback.size == BASELINE_SIZE
        assert readback.info["dpi"] == dpi
        assert ImageChops.difference(revised, readback.convert("RGB")).getbbox() is None
    return {
        "baseline_sha256": BASELINE_SHA256,
        "artwork_sha256": checksum(destination),
        "dimensions_px": list(BASELINE_SIZE),
        "dpi": dpi,
        "xlabel": NEW_LABEL,
        "xlabel_size_at_manuscript_placement_pt": LABEL_SIZE_AT_DISPLAY_PT,
        "changed_pixels_bbox": differences,
        "pixels_outside_x_axis_label_band_unchanged": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="Frozen Figure S2 PNG before the label update")
    parser.add_argument("output", type=Path, help="Destination PNG")
    parser.add_argument("--arial-font", type=Path, default=DEFAULT_FONT)
    args = parser.parse_args()
    print(json.dumps(render(args.baseline, args.output, args.arial_font), indent=2))
