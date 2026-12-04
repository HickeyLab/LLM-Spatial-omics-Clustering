"""Render the current Figure 4 benchmark from its published aggregate scores."""

import argparse
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont

import figure_4_typography as typography


PACKAGE = Path(__file__).resolve().parent
BASELINE_REF = "d5f0ab33623fb79b9106555dc406117a17fe6e2e"
TYPOGRAPHY_SOURCE_REF = "1d79d5206b2886e266efc675176710122a3823de"
TYPOGRAPHY_SOURCE_A_B_SHA256 = "8d34173b5002e18323b1de09b6129e2dad655231e8e49b358358167f6806b642"
TYPOGRAPHY_SOURCE_C_SHA256 = "9ce743754cca5274fc26c5c53bba631fe6f9ddc9bc0bb7bd3806769aef321167"
FIGURE_4_SHA256 = "bee39278642ef48ab159acc6b0ab8f503349a9ae4d2ede3bb712930818c75574"
CONTINUATION_SHA256 = "c10a0f8cb28aac1310acca3afc30c66609f6a312c9a972c5ffa251753b14b683"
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
RAMP = ("#c86b70", "#fffdfa", "#60a487")
MISSING = "#eff1f1"
INK = "#172321"
SUBTLE_INK = "#4a5854"
DIVIDER = "#65746e"
ROLE_MARKER = "#9b501f"


def baseline_image(file, expected_sha256, ref=BASELINE_REF):
    relative_path = f"figures/current_manuscript/PNG/{file}"
    data = subprocess.check_output(
        ["git", "show", f"{ref}:{relative_path}"], cwd=PACKAGE
    )
    if sha256(data).hexdigest() != expected_sha256:
        raise ValueError(f"Unexpected baseline checksum for {file}.")
    with Image.open(BytesIO(data)) as image:
        return image.copy()


def score_rows(path):
    with path.open(newline="") as handle:
        rows = tuple(csv.DictReader(handle))
    if len(rows) != 31 or len({r["key"] for r in rows}) != 31:
        raise ValueError("Expected 31 unique benchmark rows.")
    hubmap, external = rows[:8], rows[8:]
    if tuple(r["key"] for r in hubmap) != DONORS or {r["block"] for r in hubmap} != {"HuBMAP"}:
        raise ValueError("Unexpected HuBMAP donor order or block.")
    if sum(int(r["eligible_cells"]) for r in hubmap) != 2_046_305:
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


def block(draw, top, title, rows, font, title_font):
    draw.rectangle((265, top, GRID_RIGHT, top + 58), fill="#e9efeb")
    draw.text((291, top + 29), title, font=title_font, fill=INK, anchor="lm")
    top += 61
    bottom = top + ROW_HEIGHT * len(rows)
    for index, row in enumerate(rows):
        row_top = top + index * ROW_HEIGHT
        row_middle = row_top + ROW_HEIGHT // 2
        label = row["name"]
        if draw.textlength(label, font=font) > GRID_LEFT - 230:
            raise ValueError(f"Benchmark row label is too wide: {label}.")
        draw.text((GRID_LEFT - 32, row_middle), label, font=font, fill=INK, anchor="rm")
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
        x = 283 if index == 0 else 930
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
        draw.line(((x, ramp_top + 22), (x, ramp_top + 32)), fill=INK, width=2)
        draw.text((x, ramp_top + 57), str(value), font=font, fill=INK, anchor="mm")


def paint_heatmap(workflow, hubmap, external, font_dir):
    canvas = Image.new("RGB", (WIDTH, HEIGHT), "white")
    top_band = workflow.crop((0, 0, WIDTH, WORKFLOW_BOTTOM))
    canvas.paste(top_band, (0, 0))
    draw = ImageDraw.Draw(canvas)
    regular_path, bold_path = font_dir / "Arial.ttf", font_dir / "Arial Bold.ttf"
    font = ImageFont.truetype(regular_path, 46)
    title_font = ImageFont.truetype(bold_path, 67)
    flag = ImageFont.truetype(bold_path, 67)
    legend_font = ImageFont.truetype(regular_path, 46)
    draw.text((285, 733), "B", font=flag, fill="black", anchor="lm")
    for index, (_, lines) in enumerate(METHODS):
        for line_index, line in enumerate(lines):
            if draw.textlength(line, font=font) > (GRID_RIGHT - GRID_LEFT) / len(METHODS) - 6:
                raise ValueError(f"Benchmark column label is too wide: {line}.")
            y = 724 + (2 * line_index + 1 - len(lines)) * 25
            draw.text((column_center(index), y), line, font=font, fill=INK, anchor="mm")
    bottom = block(draw, 780, "HuBMAP donors", hubmap, font, title_font)
    bottom = block(draw, bottom + 29, "External cohorts", external, font, title_font)
    show_missing = any(not row[key] for row in hubmap for key, _ in METHODS)
    legend(draw, bottom + 21, legend_font, show_missing)
    if canvas.crop((0, 0, WIDTH, WORKFLOW_BOTTOM)).tobytes() != top_band.tobytes():
        raise ValueError("The heatmap changed the workflow artwork.")
    return canvas


