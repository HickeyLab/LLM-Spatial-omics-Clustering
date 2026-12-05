#!/usr/bin/env python3
"""Add the approved Figure S4 map frames and reposition its original scale bar."""

import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

SOURCE_HASH = '6a35fc7ab8d878c8019b5a3c806c49a5aeb58642'
INSET_FRAMES = ((142, 207, 476, 552), (143, 2007, 476, 2352))
REFERENCE_ZOOM_FRAMES = ((75, 642, 902, 1432), (75, 2442, 902, 3232))
MAP_COLUMNS = ((1101, 1928), (2037, 2864), (2973, 3800))
MAP_ROWS = ((207, 996), (1077, 1867), (2007, 2797), (2877, 3696))
ORIGINAL_BAR = (375, 1564, 604, 1569)
ORIGINAL_LABEL = (184, 1621, 794, 1661)
NEW_BAR_ORIGIN = (76, 1493)
LABEL_TEXT = '2,000 source-coordinate units'
LABEL_GAP = 23
LABEL_FONT = Path('/System/Library/Fonts/Supplemental/Arial.ttf')


def style(source, destination, font_path):
    payload = source.read_bytes()
    git_blob = b'blob ' + str(len(payload)).encode() + b'\0' + payload
    if hashlib.sha1(git_blob).hexdigest() != SOURCE_HASH:
        raise ValueError('The input differs from the verified Figure S4 source image.')

    original = Image.open(source).convert('RGB')
    image = original.copy()
    draw = ImageDraw.Draw(image)
    map_frames = tuple(
        (x0, y0, x1, y1)
        for y0, y1 in MAP_ROWS
        for x0, x1 in MAP_COLUMNS
    )
    for frame in (*INSET_FRAMES, *REFERENCE_ZOOM_FRAMES, *map_frames):
        draw.rectangle(frame, outline='#c9ced1', width=3)

    bar = original.crop(ORIGINAL_BAR)
    for x0, y0, x1, y1 in (ORIGINAL_BAR, ORIGINAL_LABEL):
        draw.rectangle((x0, y0, x1 - 1, y1 - 1), fill='white')
    bar_x, bar_y = NEW_BAR_ORIGIN
    image.paste(bar, NEW_BAR_ORIGIN)

    font = ImageFont.truetype(font_path, 42)
    _, top, _, bottom = font.getbbox(LABEL_TEXT)
    label_x = bar_x + bar.width + LABEL_GAP
    label_top = round(bar_y + bar.height / 2 - (bottom + top) / 2)
    draw.text((label_x, label_top), LABEL_TEXT, font=font, fill='black')

    moved_bar = (bar_x, bar_y, bar_x + bar.width, bar_y + bar.height)
    assert image.crop(moved_bar).tobytes() == bar.tobytes()

    # Frame lines, bar and label are in original white space. The only source
    # ink removed is the old bar and its label.
    unchanged = image.copy()
    for box in (ORIGINAL_BAR, ORIGINAL_LABEL):
        unchanged.paste(original.crop(box), box[:2])
    inverse_red, inverse_green, inverse_blue = ImageChops.invert(original).split()
    source_ink = ImageChops.lighter(ImageChops.lighter(inverse_red, inverse_green), inverse_blue)
    source_ink_mask = source_ink.point(lambda n: 255 if n else 0)
    differences = ImageChops.difference(original, unchanged)
    empty = Image.new('RGB', original.size)
    ink_differences = Image.composite(differences, empty, source_ink_mask)
    if ink_differences.getbbox():
        raise ValueError(f'New artwork overlaps original ink within {ink_differences.getbbox()}.')

    image.save(destination, dpi=(600, 600), optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--font', type=Path, default=LABEL_FONT)
    args = parser.parse_args()
    style(args.source, args.destination, args.font)


if __name__ == '__main__':
    main()
