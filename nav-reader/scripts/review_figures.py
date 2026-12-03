"""Build a numbered contact sheet of local images embedded in a reading card."""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from PIL import Image, ImageDraw, ImageFont, ImageOps


def image_paths(card):
    # nav-reader emits inline Markdown images with relative paths.
    reference = re.compile(
        r'!\[(?:\\.|[^\]\\])*\]\(\s*(?:<([^>]+)>|([^\s)]+))'
        r'(?:\s+["\'][^\n]*?["\'])?\s*\)'
    )
    text = card.read_text(encoding="utf-8-sig")
    for match in reference.finditer(text):
        target = unquote(match.group(1) or match.group(2))
        if "://" in target or target.startswith("data:"):
            raise ValueError(f"Expected a local card asset, found {target}")
        yield card.parent / target


def make_sheet(card, output):
    paths = list(image_paths(card))
    if not paths:
        raise ValueError("No inline Markdown images found")
    if output.resolve() in {card.resolve(), *(path.resolve() for path in paths)}:
        raise ValueError("Choose an output path separate from the card and its images")
    columns = min(3, len(paths))
    row_height, column_width = 255, 380
    rows = (len(paths) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * column_width, rows * row_height), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, path in enumerate(paths):
        x = (index % columns) * column_width
        y = (index // columns) * row_height
        print(f"{index + 1:>3}  {path.name}")
        if re.match(r"passage-\d+|(?:eq|formula|equation)[-_]?\d+(?:[-_.]|$)", path.name, re.I):
            print(f"Review image {index + 1}: possible embedded prose or equation", file=sys.stderr)
        with Image.open(path) as source:
            picture = ImageOps.exif_transpose(source).convert("RGBA")
            picture.thumbnail((column_width - 12, row_height - 36), Image.Resampling.LANCZOS)
            sheet.paste(picture, (x + 6, y + 6), picture)
        draw.text((x + 6, y + row_height - 22), str(index + 1), fill="black", font=font)
    sheet.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", type=Path)
    parser.add_argument("output", type=Path, help="Contact sheet to create in the working directory")
    args = parser.parse_args()
    try:
        make_sheet(args.card, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
