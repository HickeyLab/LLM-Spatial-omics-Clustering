"""Apply the approved map frames and calibrated bars to canonical figure PNGs."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont


FRAME = (201, 206, 209)
INK = (32, 34, 34)
ARIAL = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
SOURCE_HASHES = {
    "Figure_2.png": "8e9ef936936685d369365482f8578498796a2bb111a0b91f901f8dd004900d64",
    "Figure_3.png": "cc143b7c82598f572316bc7e9bca82aa06ea15e85348de2e328f2317ee59268d",
    "Figure_4_Continuation.png": "de06fdd093c646bb66c748e6ffcf9d621d1ed66669bb858ae4f5bd934fc0a032",
}
SOURCE_UM_PER_PX = 0.37744


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def frame_mask(shape, box, width=1):
    """Return the pixels along an inclusive rectangular perimeter."""
    x0, y0, x1, y1 = box
    mask = np.zeros(shape[:2], dtype=bool)
    mask[y0 : y0 + width, x0 : x1 + 1] = True
    mask[y1 - width + 1 : y1 + 1, x0 : x1 + 1] = True
    mask[y0 : y1 + 1, x0 : x0 + width] = True
    mask[y0 : y1 + 1, x1 - width + 1 : x1 + 1] = True
    return mask


def scale_mark(art, x, y, width, font_px, font_path):
    """Place a 1 mm scale line and its label over verified blank space."""
    overlay = Image.new("RGBA", (art.shape[1], art.shape[0]))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((x, y - 1, x + width - 1, y), fill=INK)
    draw.text(
        (x + width + 10, y - 1),
        "1 mm",
        font=ImageFont.truetype(str(font_path), font_px),
        fill=INK,
        anchor="lm",
    )
    mask = np.asarray(overlay)[:, :, 3] != 0
    assert np.all(art[mask] == 255), "Scale mark overlaps existing artwork"
    result = Image.alpha_composite(Image.fromarray(art).convert("RGBA"), overlay)
    return np.asarray(result.convert("RGB")).copy(), mask


def style_2c(source, font_path):
    box = (1115, 373, 1370, 648)
    frame = frame_mask(source.shape, box)
    assert np.all(source[frame] == 255), "New frame touches plotted cells"
    art = source.copy()
    art[frame] = FRAME
    line_start, line_y, line_px = box[0], 671, 71
    art, scale = scale_mark(art, line_start, line_y, line_px, 17, font_path)
    return art, frame | scale, {
        "panel": "2C",
        "map_frame_xyxy_inclusive": box,
        "bar": {
            "label": "1 mm",
            "start_x": line_start,
            "center_y": line_y - 0.5,
            "raster_width_px": line_px,
            "calibrated_raster_width_px_before_rounding": 70.936,
            "source_calibration_um_per_raw_px": SOURCE_UM_PER_PX,
        },
        "original_map_pixels_unchanged": True,
    }


def style_3e(source, font_path):
    boxes = (
        (832, 743, 1068, 961),
        (1095, 743, 1331, 961),
        (1358, 743, 1594, 961),
        (832, 1030, 1068, 1248),
        (1095, 1030, 1331, 1248),
    )
    frame = np.zeros(source.shape[:2], dtype=bool)
    for box in boxes:
        frame |= frame_mask(source.shape, box)
    # Preserve the antialiasing and cell-color residuals where the original
    # one-pixel spine crosses a marker. The modal original spine is #b7b7b7.
    old_frame = source[frame].astype(np.int16)
    assert np.count_nonzero(np.all(old_frame == 183, axis=1)) > 0.8 * len(old_frame)
    art = source.copy()
    art[frame] = old_frame + np.array(FRAME, dtype=np.int16) - 183

    # Insert the same gap as the preview without changing the figure size.
    # The lower map row, headings, and legend move together at unit scale.
    right_x, lower_y, dy = 805, 991, 25
    before_shift = art.copy()
    assert np.all(before_shift[-dy:, right_x:] == 255)
    art[lower_y:, right_x:] = 255
    art[lower_y + dy :, right_x:] = before_shift[lower_y:-dy, right_x:]
    assert np.array_equal(art[lower_y + dy :, right_x:], before_shift[lower_y:-dy, right_x:])
    for x0, y0, x1, y1 in boxes:
        offset = dy if y0 >= lower_y else 0
        assert np.array_equal(
            art[y0 + offset + 1 : y1 + offset, x0 + 1 : x1],
            source[y0 + 1 : y1, x0 + 1 : x1],
        )
    allowed = frame.copy()
    allowed[lower_y:, right_x:] = True

    line_start, line_y, line_px = boxes[0][0], 983, 63
    art, scale = scale_mark(art, line_start, line_y, line_px, 18, font_path)
    assert np.array_equal(art[:700], source[:700]), "Panels 3A–D were affected"
    return art, allowed | scale, {
        "panel": "3E",
        "source_map_frames_xyxy_inclusive": boxes,
        "lower_row_and_legend_offset_xy": [0, dy],
        "bar": {
            "label": "1 mm",
            "start_x": line_start,
            "center_y": line_y - 0.5,
            "raster_width_px": line_px,
            "calibrated_raster_width_px_before_rounding": 62.694,
            "source_calibration_um_per_raw_px": SOURCE_UM_PER_PX,
        },
        "all_five_map_interiors_pixel_exact": True,
        "figure_3c_unit_scale_pixel_exact": True,
    }


def style_4c(source):
    boxes = ((77, 205, 1515, 1643), (1559, 205, 2997, 1643))
    frame = np.zeros(source.shape[:2], dtype=bool)
    for box in boxes:
        frame |= frame_mask(source.shape, box, width=3)
    assert np.all(source[frame] == 200), "Unexpected old Figure 4C frame pixels"
    art = source.copy()
    art[frame] = FRAME

    # Move the existing calibrated line and 2,000 px label together without
    # resampling. The line was inset 20 artwork pixels from the first frame.
    x0, y0, x1, y1 = 97, 1686, 604, 1728
    dx, dy = -20, -5
    ink = source[y0:y1, x0:x1].copy()
    ink_mask = np.any(ink != 255, axis=2)
    allowed = frame.copy()
    allowed[y0:y1, x0:x1] |= ink_mask
    art[y0:y1, x0:x1] = 255
    new_box = np.s_[y0 + dy : y1 + dy, x0 + dx : x1 + dx]
    assert np.all(art[new_box] == 255), "Scale-bar move touches unrelated artwork"
    art[new_box] = ink
    allowed[new_box] |= ink_mask
    assert np.array_equal(art[new_box], ink)
    return art, allowed, {
        "panel": "4C",
        "map_frames_xyxy_inclusive": boxes,
        "bar": {
            "label": "2,000 px",
            "old_start_x": x0,
            "new_start_x": x0 + dx,
            "translation_xy": [dx, dy],
            "preserved_raster_width_px": 292,
            "scale_line_and_label_pixel_exact_after_translation": True,
        },
        "map_interiors_and_legend_pixel_exact": True,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Directory containing the three canonical PNGs")
    parser.add_argument("output", type=Path, help="Directory for the revised PNGs and receipt")
    parser.add_argument("--font", type=Path, default=ARIAL, help="Path to Arial Regular")
    args = parser.parse_args()
    assert args.source.resolve() != args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    receipt = {"frame_color": "#c9ced1", "source_calibration_um_per_raw_px": SOURCE_UM_PER_PX, "figures": {}}
    transformations = [partial(style_2c, font_path=args.font), partial(style_3e, font_path=args.font), style_4c]
    for name, transform in zip(SOURCE_HASHES, transformations, strict=True):
        source_path = args.source / name
        hash_before = file_hash(source_path)
        assert hash_before == SOURCE_HASHES[name], f"Unrecognized source version for {name}"
        with Image.open(source_path) as image:
            metadata = {key: image.info[key] for key in ("dpi", "icc_profile") if key in image.info}
            original = np.asarray(image.convert("RGB"))
        result, allowed, details = transform(original)
        changed = np.any(result != original, axis=2)
        assert np.any(changed) and not np.any(changed & ~allowed)
        output_path = args.output / name
        Image.fromarray(result).save(output_path, optimize=True, **metadata)
        with Image.open(output_path) as reopened:
            assert np.array_equal(np.asarray(reopened.convert("RGB")), result)
        receipt["figures"][name] = {
            **details,
            "source_sha256": hash_before,
            "output_sha256": file_hash(output_path),
            "raster_dimensions_px": [original.shape[1], original.shape[0]],
            "changed_pixels": int(changed.sum()),
            "unrelated_changed_pixels": 0,
        }
    (args.output / "verification.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
