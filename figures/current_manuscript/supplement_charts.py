"""Render supplemental charts from released tables at their manuscript widths.

Coordinates are in points, from the upper left. Rows and gutters fit the
existing image slots. Glyphs and markers keep their physical dimensions.
"""

import math
import subprocess
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import pandas as pd
from matplotlib import colormaps
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image
from render_figure_s1 import read_counts
from render_figure_s5 import load_panels
from render_figure_s9 import SITES
from render_print_figures import DONORS, FONT_DIR, MASKS, MODELS, ROOT, WIDTHS
from render_print_figures import HERE as F
from reportlab.lib.colors import Color, HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

H = ROOT / "docs/hubmap25"
D = ROOT / "data/frozen/publication_design"
SLOTS = {
    "S1": (3960, 2376),
    "S2": (3960, 2162),
    "S3": (3432, 2247),
    "S5_part_A": (3375, 1183),
    "S5_part_B": (3960, 1365),
    "S5_part_C": (3960, 2808),
    "S7": (3960, 2880),
    "S9": (3960, 1474),
    "S11": (3960, 3898),
    "S12": (3960, 1700),
}
text_color = "#000000"
ink = "#172934"
axis = "#81919D"
grid = "#DBE3E7"
blue = "#186E9B"
teal = "#238574"
orange = "#B85F24"
slate = "#526782"
white = "#ffffff"
band = "#ecf1f2"
rg = LinearSegmentedColormap.from_list("rg", ["#d86b71", "#f8f9f7", "#6db19b"])


def color(x):
    return HexColor(x) if isinstance(x, str) else Color(*x[:3])


