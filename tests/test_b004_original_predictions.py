"""Keep all current B004 comparisons tied to the same original DeepSeek calls."""

import csv
import gzip
import json
from pathlib import Path
from statistics import mean
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'figures/current_manuscript'
DATA = ROOT / 'docs/hubmap25'
BANK = ROOT / 'data/frozen/annotation47_results_20261111'
ARM = 'all_means_fractions'


def read(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


class OriginalPredictionsTests(unittest.TestCase):
    def test_replay_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([sys.executable, ROOT / 'scripts/b004_figure_tables.py',
                            DATA / 'b004', folder], check=True)
            files = list(Path(folder).glob('*.csv'))
            self.assertEqual(len(files), 6)
            for path in files:
                self.assertEqual(read(path), read(FIG / path.name), path.name)

    def test_same_original_deepseek_assignments(self):
        mapping = json.loads((DATA / 'labels.json').read_text())['crosswalk']
        original = [r for r in read(BANK / 'cluster_predictions.csv')
                    if r['model_family'] == 'deepseek' and r['arm'] == ARM]
        calls = {(r['method'], r['cluster_id']): mapping[r['pred_label']] for r in original}
        self.assertEqual(len(calls), 1128)
        with gzip.open(BANK / 'reference_cells.csv.gz', 'rt') as stream:
            cells = [r for r in csv.DictReader(stream)
                     if r['split'] == 'test' and r['truth_label'] != 'Noise']
        self.assertEqual(len(cells), 63862)
        main = [r for r in read(FIG / 'figure_3_retained_scores.csv') if r['model'] == 'DeepSeek']
        self.assertEqual(len(main), 4)
        table = read(ROOT / 'docs/tables/current_manuscript/Table_S3.csv')
        sensitivity = read(FIG / 'figure_s7_agreement_components.csv')
        marker = read(FIG / 'figure_s8_retained_scores.csv')
        for row in main:
            method, label = row['method'], row['clustering_method']
            fields = {}
            for cell in cells:
                pred = calls[method, cell[method]]
                values = fields.setdefault(cell['File_ID'], [0, 0, 0])
                values[0] += 1
                values[1] += pred is not None
                values[2] += pred == mapping[cell['truth_label']]
            self.assertEqual(len(fields), 2)
            retained = mean(100 * n / k for _, k, n in fields.values())
            fixed = mean(100 * n / count for count, _, n in fields.values())
            self.assertEqual(sum(n for _, n, _ in fields.values()), int(row['retained_cells']))
            self.assertAlmostEqual(retained, float(row['retained']))
            s7, = [r for r in sensitivity if r['method'] == label and r['model'].startswith('DeepSeek')]
            self.assertAlmostEqual(fixed, float(s7['reference_agreement_pct']))
            s8, = [r for r in marker if (r['method'], r['model'], r['arm']) == (method, 'deepseek', ARM)]
            self.assertAlmostEqual(retained, float(s8['retained']))
            self.assertAlmostEqual(fixed, float(s8['fixed']))
            s3, = [r for r in table if r['Clustering method'] == label and r['Model'].startswith('DeepSeek')]
            self.assertEqual(f'{retained:.2f}', s3['Means and positive fractions for all 47 markers (%)'])

    def test_recall_ranking_and_components(self):
        recall = read(FIG / 'figure_3d_leiden_recall.csv')
        scores = [mean(float(row[k]) for k in ('Argon', 'Astra', 'DeepSeek', 'Opus')) for row in recall]
        self.assertEqual(scores, sorted(scores, reverse=True))
        data = read(FIG / 'figure_s7_agreement_components.csv')
        agreement = [float(r['reference_agreement_pct']) for r in data]
        self.assertEqual(agreement, sorted(agreement, reverse=True))
        self.assertEqual(len(data), 16)
        for i, row in enumerate(data):
            self.assertEqual(int(row['display_rank']), i+1)
            self.assertAlmostEqual(agreement[i] + float(row['gap_to_upper_bound_pct'])
                                   + float(row['minimum_disagreement_pct']), 100)
