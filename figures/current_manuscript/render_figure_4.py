"""Render the current Figure 4 benchmark from its published aggregate scores."""

import argparse
import csv
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont


PACKAGE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 3810, 3472
DPI = 599.9988, 599.9988
MAP_HEIGHT, ASSEMBLY_GAP = 1794, 28
WORKFLOW_BOTTOM = 660
GRID_LEFT, GRID_RIGHT = 1084, 3716
ROW_HEIGHT = 75
METHODS = (
    ("astra", ("Leiden–Astra",)),
    ("ceiling", ("Cluster-majority", "upper bound")),
    ("stellar", ("STELLAR",)),
    ("xgboost", ("XGBoost",)),
    ("linear_svm", ("Linear SVM",)),
    ("random_forest", ("Random forest",)),
    ("adaboost", ("AdaBoost",)),
    ("seurat", ("Seurat",)),
)
DONORS = ("B004", "B005", "B006", "B008", "B009", "B010", "B011", "B012")
B004_RECIPROCAL_SPLIT = "Frozen B005 labeled training fields to development donor"
STELLAR_TEST = {"stellar_paper_barrett", "schurch_crc_native", "zhang_merfish_cortex"}
STELLAR_TRAIN = "stellar_paper_tonsil"
RAMP = ("#d86b71", "#f8f9f7", "#6db19b")
MISSING = "#eff1f1"
INK = "#000000"
SUBTLE_INK = "#4a5854"
DIVIDER = "#65746e"
ROLE_MARKER = "#9b501f"


def score_rows(path):
    with path.open(newline="") as handle:
        rows = tuple(csv.DictReader(handle))
    if len(rows) != 31 or len({r["key"] for r in rows}) != 31:
        raise ValueError("Expected 31 unique benchmark rows.")
    hubmap, external = rows[:8], rows[8:]
    if tuple(r["key"] for r in hubmap) != DONORS or {r["block"] for r in hubmap} != {"HuBMAP"}:
        raise ValueError("Unexpected HuBMAP donor order or block.")
    if sum(int(r["eligible_cells"]) for r in hubmap) != 2_103_663:
        raise ValueError("Unexpected HuBMAP denominator.")
    if {r["block"] for r in external} != {"External"}:
        raise ValueError("Unexpected external cohort block.")
    if sum(int(r["eligible_cells"]) for r in external) != 961_353:
        raise ValueError("Unexpected external cohort denominator.")

    for row in rows:
        values = [float(row[key]) for key, _ in METHODS if row[key]]
        if len(values) < 2 or any(not 0 <= value <= 100 for value in values):
            raise ValueError(f"Invalid score for {row['key']}.")
        if not row["astra"] or not row["ceiling"] or float(row["astra"]) > float(row["ceiling"]):
            raise ValueError(f"Missing or invalid partition comparison for {row['key']}.")
        if row["block"] == "External" and len(values) != len(METHODS):
            raise ValueError(f"Missing external comparator score for {row['key']}.")
        if row["key"] == "B004":
            expected = len(METHODS) if row["supervised_split"] == B004_RECIPROCAL_SPLIT else 2
            if len(values) != expected:
                raise ValueError("The B004 scores do not match their recorded training split.")
    return hubmap, external


def color_at(value):
    stops = tuple(ImageColor.getrgb(color) for color in RAMP)
    index = 0 if value <= 50 else 1
    fraction = (value - index * 50) / 50
    return tuple(round(start + fraction * (end - start)) for start, end in zip(stops[index], stops[index + 1]))


def marker(draw, kind, x, y):
    if kind == "test":
        draw.line(((x - 12, y), (x + 12, y)), fill=ROLE_MARKER, width=7)
        draw.line(((x, y - 12), (x, y + 12)), fill=ROLE_MARKER, width=7)
    else:
        draw.polygon(((x - 13, y + 9), (x, y - 13), (x + 13, y + 9)), outline=ROLE_MARKER, width=4)


def column_center(index):
    return GRID_LEFT + (index + 0.5) * (GRID_RIGHT - GRID_LEFT) / len(METHODS)