class Chart:
    def __init__(self, name, design_height):
        self.name = name
        self.width = WIDTHS[name]
        self.pixels = SLOTS[name]
        self.height = self.width * self.pixels[1] / self.pixels[0]
        self.ratio = self.height / design_height
        for face, suffix in [("R", ""), ("B", " Bold")]:
            if face not in fm.getRegisteredFontNames():
                fm.registerFont(
                    TTFont(face, str(FONT_DIR / ("Arial" + suffix + ".ttf")))
                )
        self.canvas = Canvas(None, pagesize=(self.width, self.height), invariant=1)
        self.canvas.setLineCap(1)
        self.canvas.setLineJoin(1)
        self.seen = []

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.canvas.showPage()
        with TemporaryDirectory() as directory:
            prefix = Path(directory) / "panel"
            subprocess.run(
                [
                    "pdftoppm",
                    "-singlefile",
                    "-png",
                    "-scale-to-x",
                    str(self.pixels[0]),
                    "-scale-to-y",
                    str(self.pixels[1]),
                    "-",
                    str(prefix),
                ],
                input=self.canvas.getpdfdata(),
                check=True,
            )
            with Image.open(prefix.with_suffix(".png")) as image:
                if image.size != self.pixels:
                    raise ValueError(path)
                dpi = self.pixels[0] * 72 / self.width
                image.save(path, dpi=(dpi, dpi))
        print(self.name, len(self.seen), "labels")

    def line(self, x, y, u, v, col=axis, lw=0.45):
        y *= self.ratio
        v *= self.ratio
        self.canvas.setStrokeColor(color(col))
        self.canvas.setLineWidth(lw)
        self.canvas.line(x, self.height - y, u, self.height - v)

    def rect(self, x, y, a, b, col):
        y *= self.ratio
        b *= self.ratio
        self.canvas.setFillColor(color(col))
        self.canvas.rect(x, self.height - y - b, a, b, fill=1, stroke=0)

    def text(self, x, y, s, a="c", col=text_color, rot=False, *, panel_letter=False):
        y *= self.ratio
        if panel_letter and s not in ("A", "B", "C"):
            raise ValueError(s)
        size = 8 if panel_letter else 6
        s = str(s).replace("-0.", "−0.")
        s = "−" + s[1:] if s.startswith("-") else s
        font = "B" if panel_letter else "R"
        t = fm.stringWidth(s, font, size)
        edge = {"l": 0, "r": -t, "c": -t / 2}[a]
        m = 0.44 * size
        bounds = (
            (x + edge, y - m, x + edge + t, y + m)
            if not rot
            else (x - m, y - edge - t, x + m, y - edge)
        )
        l, u, r, v = bounds
        if l < -0.1 or u < -0.1 or r > self.width + 0.1 or (v > self.height + 0.1):
            raise ValueError((self.name, "bounds", s, bounds))
        for (l0, u0, r0, v0), s0 in self.seen:
            if min(r, r0) - max(l, l0) > 0.25 and min(v, v0) - max(u, u0) > 0.25:
                raise ValueError((self.name, "text overlap", s, s0, bounds))
        self.seen.append((bounds, s))
        self.canvas.saveState()
        self.canvas.translate(x, self.height - y)
        if rot:
            self.canvas.rotate(90)
        self.canvas.setFillColor(color(col))
        self.canvas.setFont(font, size)
        self.canvas.drawString(edge, -0.345 * size, s)
        self.canvas.restoreState()

    def panel(self, x, y, s):
        self.text(x, y, s, panel_letter=True)

    def mark(self, x, y, col, r=1.8, kind="o", edge=white, lw=0.36):
        y *= self.ratio
        self.canvas.setFillColor(color(col))
        self.canvas.setLineWidth(lw)
        self.canvas.setStrokeColor(color(edge))
        if kind == "o":
            self.canvas.circle(x, self.height - y, r, fill=1, stroke=1)
        elif kind == "s":
            self.canvas.rect(x - r, self.height - y - r, 2 * r, 2 * r, stroke=1, fill=1)
        else:
            p = self.canvas.beginPath()
            p.moveTo(x, self.height - y + r)
            p.lineTo(x + r, self.height - y - (0 if kind == "d" else 0.8 * r))
            if kind == "d":
                p.lineTo(x, self.height - y - r)
            p.lineTo(x - r, self.height - y - (0 if kind == "d" else 0.8 * r))
            p.close()
            self.canvas.drawPath(p, fill=1, stroke=1)

    def legend(self, items, y, x=None, gap=14):
        size = 6
        spans = [fm.stringWidth(s, "R", size) + 11 for s, *_ in items]
        xx = (x or self.width / 2) - (sum(spans) + (len(items) - 1) * gap) / 2
        for (s, cl, k), span in zip(items, spans):
            if k == "-":
                self.line(xx, y, xx + 8, y, cl, 0.8)
            elif k == "|":
                self.line(xx + 4, y - 3.5, xx + 4, y + 3.5, cl, 1)
            elif k == "rect":
                self.rect(xx, y - 2.5, 8, 5, cl)
            elif k == "open":
                self.mark(xx + 4, y, white, 1.85, "o", cl, 0.65)
            else:
                self.mark(xx + 4, y, cl, 2.85 if k == "d" else 2, k)
            self.text(xx + 11, y, s, "l")
            xx += span + gap

    def frame(self, x, y, wd, ht, low, hi, yt, fmt=lambda t: str(t), zero=False):
        yval = lambda v: y + ht - ht * (v - low) / (hi - low)
        for v in yt:
            yy = yval(v)
            self.line(
                x,
                yy,
                x + wd,
                yy,
                axis if zero and v == 0 else grid,
                0.55 if zero and v == 0 else 0.38,
            )
            self.text(x - 4, yy, fmt(v), "r")
        self.line(x, y, x, y + ht)
        self.line(x, y + ht, x + wd, y + ht)
        return yval

    def xcats(self, x, y, wd, names=MASKS):
        for j, s in enumerate(names):
            self.text(x + wd * (j + 0.5) / len(names), y, s)

    def bar(self, x, y, wd, vmin, vmax, ticks, title="", cmap=rg, fmt=str):
        for j in range(300):
            self.rect(x + wd * j / 300, y, wd / 300 + 0.04, 3.6, cmap(float(j) / 299))
        for v in ticks:
            xx = x + wd * (v - vmin) / (vmax - vmin)
            self.line(xx, y + 3.6, xx, y + 5.5, axis, 0.35)
            self.text(xx, y + 10, fmt(v))
        if title:
            self.text(x + wd / 2, y + 20, title)

    def heat(self, x, y, wd, ht, arr, vmin, vmax, fmt=None, cmap=rg, gap=0.5):
        vals = np.asarray(arr)
        assert np.isfinite(vals).all()
        a = wd / vals.shape[1]
        b = ht / vals.shape[0]
        for (i, j), q in np.ndenumerate(vals):
            xx = x + j * a
            yy = y + i * b
            self.rect(
                xx + gap / 2,
                yy + gap / 2,
                a - gap,
                b - gap,
                cmap(float((q - vmin) / (vmax - vmin))),
            )
            if fmt:
                t = format(q, fmt)
                if float(t) == 0:
                    t = t.lstrip("+-")
                self.text(xx + a / 2, yy + b / 2, t)


