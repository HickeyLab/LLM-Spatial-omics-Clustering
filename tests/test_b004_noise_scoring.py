"""Check the primary B004 denominator and the secondary exclusion of Noise."""
import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'figures/current_manuscript'


def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


class NoiseScoringTests(unittest.TestCase):
    def test_only_noise_is_excluded(self):
        labels = json.loads((ROOT / 'docs/hubmap25/labels.json').read_text())
        self.assertEqual([name for name in labels['original']
                          if labels['crosswalk'][name] not in labels['choices']], ['Noise'])
        scores = rows(FIG / 'figure_3_retained_scores.csv')
        self.assertEqual(len(scores), 16)
        for r in scores:
            self.assertEqual(int(r['cells']), 63862)
            self.assertEqual(int(r['retained_cells']) + int(r['excluded_cells']), 63862)
            self.assertLessEqual(float(r['fixed']), float(r['retained']))
        best = max(scores, key=lambda r: float(r['retained']))
        self.assertEqual((best['method'], best['model'], best['retained_cells']),
                         ('leiden', 'Astra', '56560'))
        self.assertAlmostEqual(float(best['retained']), 69.26, places=2)
        self.assertAlmostEqual(float(best['retained_macro_f1']), 0.5131, places=4)
        table = rows(ROOT / 'docs/tables/current_manuscript/Table_S3.csv')
        self.assertEqual(list(table[0].values())[-3:], ['69.53', '69.26', '-0.27'])
        self.assertEqual(sum(float(list(r.values())[-1]) > 0 for r in table), 9)
        opus = next(r for r in scores if r['model'] == 'Opus' and r['method'] == 'leiden')
        counts = rows(FIG / 'figure_s1_confusion_counts.csv')
        self.assertEqual(sum(int(r['Noise']) for r in counts), int(opus['excluded_cells']))

    def test_primary_recall_excludes_predictions_of_noise(self):
        recall = {r['label']: r for r in rows(FIG / 'figure_3d_leiden_recall.csv')}
        counts = rows(FIG / 'figure_3d_retained_recall.csv')
        self.assertEqual(len(counts), 100)
        for r in counts:
            self.assertAlmostEqual(float(recall[r['label']][r['model']]),
                                   100 * int(r['correct']) / int(r['kept']))

    def test_calibration_uses_retained_predictions(self):
        folder = ROOT / 'docs/hubmap25/b004'
        first = {r['field']: r for r in rows(folder / 'coverage.csv') if r['votes'] == '1'}
        fitted = [r for r in rows(folder / 'calibration.csv') if r['variant'] == 'fitted']
        self.assertEqual(len(fitted), 32)
        for row in fitted:
            if row['method'] == 'leiden' and row['model'] == 'openai':
                self.assertEqual(row['test'], first[row['region']]['kept'])
        self.assertAlmostEqual(sum(float(r['brier']) for r in fitted) / len(fitted),
                               0.217, places=3)

    def test_sensitivity_analysis_matches_saved_scores(self):
        keys = ('method', 'model', 'arm')
        saved = {tuple(r[k] for k in keys): r for r in rows(ROOT / 'docs/hubmap25/b004/annotations.csv')}
        data = rows(FIG / 'figure_s8_retained_scores.csv')
        self.assertEqual(len(data), 64)
        for row in data:
            ref = saved[tuple(row[k] for k in keys)]
            self.assertEqual(int(row['cells']), 63862)
            for name in ('fixed', 'retained', 'retained_cells'):
                self.assertAlmostEqual(float(row[name]), float(ref[name]))


class Astra63Tests(unittest.TestCase):
    def test_accepted_answers_reproduce_all_astra_conditions(self):
        from scripts.b004_astra63 import assignments, control_assignments
        import gzip
        from collections import Counter
        from statistics import mean

        vocab = json.loads((ROOT / 'docs/hubmap25/labels.json').read_text())
        mapping = vocab['crosswalk']
        scores = rows(ROOT / 'docs/hubmap25/b004/annotations.csv')
        with gzip.open(ROOT / 'data/frozen/annotation47_results_20261111/reference_cells.csv.gz', 'rt') as f:
            cells = [r for r in csv.DictReader(f) if r['split'] == 'test' and mapping[r['truth_label']]]
        self.assertEqual(len(cells), 63862)
        groups = assignments() | control_assignments()
        self.assertEqual(len(groups), 18)
        self.assertEqual(sum(map(len, groups.values())), 5112)
        for (method, arm), labels in groups.items():
            score, = [r for r in scores if (r['model'], r['method'], r['arm']) == ('openai', method, arm)]
            kept, correct = Counter(), Counter()
            for cell in cells:
                label = mapping[vocab['original'][labels[cell[method]]]]
                if label:
                    kept[cell['File_ID']] += 1
                    correct[cell['File_ID']] += label == mapping[cell['truth_label']]
            self.assertEqual(sum(kept.values()), int(score['retained_cells']))
            self.assertAlmostEqual(mean(100 * correct[f] / kept[f] for f in kept), float(score['retained']))
        baseline = groups['leiden', 'all_means_fractions']
        table = rows(ROOT / 'docs/tables/current_manuscript/Table_S5.csv')
        controls = [r for r in table if r['Clustering method–LLM'] == 'Leiden–Astra']
        self.assertEqual(len(controls), 2)
        for row, arm, expected in zip(controls, ('method_named', 'neighborhood'), (10, 18)):
            control = groups['leiden', arm]
            self.assertEqual(set(control), set(baseline))
            changed = sum(mapping[vocab['original'][control[c]]] != mapping[vocab['original'][baseline[c]]]
                          for c in baseline)
            self.assertEqual(changed, expected)
            self.assertEqual(int(row['Clusters with changed mapped predictions']), changed)
            self.assertEqual(row['Blinded (%)'], '69.26')
            self.assertEqual(row['Control (%)'], '70.33' if arm == 'method_named' else '69.18')

    def test_vote_cutoffs(self):
        records = rows(ROOT / 'docs/hubmap25/b004/coverage.csv')
        display = rows(FIG / 'figure_s2_coverage.csv')
        self.assertEqual([{k: r[k] for k in records[0]} for r in display], records)
        self.assertEqual([int(r['kept']) for r in display if r['votes'] == '4'], [9816, 9511])