def block(draw, top, title, rows, font):
    draw.rectangle((265, top, GRID_RIGHT, top + 58), fill="#e9efeb")
    draw.text((291, top + 29), title, font=font, fill=INK, anchor="lm")
    top += 61
    bottom = top + ROW_HEIGHT * len(rows)
    for index, row in enumerate(rows):
        row_top = top + index * ROW_HEIGHT
        row_middle = row_top + ROW_HEIGHT // 2
        label = row["name"]
        if draw.textlength(label, font=font) > GRID_LEFT - 230:
            raise ValueError(f"Benchmark row label is too wide: {label}.")
        draw.text((GRID_LEFT - 22, row_middle), label, font=font, fill=INK, anchor="rm")
        if row["key"] in STELLAR_TEST or row["key"] == STELLAR_TRAIN:
            marker(draw, "test" if row["key"] in STELLAR_TEST else "reference", 278, row_middle)
        for column, (key, _) in enumerate(METHODS):
            value = row[key]
            left = round(column_center(column) - (GRID_RIGHT - GRID_LEFT) / (2 * len(METHODS)))
            right = round(column_center(column) + (GRID_RIGHT - GRID_LEFT) / (2 * len(METHODS)))
            color, text = (color_at(float(value)), f"{float(value):.2f}") if value else (MISSING, "–")
            draw.rectangle((left + 2, row_top + 2, right - 2, row_top + ROW_HEIGHT - 2), fill=color)
            draw.text((column_center(column), row_middle), text, font=font,
                      fill=INK if value else SUBTLE_INK, anchor="mm")
    separator = GRID_LEFT + 2 * (GRID_RIGHT - GRID_LEFT) // len(METHODS)
    draw.line(((separator, top), (separator, bottom)), fill=DIVIDER, width=4)
    return bottom


def legend(draw, top, font, show_missing):
    for index, (role, text) in enumerate((
        ("test", "STELLAR paper test cohort"),
        ("reference", "STELLAR paper training reference"),
    )):
        x = 283 if index == 0 else 1020
        marker(draw, role, x, top + 29)
        draw.text((x + 25, top + 29), text, font=font, fill=INK, anchor="lm")
    if show_missing:
        draw.text((283, top + 91), "–  No matched supervised score", font=font,
                  fill=SUBTLE_INK, anchor="lm")

    left, right, ramp_top = 2876, GRID_RIGHT, top + 53
    draw.text(((left + right) // 2, top + 16), "Reference agreement (%)", font=font, fill=INK, anchor="mm")
    for x in range(left, right + 1):
        draw.line(((x, ramp_top), (x, ramp_top + 21)), fill=color_at(100 * (x - left) / (right - left)))
    for value in range(0, 101, 25):
        x = left + round((right - left) * value / 100)
        draw.line(((x, ramp_top + 22), (x, ramp_top + 32)), fill="#172321", width=2)
        draw.text((x, ramp_top + 57), str(value), font=font, fill=INK, anchor="mm")


def paint_heatmap(workflow, hubmap, external, font_dir, artwork):
    canvas = Image.new("RGB", (WIDTH, HEIGHT), "white")
    top_band = workflow.crop((0, 0, WIDTH, WORKFLOW_BOTTOM))
    canvas.paste(top_band, (0, 0))
    draw = ImageDraw.Draw(canvas)
    regular_path, bold_path = font_dir / "Arial.ttf", font_dir / "Arial Bold.ttf"
    font = ImageFont.truetype(regular_path, 5 * WIDTH / artwork.width)
    flag = ImageFont.truetype(bold_path, 8 * WIDTH / artwork.width)
    legend_font = font

    def place(xy, text, font, fill, anchor):
        artwork.text(xy[0] / artwork.scale, xy[1] / artwork.scale, text,
                     {"lm": "l", "rm": "r", "mm": "c"}[anchor],
                     bold=font is flag, color=fill)
    draw.text = place
    draw.text((285, 733), "B", font=flag, fill="black", anchor="lm")
    for index, (_, lines) in enumerate(METHODS):
        for line_index, line in enumerate(lines):
            if draw.textlength(line, font=font) > (GRID_RIGHT - GRID_LEFT) / len(METHODS) - 6:
                raise ValueError(f"Benchmark column label is too wide: {line}.")
            y = 724 + (2 * line_index + 1 - len(lines)) * 25
            draw.text((column_center(index), y), line, font=font, fill=INK, anchor="mm")
    bottom = block(draw, 780, "HuBMAP donors", hubmap, font)
    bottom = block(draw, bottom + 29, "External cohorts", external, font)
    show_missing = any(not row[key] for row in hubmap for key, _ in METHODS)
    legend(draw, bottom + 21, legend_font, show_missing)
    if canvas.crop((0, 0, WIDTH, WORKFLOW_BOTTOM)).tobytes() != top_band.tobytes():
        raise ValueError("The heatmap changed the workflow artwork.")
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=PACKAGE / "Figure_4_benchmark_scores.csv")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--font-dir", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    args = parser.parse_args()
    import render_print_figures
    render_print_figures.FONT_DIR = args.font_dir
    render_print_figures.render_four(args.output, args.scores)


if __name__ == "__main__":
    main()
