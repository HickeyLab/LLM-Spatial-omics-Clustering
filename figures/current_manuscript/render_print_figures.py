"""Typeset the manuscript figures at their final widths, measured in PDF points.

Coordinates on existing raster panels use an 800-unit-wide grid. The legends
in 1B, S2 and S5A use the existing margins outside the plotting area.
Use the figure map for sources, dependencies and reproduction instructions.
"""

import argparse
import csv
import io
import json
import subprocess
import sys
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "194d0fb4b4a3fc1897bf65a504a65ea7382bc701"
WIDTHS = {
    "1": 460.74,
    "2": 429.14,
    "3": 441.92,
    "4": 457.84,
    "4_Continuation": 457.56,
    "S1": 410.24,
    "S2": 409.86,
    "S3": 411.76,
    "S4": 468,
    "S5_part_A": 405,
    "S5_part_B": 405,
    "S5_part_C": 405,
    "S6": 414.02,
    "S7": 426.76,
    "S8": 453.04,
    "S9": 468,
    "S10": 468,
    "S11": 420.86,
    "S12": 468.54,
}
FONT_DIR = Path(os.environ.get("FIGURE_FONT_DIR", "/System/Library/Fonts/Supplemental"))
METHODS = ["Leiden", "PIXIE", "SpatialSort", "FlowSOM"]
MASKS = ["CellSAM", "Mesmer", "InstanSeg", "CellposeCyto3", "CellposeSAM", "MicroSAM"]
MODELS = ["Argon", "Opus", "Astra", "DeepSeek"]
DONORS = "B004 B005 B006 B008 B009 B010 B011 B012".split()
CELLS = "Enterocyte|Stroma|Smooth muscle|Plasma|M2 Macrophage|CD8+ T|Nerve|CD66+ Enterocyte|TA|CD4+ T cell|Endothelial|Goblet|MUC1+ Enterocyte|DC|B|Cycling TA|M1 Macrophage|Paneth|Neuroendocrine|Neutrophil|ICC|CD57+ Enterocyte|NK|ITLN+ Epithelial|PDPN+ Stromal".split(
    "|"
)


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def original(n):
    if n == "4_Continuation":
        # The historical base predates the median-region map. Rebuild its
        # scientific layers separately with render_median_region.py.
        return Image.open(HERE / "PNG/Figure_4_Continuation.png")
    path = f"figures/current_manuscript/PNG/Figure_{n}.png"
    data = subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)
    return Image.open(io.BytesIO(data))


@lru_cache(maxsize=None)
def font(bold, px):
    return ImageFont.truetype(
        str(FONT_DIR / ("Arial Bold.ttf" if bold else "Arial.ttf")), px
    )