def s12(output):
    chart = Chart("S12", 247)
    df = pd.read_csv(H / "astra_donors.csv")
    arm = ["primary", "rep2", "rep3"]
    table = (
        df[df.arm.isin(arm)]
        .pivot(index="donor", columns="arm", values="agreement")
        .loc[DONORS, arm]
    )
    table.loc["Mean"] = table.mean()
    assert np.allclose(
        table.loc["Mean"],
        pd.read_csv(H / "summary.csv").set_index("arm").loc[arm, "agreement"],
    )
    colors = ["#26597b", "#b4643a", "#687485"]
    radii = [2.45, 2.22, 2.8]
    pos = lambda x: 45 + (x - 60) * 29
    cols = [341, 391, 441]
    chart.text(19, 10, "Donor")
    chart.text(175.5, 10, "Reference agreement (%)")
    for j, x in enumerate(cols):
        chart.mark(x - 11, 10, colors[j], radii[j], "os^"[j], lw=0.4)
        chart.text(x + 3.7, 10, "Run " + str(j + 1))
    for i in range(0, 8, 2):
        chart.rect(1, 20 + 23 * i, 466, 23, "#f5f7f9")
    chart.rect(1, 204, 466, 23, "#edf1f6")
    chart.line(1, 204, 467, 204, "#91a2b4", 0.48)
    chart.line(1, 20, 467, 20, "#91a2b4", 0.39)
    for k in range(60, 70):
        x = pos(k)
        chart.line(x, 20, x, 204, "#e0e6ec", 0.32)
        chart.line(x, 227, x, 230, "#8395a6", 0.38)
        chart.text(x, 238, k)
    chart.line(45, 227, 306, 227, "#8395a6", 0.4)
    for i, (donor, vs) in enumerate(table.iterrows()):
        y = 31.5 + i * 23
        chart.text(19, y, donor)
        for j, v in enumerate(vs):
            chart.mark(
                pos(v), y + (j - 1) * 5.5, colors[j], radii[j], "os^"[j], lw=0.4
            )
            chart.text(cols[j], y, f"{v:.2f}")
    chart.save(output / f"Figure_{chart.name}.png")


def s11(output):
    chart = Chart("S11", 414)
    ds = pd.read_csv(H / "astra_donors.csv")
    summary = pd.read_csv(H / "summary.csv")
    use = ["sweep", "primary"]
    table = (
        ds[ds.arm.isin(use)]
        .pivot(index="donor", columns="k", values="agreement")
        .loc[DONORS]
    )
    sm = summary[summary.arm.isin(use)].set_index("k").loc[table.columns]
    assert np.allclose(sm.agreement, table.mean())
    table.loc["Mean"] = sm.agreement
    chart.panel(7, 8, "A")
    chart.text(5, 145, "Reference agreement (%)", rot=True)

    def plot(x, y, wd, ht, vals, title, lims, ticks, fmt, avg=False, labels=True):
        cc = teal if avg else blue
        chart.text(x, y - 9, title, "l", cc if avg else text_color)
        Y = chart.frame(x, y, wd, ht, *lims, ticks, fmt, 5.9)
        xs = np.linspace(x + 5, x + wd - 5, 8)
        for j, (xx, val) in enumerate(zip(xs, vals)):
            if j:
                chart.line(
                    xs[j - 1], Y(vals[j - 1]), xx, Y(val), cc, 1.15 if avg else 0.95
                )
        for j, (xx, val) in enumerate(zip(xs, vals)):
            chart.mark(xx, Y(val), cc, 2.05 if avg else 1.8)
            if labels:
                chart.text(xx, y + ht + 7, str(table.columns[j]))

    for i, (donor, vs) in enumerate(table.iterrows()):
        j, k = divmod(i, 3)
        x = 29 + 133 * k
        y = 32 + 82 * j
        plot(
            x,
            y,
            118,
            62,
            vs.to_numpy(),
            donor,
            (43, 76),
            [45, 55, 65, 75],
            str,
            i == 8,
            j == 2,
        )
    chart.text(219, 277, "Clusters (K)")
    chart.panel(7, 296, "B")
    plot(
        25,
        305,
        177,
        82,
        sm.macro_f1.to_numpy(),
        "Mean regional macro-F1",
        (0.375, 0.475),
        np.arange(0.38, 0.471, 0.02),
        lambda v: f"{v:.2f}",
    )
    plot(
        235,
        305,
        177,
        82,
        sm.rare_recall.to_numpy() * 100,
        "Mean rare-label recall (%)",
        (53, 65),
        [54, 56, 58, 60, 62, 64],
        str,
    )
    chart.text(219, 406, "Clusters (K)")
    chart.save(output / f"Figure_{chart.name}.png")