def relabel_map(baseline, font_dir):
    old_letter = (280, 31, 322, 70)
    old_heading = (2000, 116, 2559, 167)
    scale_suffix = (593, 1688, 810, 1730)
    result = baseline.copy()
    draw = ImageDraw.Draw(result)
    draw.rectangle(old_letter, fill="white")
    draw.rectangle(old_heading, fill="white")
    draw.rectangle(scale_suffix, fill="white")
    font = ImageFont.truetype(font_dir / "Arial Bold.ttf", 43)
    draw.text((284, 35), "C", font=font, fill="black", anchor="lt")
    heading_font = ImageFont.truetype(font_dir / "Arial.ttf", 42)
    draw.text((2280, 141), "Leiden–Astra", font=heading_font, fill="black", anchor="mm")
    difference = ImageChops.difference(baseline.convert("RGB"), result.convert("RGB"))
    for box in (old_letter, old_heading, scale_suffix):
        if not difference.crop(box).getbbox():
            raise ValueError("A requested map label change is missing.")
        ImageDraw.Draw(difference).rectangle(box, fill="black")
    if difference.getbbox() or baseline.getchannel("A").tobytes() != result.getchannel("A").tobytes():
        raise ValueError("The map relabeling changed pixels outside its text labels.")
    return result


def supplementary_bars(baseline):
    crop_top = 684
    bars = baseline.crop((0, crop_top, WIDTH, 1570))
    draw = ImageDraw.Draw(bars)
    draw.rectangle((280, 713 - crop_top, 322, 754 - crop_top), fill="white")
    return bars


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=PACKAGE / "Figure_4_benchmark_scores.csv")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--font-dir", type=Path, default=Path("/System/Library/Fonts/Supplemental"))
    args = parser.parse_args()
    hubmap, external = score_rows(args.scores)
    original = baseline_image("Figure_4.png", FIGURE_4_SHA256)
    workflow_image = baseline_image("Figure_4.png", TYPOGRAPHY_SOURCE_A_B_SHA256, TYPOGRAPHY_SOURCE_REF)
    map_image = baseline_image("Figure_4_Continuation.png", TYPOGRAPHY_SOURCE_C_SHA256, TYPOGRAPHY_SOURCE_REF)
    if original.size != (WIDTH, HEIGHT) or map_image.size != (WIDTH, MAP_HEIGHT):
        raise ValueError("Unexpected dimensions for existing Figure 4 artwork.")

    typography.FONT_DIR = args.font_dir
    workflow, _ = typography.transform(workflow_image.crop((0, 0, WIDTH, WORKFLOW_BOTTOM)), typography.workflow_labels(), 457.84052)
    figure = paint_heatmap(workflow, hubmap, external, args.font_dir)
    continuation, _ = typography.transform(map_image, typography.map_labels(), 457.56427)
    combined = Image.new("RGBA", (WIDTH, HEIGHT + ASSEMBLY_GAP + MAP_HEIGHT), "white")
    combined.paste(figure.convert("RGBA"), (0, 0))
    combined.paste(continuation, (0, HEIGHT + ASSEMBLY_GAP))

    args.output.mkdir(parents=True, exist_ok=True)
    outputs = {
        "Figure_4.png": figure,
        "Figure_4_Continuation.png": continuation,
        "Figure_4_Complete.png": combined,
        "Figure_4B.png": figure.crop((0, WORKFLOW_BOTTOM, WIDTH, HEIGHT)),
        "Figure_S16.png": supplementary_bars(original),
    }
    for filename, image in outputs.items():
        image.save(args.output / filename, dpi=DPI, optimize=True)


if __name__ == "__main__":
    main()