class Artwork:
    def __init__(self, n):
        self.n = n
        im = original(n)
        self.dpi = im.info["dpi"]
        self.image = im.convert("RGB")
        self.scale = im.width / 800
        self.width = WIDTHS[n]
        self.labels = []
        self.issues = []
        self.used = Image.new("L", im.size)
        self.pending = []

    def xy(self, *coords):
        return tuple(round(x * self.scale) for x in coords)

    def clear(self, x0, y0, x1, y1, fill="white", check=True):
        box = self.xy(x0, y0, x1, y1)
        if check:
            frag = np.array(self.image.crop(box).convert("L"))
            edge = min(
                frag[0].min(), frag[-1].min(), frag[:, 0].min(), frag[:, -1].min()
            )
            if edge < 200:
                self.issues.append(
                    (
                        "field edge",
                        x0,
                        y0,
                        x1,
                        y1,
                        [
                            int(a.min())
                            for a in (frag[0], frag[-1], frag[:, 0], frag[:, -1])
                        ],
                    )
                )
        self.image.paste(fill, box)

    def text(self, x, y, s, align="c", angle=0, bold=False, color="black"):
        # Fourfold supersampling keeps subpixel sizes at the requested physical scale.
        s = str(s)
        pt = 8 if bold else 5
        if bold and (len(s) != 1 or s not in "ABCDEFGH"):
            raise ValueError(s)
        size = pt * self.image.width / self.width
        f = font(bold, 4 * size)
        box = f.getbbox(s)
        mask = Image.new("L", (box[2] - box[0] + 10, box[3] - box[1] + 10))
        ImageDraw.Draw(mask).text((5 - box[0], 5 - box[1]), s, font=f, fill=255)
        mask = mask.crop(mask.getbbox())
        if angle:
            mask = mask.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        mask = mask.resize(
            tuple(max(1, round(k / 4)) for k in mask.size), Image.Resampling.LANCZOS
        )
        i, j = self.xy(x, y)
        i -= round(mask.width * {"l": 0, "c": 0.5, "r": 1}[align])
        if angle == 90 and align != "c":
            i = round(x * self.scale - mask.width / 2)
            j -= mask.height if align == "r" else 0
        else:
            j -= round(mask.height / 2)
        self.pending.append((s, pt, i, j, mask, color))

    def panel(self, x, y, s):
        self.text(x, y, s, bold=True)

    def across(self, xs, y, strings, **kw):
        for x, s in zip(xs, strings, strict=True):
            self.text(x, y, s, **kw)

    def down(self, x, ys, strings, align="r", **kw):
        for y, s in zip(ys, strings, strict=True):
            self.text(x, y, s, align, **kw)

    def legend_entry(self, symbol_box, label_end, x, y, label):
        """Move the original symbol to (x, y) and typeset its label alongside."""
        left, top, right, bottom = symbol_box
        symbol = self.image.crop(self.xy(*symbol_box))
        symbol = symbol.crop(ImageOps.invert(symbol).getbbox())
        self.clear(left, top, label_end, bottom)
        cx, cy = self.xy(x, y)
        self.image.paste(symbol, (cx - symbol.width // 2, cy - symbol.height // 2))
        self.text(x + (right - left) / 2 + 2, y, label, "l")

    def key(self, xs, y, dy, count):
        for k, x in enumerate(xs):
            labels = CELLS[k * count : (k + 1) * count]
            self.clear(
                x - 2, y - 5.5, min(800, x + 111), y + dy * (len(labels) - 1) + 5.5
            )
            self.down(x, [y + dy * j for j in range(len(labels))], labels, "l")

    def finish(self, output):
        for s, pt, x, y, mask, color in self.pending:
            box = x, y, x + mask.width, y + mask.height
            if (
                x < 0
                or y < 0
                or box[2] > self.image.width
                or box[3] > self.image.height
            ):
                self.issues.append(("clipping", s, box))
            pad = x - 2, y - 2, box[2] + 2, box[3] + 2
            near = (
                np.asarray(ImageOps.expand(mask, 2).filter(ImageFilter.MaxFilter(5)))
                > 10
            )
            if np.any((np.asarray(self.used.crop(pad)) > 0) & near):
                self.issues.append(("label collision", s, box))
            if np.any((np.asarray(self.image.crop(pad).convert("L")) < 130) & near):
                self.issues.append(("plot collision", s, box))
            self.used.paste(255, box, mask.point(lambda v: 255 if v > 10 else 0))
            self.image.paste(color, box, mask)
            self.labels.append(dict(text=s, pt=pt, box=box))
        self.image.save(output / f"Figure_{self.n}.png", dpi=self.dpi)
        return self.labels, self.issues


def fig1(p):
    t, c = p.text, p.clear
    c(0, 0, 101, 105)
    p.panel(13, 10, "A")
    p.down(
        94,
        [20, 32, 45, 58, 70],
        ["Multiplexed", "fluorescence", "tissue", "TIF Mask", "Files"],
    )
    p.down(97, [90, 101], ["Marker", "Channel List"])
    # Text inside the file icons.
    c(107, 54, 123, 65, "#e4eafa", False)
    t(116, 59, "TIF")
    c(710, 41, 746, 65, "#f3dffa", False)
    t(728, 53, "H5AD")
    for x, lines, start in [
        (222, ["REDSEA", "Compensation"], 91),
        (349, ["Merge Regions for", "Before and After", "REDSEA"], 90),
        (476, ["Data", "Preprocessing"], 91),
        (603, ["Cell Clustering", "Leiden 1.5"], 90),
        (717, ["Two Clustered", "H5AD Files", "Before + After REDSEA"], 91),
    ]:
        c(x - 58, 82, x + 58, 120)
        p.down(x, [start + 11 * i for i in range(len(lines))], lines, "c")
    for x, y, s in [
        (13, 131, "B"),
        (420, 128, "C"),
        (15, 384, "D"),
        (349, 384, "E"),
        (556, 384, "F"),
    ]:
        c(x - 11, y - 10, x + 11, y + 10)
        p.panel(x, y, s)
    c(20, 137, 69, 269, check=False)
    t(33, 203, "Δ Silhouette score", angle=90)
    p.down(
        65, [145.6, 174, 202.6, 231, 259.5], ["0.06", "0.03", "0.00", "−0.03", "−0.06"]
    )
    # Place both symbols above the boxplots in panel B.
    p.legend_entry((77, 141, 85.6, 153), 156, 154, 126, "Tissue region")
    p.legend_entry((77, 153, 85.6, 165), 156, 235, 126, "Regional mean")
    c(423, 142, 468, 256)
    t(437, 198, "Δ F1", angle=90)
    p.down(464, [154.5, 175, 195.4, 216, 236.7], ["0.4", "0.2", "0.0", "−0.2", "−0.4"])
    c(18, 273.6, 406, 308, check=False)
    c(297, 271.5, 308, 275, check=False)
    c(422, 261, 799, 307)
    for xs, y in [(np.linspace(97.6, 355.5, 6), 289), (np.linspace(497, 763, 6), 277)]:
        for x, s in zip(xs, MASKS):
            t(x + 2, y, s, "r", 25)
    p.key([75.5, 218.5, 361.5, 504.5, 647], 318.3, 11.23, 5)
    c(15, 407, 186.5, 781.5)
    p.down(
        184,
        np.linspace(414.5, 774.2, 25),
        [
            CELLS[i]
            for i in [
                13,
                17,
                1,
                6,
                8,
                10,
                18,
                19,
                12,
                22,
                16,
                20,
                15,
                21,
                11,
                14,
                2,
                0,
                3,
                24,
                9,
                4,
                7,
                5,
                23,
            ]
        ],
    )
    for j, (x, heading) in enumerate(
        zip([275.6, 482.8, 690], ["Mesmer", "CellposeSAM", "CellposeCyto3"])
    ):
        c(x - 69, 390, x + 69, 405)
        t(x, 398, heading)
        c(x + 93, 391, x + 109, 780)
        t(x + 102, 399, "n")
        counts = [8] * 25
        counts[13] = [6, 5, 5][j]
        p.down(x + 102, np.linspace(414.5, 774.2, 25), counts, "c")
        c(x - 102, 784, x + 101, 800)
        p.across(
            np.linspace(x - 87.5, x + 87.5, 5),
            790,
            ["−1.0", "−0.5", "0.0", "0.5", "1.0"],
        )
    c(390, 805, 565, 829)
    t(472, 816, "F1 change after compensation")


def workflow_table(p, xs, ys):
    # Grid boundaries in source pixels. Redraw each label inside its cell.
    for col, row, s in [
        (i + 1, 0, s) for i, s in enumerate(["x", "y", "Marker 1", "Marker 2", "…"])
    ] + [(0, i + 1, s) for i, s in enumerate(["Cell 1", "Cell 2", "Cell 3", "…"])]:
        x0, x1 = xs[col : col + 2]
        y0, y1 = ys[row : row + 2]
        fill = p.image.getpixel((x0 + 8, y0 + 8))
        p.image.paste(fill, (x0 + 4, y0 + 4, x1 - 4, y1 - 4))
        p.text((x0 + x1) / (2 * p.scale), (y0 + y1) / (2 * p.scale), s)


def fig2(p):
    t, c = p.text, p.clear
    c(0, 0, 800, 44)
    p.panel(15, 9, "A")
    p.across(
        [54, 203, 347, 457, 600, 743],
        24,
        [
            "CODEX images",
            "Cell-level features",
            "Clustering",
            "UMAP",
            "Reference-majority",
            "Evaluation",
        ],
    )
    t(600, 36, "cluster labels")
    workflow_table(
        p, [526, 698, 760, 820, 1073, 1324, 1474], [353, 427, 500, 574, 647, 720]
    )
    c(690, 164, 790, 182)
    p.across([714, 742, 769], 173, "ABC")
    for x, y, s in [
        (15, 186, "B"),
        (577, 186, "C"),
        (15, 390, "D"),
        (15, 572, "E"),
        (15, 692, "F"),
        (411, 572, "G"),
        (411, 692, "H"),
    ]:
        c(x - 10, y - 9, x + 10, y + 9)
        p.panel(x, y, s)
    for k, (x, ids, nums) in enumerate(
        [
            (
                132,
                [0, 2, 1, 3, 4, 5, 10, 6, 7, 8, 9, 11, 12],
                "30,833 29,111 21,084 19,301 14,803 14,048 13,133 10,715 9,468 8,170 8,140 7,068 3,746",
            ),
            (
                402,
                [23, 13, 24, 14, 15, 16, 17, 18, 19, 20, 21, 22],
                "3,664 3,102 2,703 2,587 2,524 1,266 1,070 1,020 903 769 185 174",
            ),
        ]
    ):
        c(x - 110, 193, x - 1, 359)
        c(x + 100, 193, x + 144, 359)
        ys = [199.2 + i * 12.86 for i in range(len(ids))]
        p.down(x - 3, ys, [CELLS[i] for i in ids])
        p.down(x + 107, ys, nums.split(), "l")
        c(x - 14, 363, x + 109, 377)
        p.across([x, x + 45.7, x + 91.4], 369, ["0", "15k", "30k"])
    c(649, 361, 700, 377)
    t(652, 367, "1 mm", "l")
    c(45, 391, 790, 403.25)
    c(28, 477, 47, 539)
    t(39, 508, "UMAP 2", angle=90)
    c(51, 548, 798, 562)
    for y, labels in [(397, ["Reference", *METHODS]), (554, ["UMAP 1"] * 5)]:
        p.across(np.linspace(101, 708, 5), y, labels)
    for j, order in enumerate(
        [
            [
                2,
                10,
                3,
                17,
                0,
                5,
                6,
                4,
                9,
                11,
                1,
                7,
                19,
                14,
                18,
                24,
                15,
                20,
                8,
                13,
                21,
                12,
                16,
                23,
                22,
            ],
            [
                10,
                3,
                2,
                0,
                17,
                11,
                19,
                5,
                9,
                4,
                6,
                1,
                14,
                18,
                7,
                24,
                15,
                20,
                8,
                13,
                21,
                12,
                16,
                23,
                22,
            ],
        ]
    ):
        dx = j * 396
        c(dx + 40, 575, dx + 86, 657)
        t(dx + 59, 618, ["Weighted F1", "Cluster purity (%)"][j], angle=90)
        p.down(
            dx + 83,
            [598.5, 619, 639.5] if j == 0 else [602, 626, 649.8],
            ["0.7", "0.6", "0.5"] if j == 0 else ["70", "60", "50"],
        )
        c(dx + 88, 660.2, dx + 383, 678)
        p.across(np.linspace(dx + 125, dx + 338, 4), 666, METHODS)
        c(dx + 25, 714, dx + 123, 931)
        centers = np.linspace(719.6, 926.8, 25)
        # Leave room for the descender in Macrophage immediately above ITLN+.
        centers[23] += 0.55
        p.down(dx + 121, centers, [CELLS[i] for i in order])
        c(dx + 116, 700, dx + 316, 714)
        p.across(np.linspace(dx + 148, dx + 289.5, 4), 706, METHODS)
        c(dx + 313.7, 934, dx + 387, 957)
        p.across([dx + 319, dx + 365.6], 940, ["0", "25k"])
        t(dx + 345, 951, "Cells")
        c(dx + 103, 957, dx + 329, 986)
        p.across(
            np.linspace(dx + 124.6, dx + 312.5, 6),
            962,
            [f"{v/5:.1f}" if j == 0 else str(v * 20) for v in range(6)],
        )
        t(dx + 219, 975, ["F1", "Recall (%)"][j])


def fig3(p):
    from b004_maps import maps

    maps(p, CELLS, rows(HERE / "figure_3_retained_scores_by_region.csv"))
    t, c = p.text, p.clear
    c(0, 0, 800, 21)
    p.panel(14, 12, "A")
    p.across(
        [106, 242, 362, 515, 628, 721],
        13,
        [
            "CODEX features",
            "Clustering",
            "47 markers per cluster",
            "Marker representations",
            "Annotation",
            "Evaluation",
        ],
    )
    workflow_table(
        p, [92, 249, 306, 363, 596, 829, 967], [231, 295, 357, 421, 484, 548]
    )
    c(306, 51, 410, 87)
    c(467, 51, 557, 87)
    p.down(362, [64, 77], ["Marker means", "Positive fractions"], "c")
    p.down(516, [64, 77], ["Cluster 1", "Cluster 2, …"], "c")
    for x, y, s in [(14, 149, "B"), (409, 149, "C"), (14, 354, "D"), (381, 354, "E")]:
        c(x - 10, y - 10, x + 10, y + 10)
        p.panel(x, y, s)
    scores = {
        (r["model"], r["clustering_method"]): r
        for r in rows(HERE / "figure_3_retained_scores.csv")
    }
    for j, x in enumerate([97.5, 493.5]):
        c(x - 88, 177, x - 2, 287)
        c(x, 158, x + 276, 176)
        centers = np.linspace(x + 34.5, x + 241.5, 4)
        # Repaint the full heatmap from the current scores using its printed key.
        c(x, 177.5, x + 276, 287, check=False)
        p.across(centers, 168, METHODS)
        for i, model in enumerate(MODELS):
            y = 191 + i * 27.3
            t(x - 4, y, model, "r")
            for u, method in zip(centers, METHODS):
                r = scores[model, method]
                label = (
                    f"{float(r['retained_macro_f1']):.3f}"
                    if j
                    else f"{float(r['retained']):.1f}"
                )
                frac = float(r["retained_macro_f1"]) / 0.8 if j else float(r["retained"]) / 80
                assert 0 <= frac <= 1
                fill = p.image.getpixel(p.xy(x + 0.5 + 274.5 * frac, 302))
                c(u - 33.95, y - 13.1, u + 33.95, y + 13.1, fill, False)
                t(u, y, label)
        c(x - 12, 311, x + 293, 340)
        p.across(
            np.linspace(x, x + 275.5, 9),
            317,
            [f"{v/10:.1f}" if j else str(v * 10) for v in range(9)],
        )
        t(x + 138, 330, ["Reference agreement (%)", "Macro-F1"][j])
    c(25, 376, 121, 694)
    c(122, 360, 348, 379)
    recalled = rows(HERE / "figure_3d_leiden_recall.csv")
    assert len(recalled) == 25 and set(CELLS) == {r["label"] for r in recalled}
    c(122, 380, 340, 690, check=False)
    for y, row in zip(np.linspace(386.3, 683.3, 25), recalled, strict=True):
        t(119, y, row["label"], "r")
        for x, model in zip(np.linspace(149.5, 312.5, 4), MODELS, strict=True):
            value = float(row[model])
            assert 0 <= value <= 100
            fill = p.image.getpixel(p.xy(123 + 2.155 * value, 705))
            c(x-26.65, y-5.62, x+26.65, y+5.62, fill, False)
    p.across(np.linspace(149.5, 312.5, 4), 371, MODELS)
    c(103, 713, 355, 743)
    p.across(np.linspace(123, 339, 6), 719, range(0, 101, 20))
    t(231, 732, "Recall (%)")
    c(392, 370, 797, 388)
    c(391, 510, 671, 527)
    c(417, 493, 469, 506)
    p.across([447, 585, 722], 379, ["Reference", "Argon", "Opus"])
    p.across([447, 585], 519, ["Astra", "DeepSeek"])
    t(420, 498, "1 mm", "l")
    p.key([398, 535, 672], 650.6, 10.2, 9)


def fig4(p, scores=HERE / "Figure_4_benchmark_scores.csv"):
    import render_figure_4 as benchmark

    p.clear(0, 0, 800, 37)
    p.panel(65, 21, "A")
    p.across(
        [136, 295, 485, 590, 707],
        21,
        [
            "CODEX images",
            "Cell-level features",
            "Leiden clustering",
            "Astra Annotation",
            "Cell-type maps",
        ],
    )
    workflow_table(
        p, [965, 1124, 1181, 1238, 1472, 1706, 1846], [240, 300, 362, 423, 485, 545]
    )
    donors, external = benchmark.score_rows(scores)
    p.image = benchmark.paint_heatmap(p.image, donors, external, FONT_DIR, artwork=p)


def fig4_Continuation(p):
    p.clear(0, 0, 633, 36)
    p.panel(13, 11, "C")
    p.across([167, 471], 21, ["Reference", "Leiden–Astra"])
    p.clear(83, 342, 169, 362)
    p.text(87, 351, "2,000 px", "l")
    p.key([666], 37, 12.82, 25)


def figS2(p):
    t, c = p.text, p.clear
    c(18, 16, 76.4, 402)
    c(65, 379.6, 780, 430)
    t(46, 217, "Reference agreement (%)", angle=90)
    p.down(74, np.linspace(36.3, 375.8, 9), [f"{80-2.5*i:.1f}" for i in range(9)])
    p.across(np.linspace(80, 712.4, 6), 386, range(0, 51, 10))
    t(434, 400, "Evaluated cells excluded (%)")
    # Keep the 80% gridline intact between the two original keys.
    p.legend_entry((85, 24, 108, 35), 201, 345, 421, "Transverse colon")
    p.legend_entry((85, 38, 108, 50.5), 187, 463, 421, "Mid-jejunum")
    for row in rows(HERE / "figure_s2_coverage.csv"):
        x = 80 + 12.646 * float(row["excluded_pct"])
        y = 375.8 - 16.97 * (float(row["agreement"]) - 60)
        c(x - 5, y - 17, x + 5, y - 4.5, check=False)
        blue = row["region"] == "Transverse colon"
        t(x, y - 11, row["votes"], color="#165bbb" if blue else "#d7450c")


def figS3(p):
    t, c = p.text, p.clear
    for x, x1, s in [
        (240, 334, "Before REDSEA"),
        (351, 428, "After REDSEA"),
        (456, 560, "Paired tissue region"),
        (583, 686, "Regional mean"),
    ]:
        c(x, 10, x1, 35)
        t(x + 2, 22, s, "l")
    for letter, y, title, ys, labels in [
        (
            "A",
            47,
            "Silhouette score",
            np.linspace(65, 153.5, 4),
            ["0.05", "0.00", "−0.05", "−0.10"],
        ),
        (
            "B",
            200,
            "Davies–Bouldin index",
            np.linspace(226, 333, 5),
            ["2.5", "2.3", "2.1", "1.9", "1.7"],
        ),
        (
            "C",
            354,
            "Calinski–Harabasz index",
            np.linspace(366, 486.5, 6),
            range(1250, -1, -250),
        ),
    ]:
        c(0, y - 9, 91, y + 137)
        p.panel(15, y, letter)
        t(47, y + 72, title, angle=90)
        p.down(87.5, ys, labels)
    c(100, 492, 799, 519)
    p.across(np.linspace(154.5, 732.2, 6), 500, MASKS)


def figS4(p):
    t, c = p.text, p.clear
    for i, heading in enumerate(["Dendritic cells", "CD8+ T cells"]):
        off = 374.7 * i
        c(0, off + 4, 187, off + 25)
        p.panel(12, off + 14, "AB"[i])
        t(40, off + 14, heading, "l")
        c(8, off + 33, 777, off + 50)
        p.across(
            [88, 319.5, 507, 694.5],
            off + 43,
            ["HuBMAP reference", "Mesmer", "CellposeSAM", "CellposeCyto3"],
        )
        c(18, off + 351, 165, off + 368)
        t(92, off + 358, "Reference crop")
        for y, s in [(129.5, "Before"), (294.7, "After")]:
            c(189, off + y - 6, 229, off + y + 6)
            t(226, off + y, s, "r")


def figS5_part_A(p):
    t, c = p.text, p.clear
    c(0, 0, 43, 34)
    p.panel(16, 13, "A")
    c(68, 18, 139.5, 249)
    t(104, 131, "Shared objects retained (%)", angle=90)
    p.down(135.5, np.linspace(28.5, 239.3, 6), range(100, -1, -20))
    c(140, 245, 799, 276)
    p.across(np.linspace(198, 730, 6), 253, MASKS)
    legend = [
        (281, 56, "Directed 5"),
        (355, 60, "Directed 10"),
        (435, 60, "Directed 15"),
        (515, 52, "Mutual 10"),
        (588, 82, "Regional mean"),
    ]
    # The original key occupies the blank band between the 20% and 40% gridlines.
    # Move its symbols as a group, keeping the plot and the print width intact.
    for x, w, _ in legend:
        c(x, 167, x + w, 185)
    symbols = p.image.crop(p.xy(265, 167, 588, 185))
    c(265, 167, 588, 185)
    offset = round(93.5 * p.scale) / p.scale
    p.image.paste(symbols, p.xy(265, 167 + offset))
    for x, _, label in legend:
        t(x + 1, 175.5 + offset, label, "l")


def figS6(p):
    t, c = p.text, p.clear
    for y, s in [(13, "A"), (381, "B"), (672, "C")]:
        c(0, y - 10, 34, y + 10)
        p.panel(13, y, s)
    c(210, 6, 370, 24)
    t(284, 17, "Marker means")
    c(190, 34, 390, 47)
    p.across([203.5, 364], 40, ["0", "1"])
    c(445, 3, 680, 19)
    t(548, 11, "Cells with stored value > 0 (%)")
    for x, v in zip([492, 533, 573.5, 613.4], [25, 50, 75, 100]):
        c(x, 20, x + 24, 37)
        t(x + 2, 28, v, "l")
    order = [
        22,
        21,
        20,
        19,
        18,
        17,
        16,
        15,
        14,
        24,
        13,
        23,
        12,
        11,
        9,
        8,
        7,
        6,
        10,
        5,
        4,
        3,
        1,
        2,
        0,
    ]
    c(20, 46, 134, 313)
    p.down(131, np.linspace(53.7, 305.3, 25), [CELLS[i] for i in order])
    c(125, 312, 795, 377)
    markers = json.loads(
        (
            ROOT / "data/frozen/clustering47_primary_20261108/marker_columns.json"
        ).read_text()
    )
    if len(set(markers)) != 47:
        raise ValueError("Expected 47 distinct marker labels")
    for i, s in enumerate(markers):
        t((699.5 + i * 68.256) / p.scale, 314, s, "l", 90)
    for i, (x, y, ticks, ys) in enumerate(
        [
            (68, 498, [6000, 4000, 2000, 0], [434, 455.5, 476.6, 498]),
            (468, 498, [20000, 15000, 10000, 5000, 0], np.linspace(428, 498, 5)),
            (68, 614.6, [3000, 2000, 1000, 0], np.linspace(535.8, 614.6, 4)),
            (468, 614.6, [40000, 30000, 20000, 10000, 0], np.linspace(546.6, 614.6, 5)),
        ]
    ):
        c(x - 62, y - 90, x - 3, y + 6)
        p.down(x - 6, ys, ticks)
        t(x - 44, y - 40, "Cell count", angle=90)
        c(x + 80, y - 96, x + 232, y - 80)
        t(x + 156, y - 88, METHODS[i])
        c(x + 92, y + 1.5, x + 230, y + 16)
        t(x + 156, y + 9, "Cluster")
    for j, (xs, title, values, ys) in enumerate(
        [
            (
                57.5,
                "ARI",
                ["0.5", "0.4", "0.3", "0.2", "0.1"],
                np.linspace(707, 787, 5),
            ),
            (320.8, "AMI", ["0.5", "0.4"], [726, 762.5]),
            (584, "Shannon index", [2, 1, 0], [730, 761.6, 793]),
            (
                57.5,
                "F1",
                ["0.8", "0.6", "0.4", "0.2", "0.0"],
                np.linspace(886.6, 961, 5),
            ),
            (320.8, "Recall (%)", [75, 50, 25, 0], np.linspace(893, 962, 4)),
            (
                584,
                "Cluster purity (%)",
                [100, 80, 60, 40, 20],
                np.linspace(876.5, 956.4, 5),
            ),
        ]
    ):
        y = 797.7 + (j // 3) * 167.6
        c(xs - 43, y - 99, xs - 2.9, y + 5)
        p.down(xs - 5.5, ys, values)
        c(xs + 35, y - 111, xs + 170, y - 94)
        t(xs + 98.6, y - 102, title)
        c(xs - 4, y + 3.4, xs + 195, y + 36)
        for x, s in zip(np.linspace(xs + 24.6, xs + 172.6, 4), METHODS):
            t(x + 10, y + 17, s, "r", 27)


def figS7(p):
    t, c = p.text, p.clear
    for x, right, s in [
        (218, 325, "Reference agreement"),
        (352, 451, "Gap to upper bound"),
        (480, 608, "Minimum disagreement"),
    ]:
        c(x, 22, right, 41)
        t(x + 2, 33.5, s, "l")
    c(0, 43, 187, 531)
    c(187, 43, 784, 531, check=False)
    for i, row in enumerate(rows(HERE / "figure_s7_agreement_components.csv")):
        y = 61.5 + i * 30.32
        model = next(name for name in MODELS if name in row["model"])
        t(184, y, row["method"] + " · " + model, "r")
        left = 188
        for field, fill in [
            ("reference_agreement_pct", "#80b9a7"),
            ("gap_to_upper_bound_pct", "#edb693"),
            ("minimum_disagreement_pct", "#e3e9ed"),
        ]:
            value = float(row[field])
            width = 5.936 * value
            c(left, y - 11.2, left + width, y + 11.2, fill, False)
            t(left + width / 2, y, f"{value:.1f}")
            left += width
        assert abs(left - 781.6) < 1e-7
        tick = 188 + 5.936 * float(row["cluster_majority_upper_bound_pct"])
        c(tick - 0.36, y - 11.5, tick + 0.36, y + 11.5, "#222222", False)
    c(165, 532, 800, 570)
    p.across(np.linspace(188, 781.6, 6), 539, range(0, 101, 20))
    t(485, 553, "Evaluated cells (%)")


def figS10(p):
    c, t = p.clear, p.text
    c(0, 0, 800, 21.2)
    p.panel(14, 14, "A")
    p.across(np.linspace(123.4, 744.4, 8), 12, DONORS)
    c(18, 37, 89, 531)
    for i, name in enumerate(
        [
            "Duodenum",
            "Proximal jejunum",
            "Mid-jejunum",
            "Ileum",
            "Ascending colon",
            "Transverse colon",
            "Descending colon",
            "Sigmoid colon",
        ]
    ):
        lines = name.split()
        p.down(
            85,
            [
                52 + 66.23 * i + 10 * (k - (len(lines) - 1) / 2)
                for k in range(len(lines))
            ],
            lines,
        )
    c(108, 552, 154, 566)
    t(110, 559, "0.75 mm", "l")
    p.key([95.5, 236.7, 378, 519.4, 660.9], 575.5, 10.3, 5)
    c(0, 628, 800, 678)
    p.panel(14, 640, "B")
    p.across(
        [200, 600], 649, ["B004-A-404 · Mid-jejunum", "B004-A-104 · Transverse colon"]
    )
    p.across([104, 295, 504, 695], 672, ["CODEX", "Reference"] * 2)


def figS11(p):
    c, t = p.clear, p.text
    clusters = [30, 50, 75, 100, 150, 200, 250, 300]
    c(0, 0, 42, 38)
    p.panel(15, 21, "A")
    for j in range(3):
        y = 190.35 + j * 185.86
        for i in range(3):
            x = 73.8 + 246.4 * i
            c(x - 30, y - 148, x + 147, y - 131)
            t(x, y - 139, (DONORS + ["Mean"])[3 * j + i], "l")
            c(x - (40 if not i else 25), y - 130, x - 3, y + 2)
            if not i:
                t(x - 28, y - 65, "Agreement (%)", angle=90)
            p.down(x - 5, np.linspace(y - 125.5, y - 4, 7), range(75, 44, -5))
            c(x - 1, y + 3.4, x + 210, y + 26)
            p.across(np.linspace(x + 9.4, x + 197.1, 8), y + 9, clusters)
            if j == 2:
                t(x + 103, y + 20, "Clusters (K)")
    c(0, 605, 50, 634)
    p.panel(15, 616, "B")
    for i, (title, labs, ys) in enumerate(
        [
            (
                "Mean regional macro-F1",
                ["0.46", "0.44", "0.42", "0.40", "0.38"],
                np.linspace(661, 744, 5),
            ),
            (
                "Mean rare-label recall (%)",
                ["62.5", "60.0", "57.5", "55.0"],
                np.linspace(667.5, 733.6, 4),
            ),
        ]
    ):
        x = 73.8 + i * 374.5
        c(x - 9, 630, x + 211, 649)
        t(x, 641, title, "l")
        c(x - 40, 650, x - 3, 749)
        p.down(x - 5, ys, labs)
        c(x, 749, x + 319, 787)
        p.across(np.linspace(x + 14.2, x + 299, 8), 754, clusters)
        t(x + 156.5, 765, "Clusters (K)")


def figS12(p):
    c, t = p.clear, p.text
    results = {
        (r["donor"], r["arm"]): float(r["agreement"])
        for r in rows(ROOT / "docs/hubmap25/astra_donors.csv")
    }
    ys = np.linspace(56.8, 276.5, 8)
    c(37, 44, 80, 285)
    p.down(78, ys, DONORS)
    c(506, 0, 800, 289)
    for i, arm in enumerate(["primary", "rep2", "rep3"]):
        x = 559 + 95.3 * i
        name = f"Run {i+1}"
        t(x, 23, name)
        p.down(x, ys, [f"{results[d,arm]:.2f}" for d in DONORS], "c")
        x = 222.5 + i * 66.35
        c(x - 5, 326, x + 36, 343)
        t(x, 334.5, name, "l")
    c(67, 291, 486, 316)
    p.across(np.linspace(81.7, 455.4, 9), 298, range(60, 69))
    t(289, 309, "Reference agreement (%)")


def render(n, output, *args):
    p = Artwork(n)
    globals()["fig" + n](p, *args)
    labels, issues = p.finish(output)
    if issues:
        raise ValueError(f"Figure {n}: {issues}")
    print(n, len(labels), "labels")


def render_four(output, scores=HERE / "Figure_4_benchmark_scores.csv"):
    import render_figure_4 as b

    output.mkdir(parents=True, exist_ok=True)
    render("4", output, scores)
    render("4_Continuation", output)
    figure = Image.open(output / "Figure_4.png")
    continuation = Image.open(output / "Figure_4_Continuation.png").resize(
        (b.WIDTH, b.MAP_HEIGHT), Image.Resampling.LANCZOS
    )
    combined = Image.new(
        "RGB", (b.WIDTH, b.HEIGHT + b.ASSEMBLY_GAP + b.MAP_HEIGHT), "white"
    )
    combined.paste(figure, (0, 0))
    combined.paste(continuation, (0, b.HEIGHT + b.ASSEMBLY_GAP))
    combined.save(output / "Figure_4_Complete.png", dpi=b.DPI)
    figure.crop((0, b.WORKFLOW_BOTTOM, b.WIDTH, b.HEIGHT)).save(
        output / "Figure_4B.png", dpi=b.DPI
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    render_four(output)
    for n in WIDTHS:
        if n in {"4", "4_Continuation", "S5_part_C"}:
            continue
        if n in {"S1", "S5_part_B", "S8", "S9"}:
            target = output if n == "S5_part_B" else output / f"Figure_{n}.png"
            name = {"S5_part_B": "s5", "S8": "s8_retained_scores"}.get(n, n.lower())
            subprocess.run(
                [sys.executable, HERE / f"render_figure_{name}.py", "--output", target],
                check=True,
            )
        else:
            render(n, output)


if __name__ == "__main__":
    main()
