# HuBMAP 25-label vocabulary preview

This preview applies a second scoring rule to the archived B004 predictions. The released figures, tables and [Figure 4B protocol](../figures/current_manuscript/Figure_4B_protocol.md) retain their original scoring rules. No new model calls are involved.

## Which labels change?

Start with the 28 HuBMAP reference categories. Exclude only cells labeled Noise. Combine CD36 high Endothelial and CD36 low Endothelial as Endothelial, and combine CD49a+ Smooth muscle and Smooth muscle as Smooth muscle. The resulting 25 labels preserve **ITLN+ Epithelial** and **PDPN+ Stromal** as separate categories. These names retain the source annotations without assuming a more specific cell identity.

The preview uses the [existing crosswalk](../data/frozen/donor47_results_20261114/scientific_inputs/protocol.json) for the other 23 labels. The same mapping applies to reference labels and saved predictions. M1 macrophages, M2 macrophages and NK cells remain distinct.

| Reference population | 23 labels | ITLN+ Epithelial added | PDPN+ Stromal added | 25 labels |
| --- | ---: | ---: | ---: | ---: |
| B004 test regions | 62,369 | 824 | 669 | 63,862 |
| All B004 regions | 203,220 | 3,664 | 2,703 | 209,587 |
| Eight HuBMAP donors | 2,046,305 | 24,540 | 32,818 | 2,103,663 |

The populations overlap. Counts use the original reference labels before filtering predictions. Across the eight donors, 54,492 of the 2,158,155 cells have the reference label Noise. Both restored categories occur in all 64 regions.

## Reproduce the B004 comparison

From the repository root, use Python 3.12 with the standard library.

```sh
python3 scripts/preview_hubmap25.py > hubmap25-preview.csv
```

The [script](../scripts/preview_hubmap25.py) reads the [archived 28-choice predictions](../data/frozen/annotation47_results_20261111/cluster_predictions.csv) and the matching [reference cells](../data/frozen/annotation47_results_20261111/reference_cells.csv.gz). It checks all 32 original agreement percentages against [Table S3](tables/current_manuscript/Table_S3.csv) before writing the comparison. It uses the original DeepSeek predictions from Table S3. Figure 3 uses a separate DeepSeek rerun.

Each of the 16 clustering method and model pairs has two inputs and two scoring vocabularies. Each row reports both scoring rules.

- **All eligible cells** (`agreement_pct`) counts a prediction outside the scoring vocabulary as an error.
- **Retained cells** (`retained_agreement_pct`) includes only predictions in the scoring vocabulary. The cells can differ across inputs and models.

Both scores give the two test regions equal weight. The cell counts are totals across regions. Changing the vocabulary can change both the reference population and the retained predictions.

## What remains unmeasured?

The original B004 prompts offered all 28 categories. This lets us rescore those predictions under either vocabulary. In contrast, the eight-donor Figure 4B prompts offered only 23 choices. The reported 65.02% therefore describes the 23-label experiment. Measuring agreement when the model can predict both additional categories requires new 25-choice annotations. The same distinction applies to the direct prompt comparison, cluster-count sweep and repeatability analysis in Figures S9, S11 and S12.

A full comparison also requires evaluating all supervised methods on the expanded populations, refitting those trained on the restricted vocabulary, and regenerating dependent maps, bounds and tables. The 23 external cohorts use their own label lists and are unaffected.
