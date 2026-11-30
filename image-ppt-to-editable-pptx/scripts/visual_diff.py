#!/usr/bin/env python3
import argparse
from pathlib import Path
from PIL import Image, ImageChops, ImageEnhance, ImageStat

def main():
    ap = argparse.ArgumentParser(description="Create a visual difference image for two slide renders.")
    ap.add_argument("source")
    ap.add_argument("reconstructed")
    ap.add_argument("--output", default="visual-diff.png")
    args = ap.parse_args()

    a = Image.open(args.source).convert("RGB")
    b = Image.open(args.reconstructed).convert("RGB")
    if b.size != a.size:
        b = b.resize(a.size, Image.LANCZOS)

    diff = ImageChops.difference(a, b)
    stat = ImageStat.Stat(diff)
    mean_abs = sum(stat.mean) / len(stat.mean)
    boosted = ImageEnhance.Contrast(diff).enhance(2.0)
    boosted = ImageEnhance.Brightness(boosted).enhance(2.0)

    out = Path(args.output)
    boosted.save(out)
    print(f"mean_absolute_rgb_difference={mean_abs:.3f}")
    print(out)

if __name__ == "__main__":
    main()