def s2(output):
    chart = Chart("S2", 213)
    d = pd.read_csv(F / "figure_s2_coverage.csv")
    x = 40
    wd = 358
    Y = chart.frame(x, 23, wd, 157, 55, 81, range(55, 81, 5))
    X = lambda v: 40 + (v + 1.3) * wd / 62
    for t in range(0, 61, 10):
        chart.text(X(t), 188, t)
    chart.text(9, 101, "Reference agreement (%)", rot=True)
    chart.text(x + wd / 2, 203, "Evaluated cells excluded (%)")
    items = [("Transverse colon", blue, "o"), ("Mid-jejunum", orange, "s")]
    chart.legend(items, 8, x + wd / 2, 23)
    for region, cl, kind in items:
        r = d[d.region.eq(region)].sort_values("votes")
        assert list(r.votes) == [1, 2, 3, 4]
        assert np.allclose((1 - r.kept / r.eligible) * 100, r.excluded_pct)
        z = [(X(a.excluded_pct), Y(a.agreement), a.votes) for a in r.itertuples()]
        for (x, y, _), (u, v, _) in pairwise(z):
            chart.line(x, y, u, v, cl, 1.2)
        for x, y, v in z:
            chart.mark(x, y, cl, 2.55, kind)
            chart.text(x, y + (8 if kind=="s" and v in (1,2) else -8), v, col=cl)
    chart.save(output / f"Figure_{chart.name}.png")


def s3(output):
    chart = Chart("S3", 316)
    d = pd.read_csv(D / "figureS1_archived_metrics.csv")
    chart.legend(
        [
            ("Before REDSEA", slate, "open"),
            ("After REDSEA", blue, "o"),
            ("Paired tissue region", "#8998a4", "-"),
            ("Regional mean", ink, "d"),
        ],
        8,
        218,
    )
    for i, (k, title, low, hi, ticks, prec) in enumerate(
        [
            ("silhouette", "Silhouette score", -0.15, 0.06, [-0.1, -0.05, 0, 0.05], 2),
            (
                "davies_bouldin",
                "Davies–Bouldin index",
                1.7,
                2.6,
                [1.7, 1.9, 2.1, 2.3, 2.5],
                1,
            ),
            (
                "calinski_harabasz",
                "Calinski–Harabasz index",
                0,
                1300,
                [0, 250, 500, 750, 1000, 1250],
                0,
            ),
        ]
    ):
        y = 33 + 94 * i
        chart.panel(7, y - 10, "ABC"[i])
        chart.text(8, y + 35.5, title, rot=True)
        Y = chart.frame(36, y, 370, 71, low, hi, ticks, lambda v, prec=prec: f"{v:.{prec}f}", True)
        for j, m in enumerate(MASKS):
            df = d[d.method.eq(m)].pivot(index="region", columns="condition", values=k)
            assert df.shape == (8, 2)
            x = 36 + 370 * (j + 0.5) / 6
            for z, (v, q) in enumerate(zip(df.before, df.after)):
                xx = x + (z - 3.5) * 0.99
                chart.line(xx - 11, Y(v), xx + 11, Y(q), "#A6B5BE", 0.54)
            for z, (v, q) in enumerate(zip(df.before, df.after)):
                xx = x + (z - 3.5) * 0.99
                chart.mark(xx - 11, Y(v), white, 1.55, "o", slate, 0.55)
                chart.mark(xx + 11, Y(q), blue, 1.7)
            for xx, val in [(x - 11, df.before.mean()), (x + 11, df.after.mean())]:
                chart.mark(
                    xx, Y(val), "#667785" if xx < x else blue, 3.05, "d", ink, 0.42
                )
    chart.xcats(36, 303, 370)
    chart.save(output / f"Figure_{chart.name}.png")


