"""Verify the Figure 4 region, deposited art and common-label scoring offline."""

import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures/current_manuscript"
EXTERNAL = FIG / "external_benchmark"


class Figure4Comparisons(unittest.TestCase):
    def test_region(self):
        with (ROOT / "docs/hubmap25/astra_fields.csv").open() as source:
            regions = [r for r in csv.DictReader(source)
                       if r["arm"] == "primary" and r["k"] == "300"]
        self.assertEqual(len(regions), 64)
        ranked = sorted((Fraction(int(r["matches"]), int(r["cells"])), r["field"])
                        for r in regions)
        median = (ranked[31][0] + ranked[32][0]) / 2
        self.assertEqual(f"{float(100 * median):.2f}", "63.08")
        self.assertEqual(ranked[31], (Fraction(28990, 45970),
                                     "66714459648e063073aa34a311b280d6"))
        self.assertEqual(median - ranked[31][0], ranked[32][0] - median)

    def test_figure_assets(self):
        crosswalk = json.loads((ROOT / "configs/manuscript_display_crosswalk.json").read_text())
        record = crosswalk["figures"]["4"]
        caption = record["caption"]
        self.assertIn(caption, (FIG / "Figure_captions.txt").read_text())
        for term in ["B006", "45,970", "28,990", "63.06%", "63.08%", "Table S8"]:
            self.assertIn(term, caption)
        for asset in record["images"] + [record["complete_image"]]:
            digest = hashlib.sha256((ROOT / asset["path"]).read_bytes()).hexdigest()
            self.assertEqual(asset["sha256"], digest)

    def test_shared_reference_comparison(self):
        replay = subprocess.check_output([sys.executable, str(EXTERNAL / "score_shared_labels.py")])
        self.assertEqual(replay.decode().splitlines(),
                         (EXTERNAL / "Table_S8_shared_labels.csv").read_text().splitlines())
        rows = list(csv.DictReader(replay.decode().splitlines()))
        self.assertEqual(len(rows), 14)
        for specimen, n in (("barrett", 30335), ("tonsil", 142101)):
            selected = [r for r in rows if r["cohort"] == "stellar_paper_" + specimen]
            self.assertEqual(len({r["method"] for r in selected}), 7)
            self.assertEqual({int(r["shared_label_cells"]) for r in selected}, {n})
