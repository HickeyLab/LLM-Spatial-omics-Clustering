"""Regression checks for signed changes in Figures S5C and S9."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "figures/current_manuscript"))
try:
    from hubmap_plot import cell_text
finally:
    sys.path.pop(0)


class HeatmapLabelTests(unittest.TestCase):
    def test_rounded_zeros(self):
        self.assertEqual(cell_text(-0.003286, ".2f"), "0.00")
        for value in (-0.02805, -0.0, 0.0, 0.01503, 0.02316):
            self.assertEqual(cell_text(value, "+.1f"), "0.0")

    def test_nonzero_signs(self):
        self.assertEqual(cell_text(-0.006, ".2f"), "−0.01")
        self.assertEqual(cell_text(0.006, ".2f"), "0.01")
        self.assertEqual(cell_text(-0.06, "+.1f"), "−0.1")
        self.assertEqual(cell_text(0.06, "+.1f"), "+0.1")
