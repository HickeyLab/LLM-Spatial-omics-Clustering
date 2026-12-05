"""Remove the final legend entry from the pinned Figure S10 artwork."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


BASELINE_COMMIT = "fb17b095c4c14d445fc9415294ddc03849425965"
BASELINE_SHA256 = "89c632d1d090646aa80b6468716cecbf5f26144a318899a5f231a20c7f933bf2"
ENTRY_BOX = (3206, 2966, 3660, 3007)
SIZE = (3900, 4196)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verification", type=Path, required=True)
    args = parser.parse_args()
    if digest(args.baseline) != BASELINE_SHA256:
        parser.error("Baseline PNG does not match the pinned Figure S10.")
    with Image.open(args.baseline) as source:
        assert source.size == SIZE and source.mode == "RGB"
        original = source.copy()
    artwork = original.copy()
    artwork.paste("white", ENTRY_BOX)
    artwork.save(args.output, optimize=True, **original.info)
    with Image.open(args.output) as saved:
        assert saved.size == original.size and saved.mode == original.mode
        assert saved.info == original.info
        assert saved.crop(ENTRY_BOX).getextrema() == ((255, 255),) * 3
        diff = ImageChops.difference(original, saved)
        assert diff.getbbox() == ENTRY_BOX
        diff.paste("black", ENTRY_BOX)
        assert diff.getbbox() is None
    record = {
        "baseline_commit": BASELINE_COMMIT,
        "baseline_sha256": BASELINE_SHA256,
        "candidate_sha256": digest(args.output),
        "dimensions_px": SIZE, "dpi": artwork.info["dpi"],
        "only_affected_rectangle_xyxy": ENTRY_BOX,
        "pixel_identical_outside_rectangle": True,
    }
    args.verification.write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
