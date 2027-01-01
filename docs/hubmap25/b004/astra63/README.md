# Historical B004 GPT-6.3 Astra annotation

These 28-choice runs predate the [direct 25-label benchmark](../direct25). All figure and table references below describe the earlier display.

On 23 December 2026, GPT-6.3 Astra annotated 1,128 clusters twice, once with means for all 47 markers and once with those means and positive fractions. Leiden, FlowSOM, SpatialSort and PIXIE contributed 300, 299, 229 and 300 clusters. The other three models retained their earlier predictions.

The [request log](requests.csv) links 34 attempts to the [archived messages](../../../../data/frozen/reviewer47_results_20261111/request_bodies) and their [cluster identifiers](../../../../data/frozen/annotation47_results_20261111/accepted_requests.json). All 32 system and user message pairs matched the stored hashes. The prompts offered 28 labels, including Noise. Native OpenAI Responses Batch used `gpt-6.3-astra`, maximum reasoning, JSON object output and no tools. Seed, temperature and top-p were omitted. Output limits were 68,000 tokens except for the two four-cluster SpatialSort groups. Both reached their initial 14,000-token limit and completed on retry with a 60,000-token limit. Each group contributes one [accepted final answer](responses.json). The two attempts per incomplete group are not independent replicates.

The [offline reader](../../../../scripts/b004_astra63.py) validates the answer and prompt joins. Follow the [scoring instructions](../../../hubmap25.md) to reproduce the 25-label results. Within each test region, exclude reference Noise and score retained predictions after mapping. Figure S7 and the all-eligible columns of S8 instead count Noise predictions as disagreements. Figure S2 uses the updated four-model votes on the same calibration and evaluation splits.

| Method | Means (%) | Means with fractions (%) | Change (percentage points) |
|---|---:|---:|---:|
| Leiden | 69.53 | 69.26 | −0.27 |
| FlowSOM | 49.49 | 51.28 | +1.80 |
| SpatialSort | 41.43 | 43.51 | +2.08 |
| PIXIE | 52.38 | 51.44 | −0.94 |

Changes use unrounded scores.

## Selected markers and matched controls

All four inputs in Figure S8C and both prompt controls in Table S5 used GPT-6.3 Astra at maximum reasoning through OpenAI Responses Batch. The [control request log](control_requests.csv) and [accepted answers](control_responses.json) cover 40 requests and 2,856 assignments. All succeeded on the first attempt. The 32 [selected-marker requests](../../../../data/frozen/reviewer47_results_20261111/accepted_requests.json) covered the same 1,128 clusters twice. The eight [matched requests](../../../../data/frozen/astra_prompt_controls_results_20261115/requests.jsonl) covered 300 Leiden clusters twice. The [cluster identifiers](../../../../data/frozen/astra_prompt_controls_results_20261115/requests.json) preserve the order of the matched inputs. The original 28-label dictionary and messages were unchanged. The control requests used output limits of 36,000 tokens for two four-cluster groups, 72,000 for 26 groups and 74,000 for 12 groups. The remaining settings matched the all-marker run.

| Method | Selected names (%) | Selected means (%) | All means (%) | Means and fractions (%) |
|---|---:|---:|---:|---:|
| Leiden | 60.85 | 68.54 | 69.53 | 69.26 |
| PIXIE | 50.04 | 53.08 | 52.38 | 51.44 |
| SpatialSort | 38.71 | 43.77 | 41.43 | 43.51 |
| FlowSOM | 43.74 | 55.69 | 49.49 | 51.28 |

[Table S5](../../../tables/current_manuscript/Table_S5.csv) uses the same blinded Leiden predictions as Figure 3. Among retained cells, including the method name changed agreement from 69.26% to 70.33% (+1.07 percentage points) and changed 10 of 300 mapped labels. Adding neighborhood summaries changed agreement to 69.18% (−0.08 points) and changed 18 labels. The three conditions retained 56,560, 58,053 and 53,685 cells, respectively. [Scores by region](../annotation_fields.csv) and [pooled counts](../annotations.csv) document these differences. These are descriptive comparisons with one accepted prediction set per condition.
