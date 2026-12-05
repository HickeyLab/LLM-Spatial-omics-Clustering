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

[Manifest](manifest.json) records each file checksum and the source manuscript export hash.

## Original notes

### S8a, S8b, S8c, S8d

Means are transformed and standardized cluster-level marker-expression means. Positive fractions are the per-marker proportions of cells with positive processed expression. Reference agreement and fixed-23-label macro-F1 give equal weight to the two B004 test fields. All conditions use the same 62,369 eligible cells and one accepted annotation per cluster.

### S12a, S12b, S12c, S12d

The shared-23 evaluation uses the frozen disjoint field and cluster split and gives the two test fields equal weight. Raw agreement divides matching projected votes by four. Assignments outside the shared vocabulary receive zero raw support and remain errors. Lower Brier score, log loss, and expected calibration error (ECE) indicate better performance.
