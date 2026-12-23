# Annotate your dataset

Cell Masks assigns a label to each existing cluster from its marker representation and a label vocabulary you supply. Use the [study reproduction guide](manuscript_reproduction.md) for the frozen B004 analysis.

## Install from GitHub

Use Python 3.12 in a dedicated annotation environment. This example checks out the first annotation release into its own folder and creates the environment beside it. Record the commit with your analysis.

```bash
git clone --branch annotation-v0.1.0 --depth 1 \
  https://github.com/HickeyLab/LLM-Spatial-omics-Clustering.git \
  LLM-Spatial-omics-Clustering-annotation
cd LLM-Spatial-omics-Clustering-annotation
git rev-parse HEAD
python3.12 -m venv ../.venv-annotation
source ../.venv-annotation/bin/activate
python -m pip install '.[anndata]'
cell-masks --help
```

For CSV input only, install with `python -m pip install .`. Use the dependency files in the [study reproduction guide](manuscript_reproduction.md) when working with the manuscript and notebooks.

## Prepare an example

The paired example uses [synthetic marker representations](../examples/annotation/cluster_profiles.csv) and [example labels](../examples/annotation/labels.json). Preparation runs locally and requires no API key.

### CSV of marker representations

Use a UTF-8 CSV with `cluster_id` in the first column followed by one column per marker. Supply one row per cluster, unique cluster and marker names, and finite numeric marker means. Cluster IDs are preserved as text. Pass a short description of how the values were processed with `--scale`.

```bash
mkdir -p outputs/public_annotation
cell-masks prepare examples/annotation/cluster_profiles.csv \
  --labels examples/annotation/labels.json \
  --scale 'synthetic processed values' --output outputs/public_annotation/csv-example
```

### Clustered AnnData

Supply an existing `obs` column with cluster assignments, unique marker IDs in `var_names`, and the desired matrix through `--layer`. Pass `X` to use `.X`. Leave your cell measurements on the intended processed scale before running the command. Cell Masks loads the H5AD into memory and computes arithmetic marker means by cluster on the selected matrix.

```bash
mkdir -p outputs/public_annotation
python examples/annotation/make_example_h5ad.py outputs/public_annotation/example.h5ad
cell-masks prepare outputs/public_annotation/example.h5ad --cluster-key cluster --layer processed \
  --labels examples/annotation/labels.json \
  --scale 'synthetic processed values' --output outputs/public_annotation/h5ad-example
```

Both examples use the same synthetic data. Compare the marker representations they produce in `preview.json`.

## Review and submit

Read the run's `preview.json`. It shows the instructions, requested model, label vocabulary, measurement scale, marker representations and request limits. By default, the tool uses the documented [`gpt-6.1-terra` model](https://developers.openai.com/api/docs/models/gpt-6.1-terra). Supply `--model` during preparation to choose an OpenAI Responses model available to your account with Structured Outputs support. Record the requested and reported model IDs for your run.

Provide your own API key through the `OPENAI_API_KEY` environment variable. Submit only after reviewing the marker representations and labels being sent to OpenAI. Source files and original cluster IDs stay local. Submission uses paid foreground requests subject to your account's [API data controls](https://developers.openai.com/api/docs/guides/your-data). Adjust `--batch-size`, `--max-requests` and `--max-output-tokens` during preparation to bound the workload.

```bash
cell-masks submit outputs/public_annotation/csv-example --execute
```

Read `annotations.csv` for one row per original cluster ID, its returned label when valid, and its status. Read `run.json` for input checksums, marker metadata, the map to outbound query IDs, and per-attempt model, status and usage receipts when supplied. Keep the run directory private if its marker representations or labels are sensitive. Benchmark accuracy in the published study describes the frozen B004 setup.

## Recover an interrupted run

Run `submit --execute` on the same directory to continue pending work or retry a rate limit that OpenAI explicitly reported. Completed requests are skipped and each attempt counts toward the original request limit. Missing, invalid, refused and incomplete responses remain visible as statuses so you can review them.

After a connection failure or interruption, a request may be marked `sending` or `ambiguous`. Consult the provider receipt or your account records before retrying. If you confirm the request was never processed, record that finding with `--resolution confirmed-not-processed`. To leave the affected request unresolved and continue the other work, use `--resolution close-unresolved`.

```bash
cell-masks reconcile outputs/public_annotation/csv-example request-0001 --resolution close-unresolved
cell-masks submit outputs/public_annotation/csv-example --execute
```
