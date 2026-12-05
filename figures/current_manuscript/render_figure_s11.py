"""Render the standalone paired-reference agreement figure at publication size."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

from PIL import Image, ImageDraw, ImageFont

DPI = 600
SIZE = (3414, 1440)
DPI_METADATA = (DPI, DPI)
BODY_POINTS = 5.5
ARIAL_DIRECTORY = Path("/System/Library/Fonts/Supplemental")
DONORS = ("B004", "B005", "B006", "B008", "B009", "B010", "B011", "B012")
INK = "#000000"
TEAL = "#176982"
ROW_BAND = "#f0f3f4"
RULE = "#b2b7b8"
GRID = "#e9ebec"
ALT_TEXT = (
    "Dot plot and table of agreement between the GARDEN benchmark and Dryad atlas reference labels "
    "across eight HuBMAP donors. Donor agreement ranges from 60.1% to 65.5%, the equal-donor mean "
    "is 62.97%, and the table totals 507,333 matched cell pairs."
)


def read_scores(source):
    with source.open(newline="", encoding="utf-8") as handle:
        rows = [
            {
                "donor": row["donor"],
                "geometric_matches": int(row["geometric_matches"]),
                "cell_pairs": int(row["shared_vocabulary_pairs"]),
                "agreement": float(row["reference_agreement_pct"]),
            }
            for row in csv.DictReader(handle)
        ]
    if tuple(row["donor"] for row in rows) != (*DONORS, "All eight donors"):
        raise ValueError("Expected eight ordered donor rows and the equal-donor summary.")
    donors, summary = rows[:-1], rows[-1]
    if any(not 0 < row["cell_pairs"] <= row["geometric_matches"] for row in donors):
        raise ValueError("Invalid matched-pair counts.")
    for key in ("cell_pairs", "geometric_matches"):
        if sum(row[key] for row in donors) != summary[key]:
            raise ValueError(f"{key} does not sum to the recorded total.")
    if abs(mean(row["agreement"] for row in donors) - summary["agreement"]) > 1e-10:
        raise ValueError("The recorded summary disagrees with the equal-donor mean.")
    return rows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(scores, font_dir):
    figure = Image.new("RGB", SIZE, "white")
    draw = ImageDraw.Draw(figure)
    body_pixels = round(BODY_POINTS * DPI / 72)
    regular = ImageFont.truetype(str(font_dir / "Arial.ttf"), body_pixels)
    bold = ImageFont.truetype(str(font_dir / "Arial Bold.ttf"), body_pixels)

    table_left, table_right = 103, 3322
    count_right = 785
    plot_left, plot_right = 910, 3185
    rows_top, row_height = 144, 116
    plot_bottom = rows_top + row_height * len(scores)
    tick_values = (45, 50, 55, 60, 65, 70)

    def score_x(value):
        return round(plot_left + (plot_right - plot_left) * (value - 45) / 25)

    for index in range(len(scores)):
        row_top = rows_top + index * row_height
        if index % 2 == 0:
            draw.rectangle((table_left, row_top, table_right, row_top + row_height - 1), fill=ROW_BAND)

    for tick in tick_values:
        x = score_x(tick)
        draw.line((x, rows_top, x, plot_bottom), fill=GRID, width=3)
        draw.line((x, plot_bottom, x, plot_bottom + 19), fill=RULE, width=4)
        draw.text((x, plot_bottom + 51), str(tick), fill=INK, font=regular, anchor="mm")
    draw.line((plot_left, plot_bottom, plot_right, plot_bottom), fill=RULE, width=4)
    draw.text(((plot_left + plot_right) // 2, plot_bottom + 125), "Agreement between reference labels (%)",
              fill=INK, font=regular, anchor="mm")
    draw.text((table_left + 26, 88), "Donor", fill=INK, font=regular, anchor="lm")
    draw.text((count_right, 88), "Cell pairs", fill=INK, font=regular, anchor="rm")

    placements = []
    for index, row in enumerate(scores):
        summary = index == len(scores) - 1
        font = bold if summary else regular
        y = rows_top + index * row_height + row_height // 2
        x = score_x(row["agreement"])
        radius = 22 if summary else 19
        name = "Overall" if summary else row["donor"]
        count = f'{row["cell_pairs"]:,}'
        percentage = f'{row["agreement"]:.2f}%' if summary else f'{row["agreement"]:.1f}%'
        draw.text((table_left + 26, y), name, fill=INK, font=font, anchor="lm")
        draw.text((count_right, y), count, fill=INK, font=font, anchor="rm")
        if summary:
            draw.line((table_left, y - row_height // 2, table_right, y - row_height // 2),
                      fill=RULE, width=3)
            draw.polygon(((x, y - radius), (x + radius, y), (x, y + radius), (x - radius, y)), fill=TEAL)
        else:
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=TEAL)
        draw.text((x + radius + 23, y), percentage, fill=INK, font=font, anchor="lm")
        placements.append({
            **row, "displayed_donor": name, "displayed_cell_pairs": count,
            "displayed_reference_agreement": percentage, "marker_center_px": [x, y],
        })
    return figure, placements


def main(source, output, font_dir, receipt):
    figure, placements = render(read_scores(source), font_dir)
    figure.save(output, dpi=DPI_METADATA, optimize=True)
    with Image.open(output) as exported:
        dpi = exported.info["dpi"]
        assert exported.size == SIZE and all(abs(v - DPI) < 0.01 for v in dpi)
        assert all(exported.getpixel(tuple(row["marker_center_px"])) == (23, 105, 130) for row in placements)
    if receipt is not None:
        payload = {
            "figure": "S11",
            "output_file": output.name,
            "output_sha256": digest(output),
            "data_file": source.name,
            "data_sha256": digest(source),
            "dpi_metadata": dpi,
            "dimensions_px": SIZE,
            "placement_size_in": [SIZE[0] / DPI, SIZE[1] / DPI],
            "font": "Arial",
            "body_points_at_placement": BODY_POINTS,
            "agreement_ticks": [45, 50, 55, 60, 65, 70],
            "source_values_and_plot_markers": placements,
            "alt_text": ALT_TEXT,
        }
        receipt.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font-dir", type=Path, default=ARIAL_DIRECTORY)
    parser.add_argument("--receipt", type=Path)
    options = parser.parse_args()
    main(options.scores, options.output, options.font_dir, options.receipt)
