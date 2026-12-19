# HuBMAP supervised reference agreement

For the seven-donor comparison, the classical and Seurat classifiers use the same four frozen B004 training fields. The training set contains 86,431 cells with reference labels that map to the 25-label vocabulary and 47 processed CODEX markers. The query donors are held out completely. The 25-label evaluation roster is fixed independently for each donor. All methods score the same eligible cell IDs, with each of the eight fields receiving equal weight within its donor.

`run_classical.py` uses the Figure 4 external benchmark estimators and seed 20261123 with XGBoost 3.4.1 and scikit-learn 1.9.1. The linear SVM fits its scaler on B004. `run_seurat.py` invokes the Seurat 6.0.1 anchor-transfer adapter `seurat_transfer.R` using the continuous marker data layer, B004 feature scaling and PCA, and query-to-reference projection.

Both drivers take staged NumPy files named by donor. Each file contains the matrix `x`, reference codes `y`, string arrays `cell_id` and `field_id`, and the ordered vocabularies `marker_names` and `label_names`. The pair `(field_id, cell_id)` identifies an individual cell. Target reference codes are used for evaluation after predictions are written. The drivers write one prediction archive and checksum receipt per method and donor.

STELLAR was refit for each donor with the 28 original categories. The four B004 training regions contain 90,296 cells before excluding Noise. Each target graph included all unlabeled cells from one donor. We mapped native per-cell argmax predictions to 25 labels after fitting. An assignment of Noise on an eligible cell counts as an error. The [training and query roster](../../../docs/hubmap25/roster.json) and [field scores](../../../docs/hubmap25/supervised_fields.csv) cover both training directions. The [STELLAR driver](run_stellar.py) uses snap-stanford/stellar at commit 13c81ad41d4db7cc44c3a7d2d6cd5b15c5ad2b2c, seed 1 and 20 epochs.

## Reciprocal B004 comparison

The six supervised scores in the B004 row use four labeled B005 training fields from tissue regions sampled in both donors. The classical classifiers and Seurat use the same 47 markers and the 101,751 training cells with reference labels that map to the 25-label vocabulary. The linear SVM scaler and Seurat reference scaling and PCA are fitted on those B005 cells. STELLAR uses the 28-label vocabulary with all 103,328 training cells in the same fields and maps its predictions to the 25-label vocabulary. Each method scores the same 209,587 eligible B004 cells with equal weighting across eight fields. The seven-donor means in the validation summary exclude this comparison. [Displayed reciprocal scores](../Figure_4_benchmark_scores.csv)

The [reciprocal drivers](reciprocal) use B005 as the labeled source and B004 as the query. The seven-donor mean omits this row.
