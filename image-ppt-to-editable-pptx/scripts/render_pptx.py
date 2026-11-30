#!/usr/bin/env python3
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        raise RuntimeError(
            "Command failed:\n"
            + " ".join(map(str, cmd))
            + "\nSTDOUT:\n" + p.stdout
            + "\nSTDERR:\n" + p.stderr
        )
    return p

def main():
    ap = argparse.ArgumentParser(description="Render PPTX slides to PNG using LibreOffice + pdftoppm.")
    ap.add_argument("pptx")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dpi", type=int, default=160)
    args = ap.parse_args()

    src = Path(args.pptx).resolve()
    if not src.exists():
        raise FileNotFoundError(src)

    out = Path(args.out).resolve() if args.out else src.parent / (src.stem + "_preview")
    out.mkdir(parents=True, exist_ok=True)

    lo = shutil.which("libreoffice") or shutil.which("soffice")
    pdftoppm = shutil.which("pdftoppm")
    if not lo:
        raise RuntimeError("LibreOffice/soffice not found.")
    if not pdftoppm:
        raise RuntimeError("pdftoppm not found.")

    pdf_dir = out / "_pdf"
    pdf_dir.mkdir(exist_ok=True)

    run([lo, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_dir), str(src)])
    pdf = pdf_dir / (src.stem + ".pdf")
    if not pdf.exists():
        candidates = list(pdf_dir.glob("*.pdf"))
        if not candidates:
            raise RuntimeError("LibreOffice did not produce a PDF.")
        pdf = candidates[0]

    prefix = out / "slide"
    run([pdftoppm, "-png", "-r", str(args.dpi), str(pdf), str(prefix)])

    imgs = sorted(out.glob("slide-*.png"))
    if not imgs:
        imgs = sorted(out.glob("slide*.png"))
    print(f"Rendered {len(imgs)} slide(s) to {out}")
    for p in imgs:
        print(p)

if __name__ == "__main__":
    main()
