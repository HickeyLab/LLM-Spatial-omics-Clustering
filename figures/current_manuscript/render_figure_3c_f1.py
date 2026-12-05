"""Render the Figure 3C unit-scale heatmap on the saved manuscript artwork."""

import argparse
import csv
import hashlib
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
SOURCE_SHA256 = '0db2b75fbe0f94109fef1e20a195635e284e80aabe289b5b8ad92c53040de8ae'
METHODS = ('Leiden', 'PIXIE', 'SpatialSort', 'FlowSOM')
CELL_COLUMNS = ((946, 1053), (1056, 1163), (1166, 1273), (1276, 1383))
CELL_ROWS = ((350, 403), (406, 459), (462, 515), (518, 571))
BAR_BOX = (944, 601, 1384, 614)
LEGEND_BOX = (912, 573, 1416, 641)
FONT_SCALE = 4


def read_macro_f1():
    rows = []
    for table in ('S8c', 'S8b', 'S8a'):
        with (ROOT / 'data/source_data' / f'Table_{table}.csv').open(newline='') as stream:
            scores = {
                row['Clustering method']: Decimal(row['Macro-F1'])
                for row in csv.DictReader(stream)
                if row['Input'] == 'Means and positive fractions for all 47 markers'
            }
        rows.append([scores[method] for method in METHODS])
    with (ROOT / 'figures/current_manuscript/figure_3bc_deepseek_scores.csv').open(newline='') as stream:
        scores = {
            row['method']: Decimal(row['rerun_macro_f1'])
            for row in csv.DictReader(stream)
        }
    rows.append([scores[method] for method in METHODS])
    if any(not 0 <= score <= 1 for row in rows for score in row):
        raise ValueError('Figure 3C macro-F1 values must be on the unit scale.')
    return rows


def draw_label(artwork, text, center, font):
    left, top, right, bottom = font.getbbox(text)
    mask = Image.new('L', (right - left, bottom - top))
    ImageDraw.Draw(mask).text((-left, -top), text, fill=255, font=font)
    mask = mask.crop(mask.getbbox())
    mask = mask.resize(
        (round(mask.width / FONT_SCALE), round(mask.height / FONT_SCALE)),
        Image.Resampling.LANCZOS,
    )
    x, y = center
    artwork.paste((0, 0, 0), (round(x - mask.width / 2), round(y - mask.height / 2)), mask)


def render(source, font_path):
    artwork = source.copy()
    font = ImageFont.truetype(str(font_path), 20 * FONT_SCALE)
    bar_left, bar_top, bar_right, bar_bottom = BAR_BOX
    palette = source.crop((bar_left, 607, bar_right, 608))
    for scores, (top, bottom) in zip(read_macro_f1(), CELL_ROWS, strict=True):
        for score, (left, right) in zip(scores, CELL_COLUMNS, strict=True):
            color = palette.getpixel((round(score * (palette.width - 1)), 0))
            artwork.paste(color, (left, top, right, bottom))
            draw_label(artwork, f'{score:.3f}', ((left + right) / 2, (top + bottom) / 2 - 2), font)

    artwork.paste((255, 255, 255), LEGEND_BOX)
    artwork.paste(palette.resize((palette.width, bar_bottom - bar_top)), (bar_left, bar_top))
    draw_label(artwork, 'Macro-F1', ((bar_left + bar_right) / 2, 586), font)
    tick_labels = ('0', '0.25', '0.50', '0.75', '1')
    draw = ImageDraw.Draw(artwork)
    for index, label in enumerate(tick_labels):
        x = round(bar_left + index * (palette.width - 1) / 4)
        draw.line((x, bar_bottom - 1, x, bar_bottom + 3), fill=(54, 54, 54))
        draw_label(artwork, label, (x, 628), font)
    return artwork


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Original Figure 3 PNG from commit cac950e')
    parser.add_argument('output', type=Path)
    parser.add_argument('--font', type=Path, default=Path('/System/Library/Fonts/Supplemental/Arial.ttf'))
    args = parser.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != SOURCE_SHA256:
        parser.error('the source must match the published 1598 × 1487 Figure 3 before this revision')
    with Image.open(args.source) as source:
        render(source, args.font).save(args.output)


if __name__ == '__main__':
    main()
