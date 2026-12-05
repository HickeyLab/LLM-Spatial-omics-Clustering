# Figure S1 source data

The two confusion matrices use the archived Leiden–Opus 5.5 assignments based on marker means and positive fractions. Both matrices pool the 62,369 cells evaluated under the 23-label vocabulary in the transverse colon and mid-jejunum test regions of B004. Rows are reference labels, and columns are model-assigned labels. The final column groups assignments outside the 23-label vocabulary. The 23 reference labels are ordered by decreasing pooled label-specific F1, with alphabetical ties.

- [Panel A counts](figure_s1_confusion_counts.csv) gives the number of cells for each reference-label and model-assigned-label combination.
- [Panel B row fractions](figure_s1_confusion_row_fractions.csv) divides each count by its row total. The CSV uses fractions on a 0–1 scale, and the figure shows percentages.
- [Cluster-level agreement decomposition](figure_s1_agreement_components.csv) gives the former panel B data for all 300 Leiden clusters and 203,220 cells evaluated under the 23-label vocabulary across all eight B004 regions. Rows are ordered by decreasing reference-majority fraction, with cluster ID breaking ties.

For each cluster, `reference_matches` counts cells whose assignment matched their reference label. `reference_majority_cells` counts cells with the most frequent reference label, with alphabetical ties. `gap_cells` is the reference-majority count minus the match count. `minority_reference_cells` is the eligible count minus the reference-majority count. The four fraction columns divide these counts by `eligible_cells`. Agreement, gap and minority fraction sum to 1.

All 552 matrix entries and all 300 cluster rows were checked against the archived figure data. The inputs are the frozen [B004 reference cells](../../data/frozen/annotation47_results_20261111/reference_cells.csv.gz), [Opus 5.5 cluster predictions](../../data/frozen/annotation47_results_20261111/cluster_predictions.csv), and [mapping to the 23-label vocabulary](../../data/frozen/donor47_results_20261114/scientific_inputs/protocol.json).

To render the figure, run the following command from this directory with NumPy, Matplotlib and Pillow installed. Set `--font-dir` to the directory containing `Arial.ttf` and `Arial Bold.ttf` if the fonts are stored outside the default macOS font directory.

```sh
python render_figure_s1.py figure_s1_confusion_counts.csv --output Figure_S1.png
```
