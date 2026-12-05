"""Frame the published S10 viewports and relocate its calibrated atlas scale."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


FIGURE_SHA256 = "337c4f960d3350d1a2bf24c5e37b9aa48b6ade150912ef390e9dce7996cd27c6"
FIELDS_SHA256 = "f8b7c89573741c9273a1bca7267856a880902cab77427ed49d6566f9d5a899e1"
TILE_HASHES_SHA256 = "68df0010d87c90c542d0642d19831a19e4750b6e3674c9ab6d2a3801aad76a47"
FRAME_COLOR = (201, 206, 209)
ATLAS_FRAME_WIDTH = 3
ORIGINAL_SCALE = (3400, 2766, 3658, 2799)
ORIGINAL_LINE = (3400, 2781, 3462, 2786)
CROPS_Y = (3208, 4105)
CROP_FRAMES = (
    ((74, 970), 2),
    ((1015, 1912), 3),
    ((1982, 2879), 3),
    ((2924, 3820), 2),
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def atlas_tiles():
    """Return the 64 published viewports in row-major order."""
    tiles = []
    for row in range(8):
        for column in range(8):
            x0 = 523 + column * 415
            y0 = 105 + row * 328
            tiles.append((x0, y0, x0 + 295, y0 + 310))
    return tiles


def tile_hashes(image, tiles):
    return [sha256(image.crop(box).tobytes()) for box in tiles]


def border_strips(outer, inner):
    left, top, right, bottom = outer
    x0, y0, x1, y1 = inner
    return (
        (left, top, right, y0),
        (left, y1, right, bottom),
        (left, y0, x0, y1),
        (x1, y0, right, y1),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_figure", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()

    assert sha256(args.source_figure.read_bytes()) == FIGURE_SHA256
    tiles = atlas_tiles()

    with Image.open(args.source_figure) as image:
        assert image.size == (3900, 4196) and image.mode == "RGB"
        dpi = image.info["dpi"]
        source = image.copy()
    original_tile_hashes = tile_hashes(source, tiles)
    assert sha256("".join(original_tile_hashes).encode()) == TILE_HASHES_SHA256
    result = source.copy()
    frame_strips = []

    for x0, y0, x1, y1 in tiles:
        width = ATLAS_FRAME_WIDTH
        outer = (x0 - width, y0 - width, x1 + width, y1 + width)
        frame_strips.extend(border_strips(outer, (x0, y0, x1, y1)))

    companion_interiors = []
    y0, y1 = CROPS_Y
    for (x0, x1), side_width in CROP_FRAMES:
        outer = (x0, y0, x1, y1)
        inner = (x0 + side_width, y0 + 3, x1 - side_width, y1 - 3)
        strips = border_strips(outer, inner)
        for strip in strips:
            assert source.crop(strip).getextrema() == ((180, 180), (189, 189), (199, 199))
        frame_strips.extend(strips)
        companion_interiors.append(inner)

    for strip in frame_strips:
        result.paste(FRAME_COLOR, strip)

    scale = source.crop(ORIGINAL_SCALE)
    line = source.crop(ORIGINAL_LINE)
    assert line.size == (62, 5) and line.getextrema() == ((0, 0), (0, 0), (0, 0))
    new_x = tiles[0][0]
    new_scale = (new_x, ORIGINAL_SCALE[1], new_x + scale.width, ORIGINAL_SCALE[3])
    destination = source.crop(new_scale)
    assert destination.getextrema() == ((255, 255), (255, 255), (255, 255))
    result.paste("white", ORIGINAL_SCALE)
    result.paste(scale, new_scale)

    assert tile_hashes(result, tiles) == original_tile_hashes
    for box in companion_interiors:
        assert source.crop(box).tobytes() == result.crop(box).tobytes()
    assert result.crop(new_scale).tobytes() == scale.tobytes()
    changed = ImageChops.difference(source, result)
    for box in (*frame_strips, ORIGINAL_SCALE, new_scale):
        changed.paste("black", box)
    assert changed.getbbox() is None

    output = args.output_directory
    output.mkdir(parents=True, exist_ok=True)
    artwork = output / "Figure_S10.png"
    result.save(artwork, dpi=dpi, optimize=True)
    with Image.open(artwork) as saved:
        assert saved.size == source.size and saved.info["dpi"] == dpi
        assert saved.tobytes() == result.tobytes()

    preview = result.copy()
    preview.thumbnail((1200, 1250), Image.Resampling.LANCZOS)
    preview.save(output / "Figure_S10_preview.png", optimize=True)

    report = {
        "source_artwork_sha256": FIGURE_SHA256,
        "source_field_manifest_sha256": FIELDS_SHA256,
        "original_atlas_tile_hashes_sha256": TILE_HASHES_SHA256,
        "artwork_sha256": sha256(artwork.read_bytes()),
        "size_px": list(result.size),
        "dpi": list(dpi),
        "frame_rgb": list(FRAME_COLOR),
        "atlas_frame_width_px": ATLAS_FRAME_WIDTH,
        "verified_unchanged_atlas_tiles": len(tiles),
        "verified_unchanged_companion_interiors_including_200_um_bars": len(companion_interiors),
        "atlas_scale_bar_px": line.width,
        "atlas_scale_label": "0.75 mm",
        "atlas_scale_original_box_px": ORIGINAL_SCALE,
        "atlas_scale_new_box_px": new_scale,
        "pixels_outside_frames_and_scale_transfer_unchanged": True,
    }
    (output / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
