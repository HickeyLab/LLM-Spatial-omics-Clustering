# B004 direct 25-label benchmark

Run from the repository root with Python 3.12. This offline replay uses the saved cluster assignments. It makes no model requests.

```sh
python -m pip install -r requirements-reviewer47.txt
python scripts/b004_direct25.py results/direct25
python -m unittest discover -s tests -p 'test_b004*.py'
```

[Settings](settings.json) records each model ID, reasoning level, access route, decoding fields and accepted request count. The [assignment file](assignments.csv) contains 20,076 predictions in 284 accepted requests. Request numbers are local to each model. Position records the row within the saved request group. Join on model, clustering method, input arm and cluster ID. The integer code indexes the zero-based `choices` list in the [vocabulary](../../labels.json). Three Opus responses needed enclosing code fences removed before parsing. One DeepSeek request was retried. Each condition uses a single accepted prediction per cluster. The replay starts at the accepted labels and excludes provider receipts, credentials and private drafts.

## Analysis

- [Scores](scores.csv) and [regional values](regions.csv) cover four models, four clustering methods and four marker inputs, plus five Opus and two Astra prompt controls. Only reference Noise is excluded. The transverse colon (30,600 cells) and mid-jejunum (33,262 cells) receive equal weight. Macro-F1 averages all 25 labels in each region, with zero for absent classes. Figure 3D and the S1 confusion matrices pool cell counts.
- Figure 3 uses means and positive fractions for all 47 markers. Leiden–Helium led in agreement (62.95%) and Leiden–Astra in macro-F1 (0.4880). The initial B004 comparison motivated selection of Leiden–Astra for Figure 4, which uses means alone. The historical [28-choice replay](../historical_display) remains separate. Versions and reasoning settings changed for some models, confounding comparisons across vocabularies.
- Figure S2 counts the models assigning the Astra label, including Astra. The one-vote threshold keeps all eligible cells (61.11% agreement). Four votes keep 12,190 transverse-colon and 20,359 mid-jejunum cells. [Calibration](calibration.csv) uses the frozen partition by region and cluster for logistic fits and both comparators. The Leiden evaluation subset has 39,444 cells. Each distinct estimated probability defines one group for expected calibration error.
- [Table S6](../../../tables/current_manuscript/Table_S6.csv) uses [archived classifier predictions](../../../../data/frozen/reviewer47_results_20261111/baselines/classifier_cluster_predictions.csv) without retraining. The [regional results](classifier_regions.csv) count predicted Noise as a disagreement and a miss for the reference class. Their equal-weight averages match the fixed-denominator scores in [annotations.csv](../annotations.csv).

The [renderer guide](../../../figure_map.md) covers the five panels and their source files. The replay tests compare the regenerated tables with the [editable table sources](../../../tables/current_manuscript) and the plot inputs with [current artwork](../../../../figures/current_manuscript).
