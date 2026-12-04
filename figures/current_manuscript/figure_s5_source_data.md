# Figure S5 source data

Panels B and C show F1 changes after spillover compensation for six segmentation methods clustered with Leiden. The paired data cover shared objects in B004 under the shared 23-label vocabulary. Both conditions require the same regional CellID, coordinates, archived reference ID and label, and an accepted match within 10 source-coordinate units. Changes are after minus before compensation, in F1 units.

- [Regional F1 changes](figure_s5_regional_f1_changes.csv) contains the regional points for panel B.
- [Mean changes and intervals](figure_s5_f1_change_intervals.csv) contains the equally weighted regional means and descriptive 95% paired-region bootstrap intervals for panel B.
- [Cell-type F1 changes](figure_s5_cell_type_f1_changes.csv) contains the class-specific means and contributing-region counts for panel C.

The source tables retain the original Leiden and FlowSOM results. The current panels use rows where `clustering` is `Leiden`. For panel A and its matching inputs, see [Table S1](../../docs/tables/ieee_reviewer47_20261119/Table_S1.csv) and the [frozen compensation and matching inputs](../../configs/duke_record_565_manifest.json).

To regenerate panels B and C, install Matplotlib, NumPy and Pillow and make Arial available. Run this command from this directory with a fresh output path.

```sh
python render_figure_s5.py \
  --regions figure_s5_regional_f1_changes.csv \
  --intervals figure_s5_f1_change_intervals.csv \
  --cell-types figure_s5_cell_type_f1_changes.csv \
  --output ../../outputs/figure_s5
```
