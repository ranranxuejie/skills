#!/usr/bin/env python3
import argparse
import math
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw

def main():
    ap = argparse.ArgumentParser(description="Create a contact sheet from slide previews.")
    ap.add_argument("input_dir")
    ap.add_argument("--output", default="contact-sheet.png")
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--thumb-width", type=int, default=480)
    args = ap.parse_args()

    indir = Path(args.input_dir)
    files = sorted([p for p in indir.iterdir() if p.suffix.lower() in {".png",".jpg",".jpeg",".webp"}])
    if not files:
        raise RuntimeError("No images found.")

    thumbs = []
    for i, p in enumerate(files, 1):
        im = Image.open(p).convert("RGB")
        ratio = args.thumb_width / im.width
        th = int(im.height * ratio)
        im = im.resize((args.thumb_width, th), Image.LANCZOS)
        canvas = Image.new("RGB", (args.thumb_width + 20, th + 45), "white")
        canvas.paste(im, (10, 10))
        d = ImageDraw.Draw(canvas)
        d.text((10, th + 16), f"{i}. {p.name}", fill="black")
        thumbs.append(canvas)

    cols = max(1, args.cols)
    rows = math.ceil(len(thumbs) / cols)
    cell_w = max(x.width for x in thumbs)
    cell_h = max(x.height for x in thumbs)
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "#dddddd")
    for idx, im in enumerate(thumbs):
        x = (idx % cols) * cell_w
        y = (idx // cols) * cell_h
        sheet.paste(im, (x, y))

    out = Path(args.output)
    if not out.is_absolute():
        out = indir / out
    sheet.save(out)
    print(out)

if __name__ == "__main__":
    main()
