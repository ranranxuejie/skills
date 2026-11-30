#!/usr/bin/env python3
import argparse
import json
from collections import defaultdict
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

def inches(emu):
    return emu / 914400.0

def get_bbox(shp):
    x = inches(shp.left)
    y = inches(shp.top)
    w = inches(shp.width)
    h = inches(shp.height)
    return (x, y, x + w, y + h, w * h)

def overlap_ratio(sub_box, main_box):
    # Calculate what fraction of sub_box is covered by main_box
    ix1 = max(sub_box[0], main_box[0])
    iy1 = max(sub_box[1], main_box[1])
    ix2 = min(sub_box[2], main_box[2])
    iy2 = min(sub_box[3], main_box[3])
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter_area = iw * ih
    if sub_box[4] <= 0:
        return 0.0
    return inter_area / sub_box[4]

def main():
    ap = argparse.ArgumentParser(description="Basic structural QA for reconstructed PPTX files.")
    ap.add_argument("pptx")
    ap.add_argument("--json", dest="json_path", default=None)
    args = ap.parse_args()

    path = Path(args.pptx)
    prs = Presentation(path)

    width = inches(prs.slide_width)
    height = inches(prs.slide_height)
    ratio = width / height if height else None

    report = {
        "file": str(path),
        "slides": len(prs.slides),
        "width_in": round(width, 4),
        "height_in": round(height, 4),
        "ratio": round(ratio, 4) if ratio else None,
        "is_approx_16_9": abs(ratio - (16/9)) < 0.03 if ratio else False,
        "slide_reports": [],
        "warnings": [],
    }

    # Track text coordinates across slides to detect repeated elements that belong in Slide Master
    text_pos_map = defaultdict(list)

    for idx, slide in enumerate(prs.slides, 1):
        shapes = list(slide.shapes)
        texts = []
        pics = []
        tables = []
        native = 0
        full_slide_images = []

        empty_shapes = [] # (shape_name, bbox)
        text_boxes = []   # (text_str, bbox, shape_name)

        for shp in shapes:
            shp_text = ""
            has_tf = getattr(shp, "has_text_frame", False)
            if has_tf:
                shp_text = shp.text.strip()
                if shp_text:
                    texts.append(shp_text)
                    # Track recurring text position
                    pos_key = (shp_text, round(inches(shp.left), 2), round(inches(shp.top), 2))
                    text_pos_map[pos_key].append(idx)

            if getattr(shp, "has_table", False):
                tables.append(shp.name)

            if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
                pics.append(shp.name)
                x, y, w, h = map(inches, [shp.left, shp.top, shp.width, shp.height])
                if x <= 0.05 and y <= 0.05 and w >= width * 0.97 and h >= height * 0.97:
                    full_slide_images.append(shp.name)
            else:
                native += 1
                if shp.shape_type == MSO_SHAPE_TYPE.TEXT_BOX:
                    if shp_text:
                        text_boxes.append((shp_text, get_bbox(shp), shp.name))
                elif not shp_text and not getattr(shp, "has_table", False):
                    # Empty shape or card container
                    empty_shapes.append((shp.name, get_bbox(shp)))

        # Detect overlay transparent text box anti-pattern
        # When a text box sits directly on top of an empty shape
        for txt, tb_box, tb_name in text_boxes:
            for s_name, s_box in empty_shapes:
                if overlap_ratio(tb_box, s_box) >= 0.75:
                    report["warnings"].append(
                        f"Slide {idx}: possible anti-pattern - textbox '{txt[:30]}' ({tb_name}) "
                        f"heavily overlaps shape '{s_name}'. Add text directly inside the shape text frame instead of overlaying a transparent text box."
                    )
                    break

        sr = {
            "slide": idx,
            "shape_count": len(shapes),
            "text_object_count": len(texts),
            "picture_count": len(pics),
            "table_count": len(tables),
            "native_nonpicture_count": native,
            "full_slide_picture_candidates": full_slide_images,
        }

        if len(shapes) == 1 and full_slide_images:
            report["warnings"].append(
                f"Slide {idx}: appears to contain only one nearly full-slide picture; likely not meaningfully editable."
            )
        if not texts:
            report["warnings"].append(
                f"Slide {idx}: contains no non-empty editable text objects."
            )

        report["slide_reports"].append(sr)

    # Check for recurring text that should be in Slide Master
    if len(prs.slides) > 1:
        for (txt, x, y), slide_list in text_pos_map.items():
            if len(slide_list) >= 2 and len(slide_list) == len(prs.slides):
                report["warnings"].append(
                    f"Master element detected: identical text '{txt[:40]}' repeated at ({x}\", {y}\") on all {len(slide_list)} slides. "
                    f"Consider consolidating into Slide Master / Layout."
                )
            elif len(slide_list) >= 3:
                report["warnings"].append(
                    f"Master element candidate: identical text '{txt[:40]}' repeated at ({x}\", {y}\") across slides {slide_list}. "
                    f"Consider consolidating into Slide Master / Layout."
                )

    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.json_path:
        Path(args.json_path).write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

if __name__ == "__main__":
    main()
