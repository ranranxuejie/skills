# Execution Stack

This document defines the local execution stack for the Skill.

## 1. PowerPoint authoring

### Primary: PptxGenJS

Use PptxGenJS for actual PPTX creation.

Typical setup:

```js
import pptxgen from "pptxgenjs";

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "OpenAI";
pptx.subject = "Image-based slide reconstruction";
pptx.title = "Editable reconstructed presentation";
pptx.company = "";
pptx.lang = "zh-CN";
pptx.theme = {
  headFontFace: "Aptos Display",
  bodyFontFace: "Aptos",
  lang: "zh-CN"
};
```

`LAYOUT_WIDE` corresponds to 13.333 × 7.5 inches.

### Defining Slide Masters for recurring elements

Elements appearing across multiple slides (title banners, headers, footers, pagination, common corner logos) must be defined in the Slide Master rather than manually duplicated:

```js
pptx.defineSlideMaster({
  title: "MAIN_LAYOUT",
  background: { color: "F8FAFC" },
  slideNumber: { x: 12.0, y: 7.0, fontFace: "Microsoft YaHei", fontSize: 10, color: "94A3B8" },
  objects: [
    // Header label
    { text: { text: "PROJECT ARCHITECTURE & SPECIFICATION", options: { x: 0.8, y: 0.4, w: 8.0, h: 0.3, fontFace: "Microsoft YaHei", fontSize: 10, color: "64748B", bold: true } } },
    // Footer notice
    { text: { text: "CONFIDENTIAL", options: { x: 0.8, y: 7.0, w: 6.0, h: 0.3, fontFace: "Microsoft YaHei", fontSize: 9, color: "94A3B8" } } },
    // Header divider line
    { line: { x: 0.8, y: 0.75, w: 11.733, h: 0, line: { color: "E2E8F0", width: 1 } } }
  ]
});

// Create slide using master
const slide = pptx.addSlide({ masterName: "MAIN_LAYOUT" });
```

### Shape with direct text (Strict prohibition of overlay text boxes)

When generating cards, rounded rectangles, tags, or containers:

```js
// CORRECT: Single shape with embedded text frame
slide.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
  x: 1.0, y: 1.5, w: 3.5, h: 2.0,
  fill: { color: "FFFFFF" },
  line: { color: "CBD5E1", width: 1 },
  rectRadius: 0.1,
  text: {
    text: "Card Title\nDetailed content placed directly inside the card.",
    options: {
      fontSize: 12,
      color: "334155",
      fontFace: "Microsoft YaHei",
      align: "left",
      valign: "top",
      margin: [10, 10, 10, 10]
    }
  }
});

// PROHIBITED ANTI-PATTERN:
// slide.addShape("roundRect", { x: 1.0, y: 1.5, w: 3.5, h: 2.0, fill: "FFFFFF" });
// slide.addText("Card Title", { x: 1.0, y: 1.5, w: 3.5, h: 2.0 }); // NEVER DO THIS!
```

### Tables
Rebuild tabular data as native PowerPoint tables:

```js
slide.addTable(
  [
    [
      { text: "Category", options: { bold: true, fill: "F1F5F9" } },
      { text: "Specification", options: { bold: true, fill: "F1F5F9" } },
      { text: "Status", options: { bold: true, fill: "F1F5F9" } }
    ],
    [{ text: "Engine" }, { text: "Distributed Async" }, { text: "Verified" }],
    [{ text: "Storage" }, { text: "Multi-region SSD" }, { text: "Active" }]
  ],
  { x: 1.0, y: 4.0, w: 8.0, h: 1.5, fontSize: 11, fontFace: "Microsoft YaHei" }
);
```

### Node module resolution

When the authoring script is an ES module (`.mjs`), prefer `createRequire(import.meta.url)` and `require("pptxgenjs")` rather than a bare ESM import. This is more compatible with runtimes where PptxGenJS is exposed through `NODE_PATH` or a global module location.

### Secondary: python-pptx

Use for:

- inspection;
- validation;
- simple edits;
- object counting;
- dimension checks;
- fallback generation when needed.

In python-pptx, direct shape text is set via:
```python
shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
shape.text_frame.text = "Card Title\nCard body content"
```

Do not use a presentation Skill wrapper.

---

## 2. Image processing & Diagram extraction workflow

Preferred tools:

- Pillow
- ImageMagick

### Direct cropping for complex schematics, line networks, and skeuomorphic visuals

Do NOT try to reassemble complex line compositions, multi-layer architecture diagrams, or realistic illustrations from dozens of vector shapes. Crop them directly from the source image:

```python
from PIL import Image

# Open source slide image
img = Image.open("source/slide-001.png")

# Define crop bounding box in source pixel space (left, top, right, bottom)
# e.g., complex architecture schematic, network diagram, or realistic product
crop_box = (240, 180, 1680, 920)
cropped = img.crop(crop_box)
cropped.save("crops/slide-001-architecture-diagram.png", "PNG")
```

Then in PptxGenJS:
```js
slide.addImage({
  path: "crops/slide-001-architecture-diagram.png",
  x: 1.5,
  y: 1.8,
  w: 10.333,
  h: 4.5
});
```

Typical tasks:

- crop;
- resize;
- mask;
- add/remove transparent padding;
- create local PNG assets;
- compare source/render dimensions.

Keep working assets separate from source files.

---

## 3. Rendering

Recommended pipeline:

```text
PPTX
  ↓ LibreOffice headless
PDF
  ↓ pdftoppm
PNG previews
```

Use `scripts/render_pptx.py`.

---

## 4. Visual comparison

Use:

- model/multimodal inspection for layout, hierarchy, and overall visual quality;
- `scripts/visual_diff.py` for a supporting pixel-difference visualization;
- `scripts/make_contact_sheet.py` to review many slides efficiently.

Numeric differences are supporting evidence only.

---

## 5. Small generated assets

Use an image-generation model only for local assets when it genuinely improves reconstruction.

Appropriate:

- badge;
- medal;
- shield;
- icon;
- small 3D object;
- decorative device;
- isolated illustration.

Avoid generating:

- text-heavy regions;
- exact charts;
- critical data;
- logos unless explicitly authorized and source/reference is clear;
- full slide replacement images when the goal is editability.

---

## 6. Fonts

Prefer installed fonts.

Before relying on a specific font, inspect availability when exact type matters.

If unavailable:

- choose a visually similar substitute;
- preserve size hierarchy and line wrapping.

---

## 7. File organization

Recommended working folder:

```text
work/
├─ source/
├─ crops/
├─ generated-assets/
├─ build/
│  └─ deck.pptx
├─ preview/
└─ compare/
```

Do not overwrite source assets.

---

## 8. Object naming

When the authoring API supports object names, use logical names such as:

- `title`
- `subtitle`
- `hero-image`
- `metric-card-1`
- `chart-main`
- `badge-risk`
- `footer-page-number`

This makes later edits easier.

---

## 9. Iteration discipline

Keep slide construction code deterministic.

Prefer functions/components for repeated patterns:

- cards;
- headings;
- labels;
- icons;
- chart frames;
- footers.

After every meaningful layout change:

1. regenerate PPTX;
2. render;
3. inspect;
4. fix the largest mismatch.
