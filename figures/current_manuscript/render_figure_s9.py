"""Draw Figure S9 from the 64 paired HuBMAP regional agreement differences."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from hubmap_plot import HERE, canvas, heatmap, panel, save

SITES = ["Duodenum", "Proximal jejunum", "Mid-jejunum", "Ileum", "Ascending colon",
         "Transverse colon", "Descending colon", "Sigmoid colon"]
DONORS = ["B004", "B005", "B006", "B008", "B009", "B010", "B011", "B012"]
SOURCE = HERE.parents[1] / "docs/hubmap25/Figure_S9.csv"


def draw(scores):
    expected = pd.MultiIndex.from_product([SITES, DONORS])
    rows = scores.set_index(["site", "donor"])
    if not rows.index.is_unique or not rows.index.sort_values().equals(expected.sort_values()):
        raise ValueError("Expected one measurement per donor and anatomical site")
    # Retain the original panel positions and colorbar spacing at 440 dpi.
    fig = canvas(9 * 440 * 1452 / 3900)
    for letter, left, x, column, first, second in [
        ("A", .008, .157, "mapping_pp", "mapped28", "native28"),
        ("B", .504, .581, "prompt_pp", "primary", "mapped28"),
    ]:
        if not np.allclose(rows[column], rows[first] - rows[second], rtol=0, atol=1e-9):
            raise ValueError(f"Inconsistent regional differences in {column}")
        table = rows[column].unstack("donor").loc[SITES, DONORS]
        table["Mean"] = table.mean(axis=1)
        panel(fig, left, .024, letter)
        heatmap(fig, (x, .142109, .406, .635), table, 40,
                "Difference in reference agreement (percentage points)", "+.1f",
                minimum=-40, gap=.035, size=6, show_rows=letter == "A",
                column_pad=3.05, bar_pad=2.05, label_pad=2.077)
    return fig


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    save(draw(pd.read_csv(args.scores)), args.output)
