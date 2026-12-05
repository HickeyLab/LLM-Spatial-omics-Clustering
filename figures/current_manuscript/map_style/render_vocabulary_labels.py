"""Render vocabulary legend labels on the published map figures."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageDraw, ImageFont


SOURCE_COMMIT = "6ec04f8308d5c5abb64d250041116cd53be1db09"
SOURCE_DIRECTORY = "figures/current_manuscript/PNG"
ARIAL = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
LABEL = "Outside vocabulary"
LABEL_PLACEMENTS = {
    "Figure_3.png": (
        "5f89b0cec2d239e3814a235e030f93978507fa7c24859941c5a567732cbc1779",
        (1418, 1407, 1598, 1431),
        (1421, 1405),
        20,
    ),
    "Figure_S10.png": (
        "f9de8594b97ea8b3c3e9b7abf4e89ee143c026ead4738790b31ec9a5f4517338",
        (3264, 2963, 3730, 3017),
        (3272, 2957),
        45,
    ),
}


def replace_label(source, box, origin, font):
    result = source.copy()
    result.paste("white", box)
    draw = ImageDraw.Draw(result)
    left, top, right, bottom = draw.textbbox(origin, LABEL, font=font)
    if not (box[0] <= left and box[1] <= top and right <= box[2] and bottom <= box[3]):
        raise ValueError("Replacement label does not fit its existing legend box.")
    draw.text(origin, LABEL, font=font, fill="black")
    difference = ImageChops.difference(source, result)
    if difference.getbbox() is None:
        raise ValueError("The published legend was not changed.")
    difference.paste("black", box)
    if difference.getbbox() is not None:
        raise ValueError("The update changed pixels outside the legend text box.")
    return result


def main(output, font_path):
    output.mkdir(parents=True, exist_ok=True)
    for filename, (expected_hash, box, origin, size) in LABEL_PLACEMENTS.items():
        data = subprocess.check_output(["git", "show", f"{SOURCE_COMMIT}:{SOURCE_DIRECTORY}/{filename}"])
        if sha256(data).hexdigest() != expected_hash:
            raise ValueError(f"Unexpected source checksum for {filename}.")
        with Image.open(BytesIO(data)) as source:
            font = ImageFont.truetype(str(font_path), size)
            result = replace_label(source, box, origin, font)
            metadata = {key: source.info[key] for key in ("dpi", "icc_profile") if key in source.info}
            result.save(output / filename, optimize=True, **metadata)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", type=Path, default=ARIAL)
    args = parser.parse_args()
    main(args.output, args.font)
