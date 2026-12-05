# Archived transfer replay and source tables

## Completed cross-donor scoring

The [archived transfer score bank](../../data/frozen/donor47_deepseek_completion_20261116/README.md) includes the exact frozen references, assignments, profiles, accepted labels, scorer and expected outputs. It delivers all 128 requests and all 9,468 cluster predictions. Run from the repository root with Python 3.12:

```bash
DONOR_BANK=data/frozen/donor47_deepseek_completion_20261116
python3.12 -m pip install -r "$DONOR_BANK/scientific_inputs/requirements.txt"
DONOR_REPLAY=$(mktemp -d)
python3.12 "$DONOR_BANK/scientific_inputs/score_core.py" --bundle "$DONOR_BANK/scientific_inputs" --output "$DONOR_REPLAY/replayed"
```

The scoring replay uses saved labels and frozen classifiers. It runs offline and reproduces the files indexed by the score manifest. The legacy renderer uses IDs 5, S12, and S13. [Score manifest](../../data/frozen/donor47_deepseek_completion_20261116/score_manifest.json)

To regenerate and verify donor figures and tables, install `requirements-publication-figures.txt` and use the same scratch directory:

```bash
python3.12 scripts/render_donor47_figures.py --figures 5 S12 S13 --output "$DONOR_REPLAY/figures"
python3.12 scripts/verify_publication_figures.py --figures 5 S12 S13 --folder "$DONOR_REPLAY/figures"
python3.12 scripts/revision/render_donor47_tables.py --output "$DONOR_REPLAY/tables"
```

The [November 14 donor bank](../../data/frozen/donor47_results_20261114/manifest.json) preserves the original 123 accepted items and 9,093 delivered predictions. Its replay and [table exports](../tables/ieee_donor47_20261114/manifest.json) document that historical snapshot. The [November 16 donor table package](../tables/ieee_donor47_20261116/manifest.json) preserves that replay snapshot. The [SpatialSort random-seed comparison (S14b)](../tables/ieee_donor47_20261116/Table_S14b.csv) remains in the donor table package.

## Former source tables

| Former table | Saved title | Data rows |
| --- | --- | ---: |
| [S13a](../../data/source_data/Table_S13a.csv) | B005 DONOR ANNOTATION | 16 |
| [S13b](../../data/source_data/Table_S13b.csv) | B006 DONOR ANNOTATION | 16 |
| [S15a](../../data/source_data/Table_S15a.csv) | B005 SHARED-23 PREDICTION VOCABULARY COVERAGE | 16 |
| [S15b](../../data/source_data/Table_S15b.csv) | B006 SHARED-23 PREDICTION VOCABULARY COVERAGE | 16 |
| [S18](../../data/source_data/Table_S18.csv) | HISTORICAL B005 AND B006 ANNOTATION ON SHARED 23 LABELS | 32 |

The [Source Data manifest](../../data/source_data/manifest.json) preserves their checksums.

### S13a

Reference agreement and fixed-23-label macro-F1 give equal weight to the eight B005 fields across 270,216 eligible cells. Delivery was complete. Assignments outside the shared vocabulary count as disagreements. Each cluster had one accepted annotation per condition.

### S13b

Reference agreement and fixed-23-label macro-F1 give equal weight to the eight B006 fields across 285,973 eligible cells. Delivery was complete. Assignments outside the shared vocabulary count as disagreements. Each cluster had one accepted annotation per condition.

### S15a

Coverage is the proportion of the 270,216 eligible B005 cells whose archived assignment maps to one of the 23 shared labels. The eight fields receive equal weight. All planned annotations were delivered.

### S15b

Coverage is the proportion of the 285,973 eligible B006 cells whose archived assignment maps to one of the 23 shared labels. The eight fields receive equal weight. All planned annotations were delivered.

### S18

The archives were scored on 270,216 eligible B005 cells and 285,973 eligible B006 cells. The LLMs received means and positive fractions for 47 markers. Supervised classifiers were trained on B004 reference labels and applied to both evaluation donors without retraining. Agreement and macro-F1 equally weight fields within each donor and then the two donor means. Dashes indicate that the supervised classifier results are reported at the two-donor level.
