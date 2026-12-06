"""Add the two approved zoom connectors to each Figure 2D UMAP.

Use figures/current_manuscript/PNG/Figure_2.png from commit
d1f7b5eaa8aa29d5185e3fecad8b412cd56b652a as the input.
"""

import argparse
from hashlib import sha256
from math import hypot
from pathlib import Path

from PIL import Image

SOURCE_SHA256 = "d083dae87f304c81be95245a64814415ed0bc938c468ca766d3f26ab341ae3cd"
INSET_BOTTOM = 830
BOX_TOP = 862
PLOT_SPACING = 268
CORNER_PAIRS = ((144, 135), (245, 161))
CONNECTOR_GRAY = 127

# The outgoing connector covers a few pixels on the edge of the orange
# cluster. Estimate those colors from the neighboring scatter pixels.
CORNER_PATCHES = {
    859: {158: (255, 253, 251), 159: (255, 237, 219), 160: (255, 199, 150)},
    860: {159: (255, 214, 179), 160: (255, 208, 164)},
    861: {159: (255, 216, 180), 160: (255, 207, 166), 161: (255, 203, 154)},
}


def render(source: Path, output: Path) -> None:
    if sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Use the original Figure 2 PNG from the commit in this script's docstring.")

    with Image.open(source) as original:
        image = original.convert("RGB")
    pixels = image.load()
    height = BOX_TOP - INSET_BOTTOM

    for plot in range(5):
        offset = plot * PLOT_SPACING
        for y in range(INSET_BOTTOM + 1, min(CORNER_PATCHES)):
            old_x = round(144 + (161 - 144) * (y - INSET_BOTTOM) / height)
            for x in range(old_x - 2, old_x + 3):
                red, green, blue = pixels[offset + x, y]
                if red == green == blue and red < 255:
                    pixels[offset + x, y] = (255, 255, 255)

        for y, replacements in CORNER_PATCHES.items():
            for x, color in replacements.items():
                pixels[offset + x, y] = color

        for inset_x, box_x in CORNER_PAIRS:
            dx = box_x - inset_x
            length = hypot(dx, height)
            for y in range(INSET_BOTTOM + 1, BOX_TOP + 1):
                for x in range(min(inset_x, box_x) - 2, max(inset_x, box_x) + 3):
                    distance = abs(dx * (y - INSET_BOTTOM) - height * (x - inset_x)) / length
                    opacity = max(0.0, min(1.0, 1.16 - distance))
                    color = pixels[offset + x, y]
                    if opacity == 0.0 or (y == BOX_TOP and max(color) < 155):
                        continue
                    pixels[offset + x, y] = tuple(
                        round(channel * (1 - opacity) + CONNECTOR_GRAY * opacity) for channel in color
                    )

    image.save(output, optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Original Figure 2 PNG")
    parser.add_argument("output", type=Path, help="Updated Figure 2 PNG")
    args = parser.parse_args()
    render(args.source, args.output)


if __name__ == "__main__":
    main()