def s5(output, inputs=None):
    chart = Chart("S5_part_A", 160)
    chart.panel(7, 8, "A")
    d = pd.read_csv(D / "figureS3_population.csv")
    variants = ["directed_5", "directed_10", "directed_15", "mutual_10"]
    colors = [blue, teal, orange, slate]
    assert np.allclose(
        d.paired_coverage_of_shared_ids,
        d.n_shared_accepted_same_reference / d.n_shared_object_ids,
    )
    chart.legend(
        [(v.replace("_", " ").capitalize(), cl, "o") for cl, v in zip(colors, variants)]
        + [("Regional mean", ink, "d")],
        9,
        215,
        12,
    )
    x = 40
    wd = 358
    Y = chart.frame(x, 23, wd, 117, 0, 103, range(0, 101, 20))
    chart.xcats(x, 149, wd)
    chart.text(9, 81, "Shared objects retained (%)", rot=True)
    for j, m in enumerate(MASKS):
        for k, (v, col) in enumerate(zip(variants, colors)):
            z = (
                d[(d.method == m) & (d.variant == v)]
                .sort_values("region")
                .paired_coverage_of_shared_ids.to_numpy()
                * 100
            )
            assert len(z) == 8
            xx = x + wd * (j + 0.5) / 6 + (k - 1.5) * 11.2
            for u, a in enumerate(z):
                chart.mark(xx + (u - 3.5) * 0.88, Y(a), col, 1.62, "o", white, 0.28)
            chart.mark(xx, Y(z.mean()), col, 3.2, "d", ink, 0.59)
    chart.save(output / f"Figure_{chart.name}.png")
    reg, ci, t = load_panels(
        inputs
        or SimpleNamespace(
            regions=F / "figure_s5_regional_f1_changes.csv",
            intervals=F / "figure_s5_f1_change_intervals.csv",
            cell_types=F / "figure_s5_cell_type_f1_changes.csv",
        )
    )
    chart = Chart("S5_part_B", 160)
    chart.panel(7, 8, "B")
    chart.legend(
        [
            ("Tissue region", blue, "o"),
            ("95% paired-region bootstrap interval", slate, "|"),
            ("Regional mean", ink, "d"),
        ],
        9,
        215,
        16,
    )
    Y = chart.frame(
        x,
        23,
        wd,
        117,
        -0.06,
        0.08,
        np.arange(-0.06, 0.081, 0.02),
        lambda v: f"{v:.2f}",
        True,
    )
    chart.xcats(x, 149, wd)
    chart.text(9, 81, "Mean cell-type F1 change", rot=True)
    for j, m in enumerate(MASKS):
        xx = x + wd * (j + 0.5) / 6
        row = ci.loc[m]
        chart.line(xx, Y(row.lo), xx, Y(row.hi), slate, 1)
        for u, a in enumerate(reg[m]):
            chart.mark(xx + (u - 3.5) * 2.72, Y(a), blue, 1.8)
        chart.mark(xx, Y(row["mean"]), ink, 3.35, "d")
    chart.save(output / f"Figure_{chart.name}.png")
    chart = Chart("S5_part_C", 307)
    chart.panel(7, 8, "C")
    t = t.loc[t.mean(axis=1).sort_values(ascending=False).index]
    lim = math.ceil(abs(t.to_numpy()).max() * 10) / 10
    for j, m in enumerate(MASKS):
        chart.text(74 + (j + 0.5) * 54, 9, m)
    for i, s in enumerate(t.index):
        chart.text(70, 20 + 10.2 * (i + 0.5), s, "r")
    chart.heat(74, 20, 324, 255, t, -lim, lim, ".2f")
    chart.bar(
        78,
        280,
        316,
        -lim,
        lim,
        [-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6],
        "Mean change in F1",
        fmt=lambda v: f"{v:.1f}",
    )
    chart.save(output / f"Figure_{chart.name}.png")


