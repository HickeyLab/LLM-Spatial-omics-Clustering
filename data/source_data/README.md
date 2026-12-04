# Source Data

These CSVs preserve the displayed labels, values, precision and units from the saved manuscript tables. Former table numbers identify the source records. The original table notes are reproduced below.

| Former table | Saved title | Data rows |
| --- | --- | ---: |
| [S8a](Table_S8a.csv) | GPT-6 ASTRA MARKER-REPRESENTATION COMPARISON | 16 |
| [S8b](Table_S8b.csv) | CLAUDE OPUS 5.5 MARKER-REPRESENTATION COMPARISON | 16 |
| [S8c](Table_S8c.csv) | GEMINI 4 ARGON MARKER-REPRESENTATION COMPARISON | 16 |
| [S8d](Table_S8d.csv) | DEEPSEEK V4.1 FLASH 1017 MARKER-REPRESENTATION COMPARISON | 16 |
| [S12a](Table_S12a.csv) | GPT-6 ASTRA CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |
| [S12b](Table_S12b.csv) | CLAUDE OPUS 5.5 CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |
| [S12c](Table_S12c.csv) | GEMINI 4 ARGON CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |
| [S12d](Table_S12d.csv) | DEEPSEEK V4.1 FLASH 1017 CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |
| [S13a](Table_S13a.csv) | B005 DONOR ANNOTATION | 16 |
| [S13b](Table_S13b.csv) | B006 DONOR ANNOTATION | 16 |
| [S15a](Table_S15a.csv) | B005 SHARED-23 PREDICTION VOCABULARY COVERAGE | 16 |
| [S15b](Table_S15b.csv) | B006 SHARED-23 PREDICTION VOCABULARY COVERAGE | 16 |
| [S18](Table_S18.csv) | HISTORICAL B005 AND B006 ANNOTATION ON SHARED 23 LABELS | 32 |

[Manifest](manifest.json) records each file checksum and the source manuscript export hash.

## Original notes

### S8a, S8b, S8c, S8d

Means are transformed and standardized cluster-level marker-expression means. Positive fractions are the per-marker proportions of cells with positive processed expression. Reference agreement and fixed-23-label macro-F1 give equal weight to the two B004 test fields. All conditions use the same 62,369 eligible cells and one accepted annotation per cluster.

### S12a, S12b, S12c, S12d

The shared-23 evaluation uses the frozen disjoint field and cluster split and gives the two test fields equal weight. Raw agreement divides matching projected votes by four. Assignments outside the shared vocabulary receive zero raw support and remain errors. Lower Brier score, log loss, and expected calibration error (ECE) indicate better performance.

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
