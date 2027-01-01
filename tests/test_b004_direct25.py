"""Offline checks for Figures 3, S1, S2, S7 and S8 and Tables S3–S6."""
from pathlib import Path
import sys
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from b004_direct25 import build, SOURCE, ARM

FIG = ROOT / "figures/current_manuscript"
TABLE = ROOT / "docs/tables/current_manuscript"


class Direct25Tests(unittest.TestCase):
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            build(out)
            files = list(out.glob("*.csv"))
            self.assertEqual(len(files), 19)
            for f in files:
                dest = (FIG if f.name.startswith(("map_", "figure_")) else
                        TABLE if f.name.startswith(("Table_", "opus_")) else SOURCE)
                with self.subTest(file=f.name):
                    if f.name.startswith("Table_"):
                        self.assertEqual(f.read_text(), (dest / f.name).read_text())
                    else:
                        pd.testing.assert_frame_equal(
                            pd.read_csv(f), pd.read_csv(dest / f.name),
                            rtol=1e-7, atol=1e-9, check_dtype=False)

    def test_all_cell_panels(self):
        scores = pd.read_csv(SOURCE / "scores.csv")
        self.assertEqual(len(scores), 71)
        self.assertTrue(scores.cells.eq(63862).all())
        panel = scores[scores.arm == ARM]
        self.assertEqual(len(panel), 16)
        for key, model, exp, digits in [('agreement_pct', 'Helium', 62.95, 2),
                                         ('macro_f1', 'Astra', .4880, 4)]:
            best = panel.loc[panel[key].idxmax()]
            self.assertEqual((best.method, best.model), ('leiden', model))
            self.assertAlmostEqual(best[key], exp, places=digits)
        matrix = pd.read_csv(FIG / 'figure_s1_confusion_counts.csv', index_col=0)
        self.assertEqual(matrix.shape, (25, 25))
        self.assertEqual(matrix.values.sum(), 63862)
        bars = pd.read_csv(FIG / 'figure_s7_agreement_components.csv')
        self.assertEqual(len(bars), 16)
        self.assertTrue(bars.reference_agreement_pct.is_monotonic_decreasing)
        self.assertTrue((bars.reference_agreement_pct + bars.gap_to_upper_bound_pct +
                         bars.minimum_disagreement_pct - 100).abs().lt(1e-10).all())
        markers = pd.read_csv(FIG / 'figure_s8_scores.csv')
        self.assertEqual(len(markers), 64)
        self.assertEqual(len(pd.read_csv(TABLE / 'Table_S5.csv')), 7)
        self.assertEqual(pd.read_csv(TABLE / 'Table_S4.csv').shape, (4, 4))

    def test_raw_votes_and_calibration(self):
        raw = pd.read_csv(FIG / 'figure_s2_coverage.csv')
        self.assertEqual(raw.kept.tolist(), [30600, 28891, 26889, 12190, 33262, 30161, 24462, 20359])
        self.assertAlmostEqual(raw[raw.votes == 1].agreement.mean(), 61.112395035179205)
        cal = pd.read_csv(SOURCE / 'calibration.csv')
        self.assertEqual(len(cal), 96)
        self.assertTrue(cal.groupby(['method', 'model', 'region']).test.nunique().eq(1).all())
        focal = cal[(cal.method == 'leiden') & (cal.model == 'Astra') & (cal.variant == 'fitted')]
        self.assertEqual(focal.test.sum(), 39444)
        self.assertAlmostEqual(cal[cal.variant == 'fitted'].brier.mean(), .221, places=3)

    def test_supervised(self):
        data = pd.read_csv(TABLE / 'Table_S6.csv')
        self.assertEqual(len(data), 16)
        self.assertEqual(data.iloc[3, -2:].tolist(), [70.45, .5011])
        old = pd.read_csv(SOURCE.parent / 'historical_display/Table_S6.csv')
        self.assertEqual(data.eq(old).all(axis=1).tolist(), data.iloc[:, 0].eq("FlowSOM").tolist())
