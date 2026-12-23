"""Draw Figure S9 from the 64 paired HuBMAP regional agreement differences."""

import argparse
from pathlib import Path

from hubmap_plot import HERE

SITES = [
    "Duodenum",
    "Proximal jejunum",
    "Mid-jejunum",
    "Ileum",
    "Ascending colon",
    "Transverse colon",
    "Descending colon",
    "Sigmoid colon",
]
DONORS = ["B004", "B005", "B006", "B008", "B009", "B010", "B011", "B012"]
SOURCE = HERE.parents[1] / "docs/hubmap25/Figure_S9.csv"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    from supplement_charts import s9

    s9(args.output, args.scores)
