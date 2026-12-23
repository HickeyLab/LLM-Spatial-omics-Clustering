"""Guard manuscript display numbering and stable native replay paths."""
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SupplementaryFigureLabelTests(unittest.TestCase):
    def test_print_sizes_and_widths_cover_every_placement(self):
        import ast
        directory = ROOT / "figures/current_manuscript"
        manifest = json.loads((directory / "Figure_manifest.json").read_text())
        self.assertEqual(manifest["typography"], {
            "family": "Arial", "regular_pt": 6, "bold_panel_letter_pt": 8,
            "regular_5pt": ["1", "2", "3", "S8", "S6A cell-type names", "S6C angled method names"],
        })
        # Read constants without requiring the optional plotting environment.
        tree = ast.parse((directory / "render_print_figures.py").read_text())
        widths = next(ast.literal_eval(node.value) for node in tree.body
                      if isinstance(node, ast.Assign) and node.targets[0].id == "WIDTHS")
        self.assertEqual(widths, {
            Path(row["filename"]).stem.removeprefix("Figure_"): row["manuscript_width_pt"]
            for row in manifest["files"]
        })
        self.assertTrue(all(width > 0 for width in widths.values()))
        for row in manifest["files"]:
            image = directory / row["filename"]
            self.assertEqual(image.stat().st_size, row["bytes"])
            with image.open("rb") as handle:
                header = handle.read(24)
            self.assertEqual(header[12:16], b"IHDR")
            self.assertEqual([int.from_bytes(header[i:i + 4], "big") for i in (16, 20)],
                             row["dimensions_px"])
        assembled = manifest["assembled_figures"]["4"]
        self.assertEqual(hashlib.sha256((directory / assembled["filename"]).read_bytes()).hexdigest(),
                         assembled["sha256"])

    def test_native_inventory_has_the_expected_supplementary_notebooks(self):
        records = json.loads((ROOT / 'configs/manuscript_inventory.json').read_text())['figures']
        paths = []
        for number in range(1, 11):
            record = records[f'S{number}']
            path = ROOT / record['notebook']
            self.assertTrue(path.is_file(), path)
            paths.append(path)
            source = '\n'.join(''.join(c['source']) for c in json.loads(path.read_text())['cells'])
            self.assertTrue(f'Figure S{number}' in source or f'Figure S{number:02}' in source, path)
        self.assertEqual(len(set(paths)), 10)

    def test_renumbered_compatibility_notebooks_point_to_current_owners(self):
        aliases = {
            'figure_s03_clustering_inputs_and_diagnostics.ipynb': 'figure_s04_reference_and_clustering_diagnostics.ipynb',
            'figure_s04_annotation_diagnostics.ipynb': 'figure_s06_annotation_diagnostics.ipynb',
        }
        for old, current in aliases.items():
            text = (ROOT / 'notebooks/final_figures' / old).read_text()
            self.assertIn(current, text)

    def test_supporting_s4_runner_preserves_legacy_import_compatibility(self):
        path = ROOT / 'notebooks/supplementary/figure_s04_reference_and_clustering_diagnostics.ipynb'
        notebook = json.loads(path.read_text())
        self.assertEqual(notebook['metadata']['figure_id'], 'figure_s04')
        self.assertEqual(notebook['metadata']['canonical_notebook'],
                         'notebooks/final_figures/figure_s04_reference_and_clustering_diagnostics.ipynb')
        source = '\n'.join(''.join(c['source']) for c in notebook['cells'])
        self.assertIn('llm_spatial_omics_clustering.figure_s03', source)
        for panel in 'ABCDE':
            self.assertIn(f'Supplementary Figure S4{panel}', source)
        self.assertNotIn('/Users/', source)

    def test_navigation_uses_the_current_figure_map(self):
        index = json.loads((ROOT / 'configs/manuscript_display_crosswalk.json').read_text())
        records = index['figures']
        expected_ids = {str(i) for i in range(1, 5)} | {f'S{i}' for i in range(1, 13)}
        self.assertEqual(set(records), expected_ids)
        self.assertEqual(records['S7']['source_figure_id'], 'S7')
        self.assertEqual(records['S8']['source_figure_id'], 'S8')
        self.assertIn('Changes in Astra reference agreement under the 28-label and 25-label vocabularies.', records['S9']['caption'])
        self.assertIn('Sensitivity of Astra annotation to the number of Leiden clusters across eight HuBMAP donors.', records['S11']['caption'])
        self.assertIn('Reference agreement across three independent Astra annotation runs at K=300.', records['S12']['caption'])
        self.assertEqual(records['S11']['panels'], ['A', 'B'])
        self.assertEqual(records['S12']['panels'], [])
        manifest_path = ROOT / index['current_artwork_manifest']
        artwork_manifest = json.loads(manifest_path.read_text())
        self.assertEqual(artwork_manifest['figure_count'], len(expected_ids))
        self.assertEqual(artwork_manifest['png_count'], 19)
        caption_path = ROOT / 'figures/current_manuscript/Figure_captions.txt'
        self.assertEqual(hashlib.sha256(caption_path.read_bytes()).hexdigest(),
                         artwork_manifest['captions_sha256'])
        self.assertEqual(caption_path.read_text().strip().split('\n\n'),
                         [record['caption'] for record in records.values()])

        figure_map = (ROOT / 'docs/figure_map.md').read_text()
        notebook_index = (ROOT / 'notebooks/final_figures/README.md').read_text()
        self.assertIn('../../docs/figure_map.md', notebook_index)
        self.assertNotIn('figures/current_manuscript/PNG/', notebook_index)
        images = {}
        for figure_id, record in records.items():
            self.assertIn(f'| {figure_id}. ', figure_map)
            self.assertTrue(record['caption'].startswith(f'Figure {figure_id}. '))
            if 'native_notebook' in record:
                self.assertIn(Path(record['native_notebook']).name, figure_map)
            for entry in record['images']:
                image = ROOT / entry['path']
                self.assertIn(image.name, figure_map)
                self.assertNotIn(image, images)
                self.assertEqual(hashlib.sha256(image.read_bytes()).hexdigest(), entry['sha256'])
                images[image] = entry['sha256']

        with (manifest_path.parent / 'Figure_inventory.csv').open(newline='') as handle:
            inventory = list(csv.DictReader(handle))
        self.assertEqual([(row['current_figure'], row['file'], row['sha256']) for row in inventory],
                         [(entry['current_figure'], entry['filename'], entry['sha256'])
                          for entry in artwork_manifest['files']])
        self.assertEqual(len(images), 19)
        self.assertEqual(images, {manifest_path.parent / entry['filename']: entry['sha256']
                                  for entry in artwork_manifest['files']})
        self.assertEqual(set(images), set((manifest_path.parent / 'PNG').glob('*.png')))
        self.assertEqual([Path(entry['path']).name for entry in records['4']['images']],
                         ['Figure_4.png', 'Figure_4_Continuation.png'])
        self.assertEqual(records['4']['panels'], ['A', 'B', 'C'])
        self.assertEqual([entry['part'] for entry in records['4']['images']], ['A–B', 'C'])
        self.assertEqual([Path(entry['path']).name for entry in records['S5']['images']],
                         [f'Figure_S5_part_{part}.png' for part in 'ABC'])


if __name__ == '__main__':
    unittest.main()