def s1(path, counts=F / "figure_s1_confusion_counts.csv"):
    chart = Chart("S1", 251)
    d = read_counts(counts)
    for j, (t, title, mx, ticks) in enumerate(
        [
            (d, "Cell count", 6000, range(0, 6001, 1000)),
            (
                100 * d.div(d.sum(axis=1), axis=0),
                "Row fraction (%)",
                100,
                range(0, 101, 20),
            ),
        ]
    ):
        x = [72, 246][j]
        wd = 155
        chart.panel(x - 9, 6, "AB"[j])
        chart.text(x + wd / 2, 6, title)
        chart.bar(
            x + 2,
            14,
            wd - 4,
            0,
            mx,
            ticks,
            cmap=colormaps["Reds"],
            fmt=lambda v: f"{v:,}",
        )
        chart.heat(x, 33, wd, 149, t, 0, mx, None, colormaps["Reds"], gap=0)
        for i, s in enumerate(t.columns):
            chart.text(x + wd / len(t.columns) * (i + 0.5), 186, s, "r", rot=True)
        chart.text(x + wd / 2, 244, "Predicted label")
    for i, s in enumerate(d.index):
        chart.text(68, 33 + 149 / 25 * (i + 0.5), s, "r")
    chart.text(6, 107.5, "Reference label", rot=True)
    chart.save(path)


def s7(output):
    chart = Chart("S7", 310)
    df = pd.read_csv(F / "figure_s7_agreement_components.csv")
    cols = ["#84bfae", "#f0bc98", "#e4eaee"]
    chart.legend(
        [
            ("Reference agreement", cols[0], "rect"),
            ("Gap to upper bound", cols[1], "rect"),
            ("Minimum disagreement", cols[2], "rect"),
            ("Upper bound", ink, "|"),
        ],
        9,
        215,
        12,
    )
    x = 91
    wd = 326
    for i, row in df.iterrows():
        model = next(v for v in MODELS if v in row.model)
        yy = 27 + 16.25 * i
        chart.text(86, yy, row.method + " · " + model, "r")
        vals = [
            row.reference_agreement_pct,
            row.gap_to_upper_bound_pct,
            row.minimum_disagreement_pct,
        ]
        assert math.isclose(sum(vals), 100) and math.isclose(
            sum(vals[:2]), row.cluster_majority_upper_bound_pct
        )
        left = x
        for a, col in zip(vals, cols):
            dx = wd * a / 100
            chart.rect(left, yy - 6.47, dx, 12.94, col)
            chart.text(left + dx / 2, yy, f"{a:.1f}")
            left += dx
        u = x + wd * row.cluster_majority_upper_bound_pct / 100
        chart.line(u, yy - 6.6, u, yy + 6.6, ink, 0.67)
    chart.line(x, 281, x + wd, 281)
    for k in range(0, 101, 20):
        u = x + wd * k / 100
        chart.line(u, 281, u, 284)
        chart.text(u, 289, k)
    chart.text(x + wd / 2, 301, "Evaluated cells (%)")
    chart.save(output / f"Figure_{chart.name}.png")


def s9(path, scores=H / "Figure_S9.csv"):
    chart = Chart("S9", 158)
    d = pd.read_csv(scores)
    if len(d) != 64 or set(d.site) != set(SITES) or set(d.donor) != set(DONORS):
        raise ValueError("Expected eight donors and eight sites")
    for j, (col, a, b) in enumerate(
        [("mapping_pp", "mapped28", "native28"), ("prompt_pp", "primary", "mapped28")]
    ):
        assert np.allclose(d[col], d[a] - d[b])
        x = 72 + j * 200
        chart.panel(x - 5, 8, "AB"[j])
        tab = d.pivot(index="site", columns="donor", values=col).loc[SITES, DONORS]
        tab["Mean"] = tab.mean(axis=1)
        for k, s in enumerate(tab.columns):
            chart.text(x + (k + 0.5) * 190 / 9, 8, s)
        if j == 0:
            for i, s in enumerate(tab.index):
                chart.text(x - 4, 15 + (i + 0.5) * 13.5, s, "r")
        chart.heat(x, 15, 190, 108, tab, -40, 40, "+.1f")
        chart.line(x + 190 * 8 / 9, 15, x + 190 * 8 / 9, 123, axis, 0.5)
    chart.bar(
        146,
        129,
        242,
        -40,
        40,
        range(-40, 41, 10),
        "Difference in reference agreement (percentage points)",
        fmt=lambda v: str(v).replace("-", "−"),
    )
    chart.save(path)


def render_charts(output):
    s1(output / "Figure_S1.png")
    s2(output)
    s3(output)
    s5(output)
    s7(output)
    s9(output / "Figure_S9.png")
    s11(output)
    s12(output)
