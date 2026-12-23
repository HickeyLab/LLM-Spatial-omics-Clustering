# B004 GPT-6.3 Astra annotation

On 23 December 2026, GPT-6.3 Astra annotated 1,128 clusters twice, once with means for all 47 markers and once with those means and positive fractions. Leiden, FlowSOM, SpatialSort and PIXIE contributed 300, 299, 229 and 300 clusters. The other three models retained their earlier predictions.

The [request log](requests.csv) links 34 attempts to the [archived messages](../../../../data/frozen/reviewer47_results_20261111/request_bodies) and their [cluster identifiers](../../../../data/frozen/annotation47_results_20261111/accepted_requests.json). All 32 system and user message pairs matched the stored hashes. The prompts offered 28 labels, including Noise. Native OpenAI Responses Batch used `gpt-6.3-astra`, maximum reasoning, JSON object output and no tools. Seed, temperature and top-p were omitted. Output limits were 68,000 tokens except for the two four-cluster SpatialSort groups. Both reached their initial 14,000-token limit and completed on retry with a 60,000-token limit. Each group contributes one [accepted final answer](responses.json). The two attempts per incomplete group are not independent replicates.

The [offline reader](../../../../scripts/b004_astra63.py) validates the answer and prompt joins. Follow the [scoring instructions](../../../hubmap25.md) to reproduce the 25-label results. Within each test region, exclude reference Noise and score retained predictions after mapping. Figure S7 and the all-eligible columns of S8 instead count Noise predictions as disagreements. Figure S2 uses the updated four-model votes on the same calibration and evaluation splits.

| Method | Means (%) | Means with fractions (%) | Change (percentage points) |
|---|---:|---:|---:|
| Leiden | 69.53 | 69.26 | −0.27 |
| FlowSOM | 49.49 | 51.28 | +1.80 |
| SpatialSort | 41.43 | 43.51 | +2.08 |
| PIXIE | 52.38 | 51.44 | −0.94 |

Changes use unrounded scores. The selected-marker columns in Figure S8C use GPT-6 Astra at high reasoning. Both all-marker columns use GPT-6.3 Astra at maximum reasoning. Comparisons across these two pairs also change model and reasoning settings. The matched controls in Table S5 retain their GPT-6 Astra baseline, recorded as `control_baseline` in the [scores](../annotations.csv). The separate Noise experiments and donor-transfer experiments are unchanged.
