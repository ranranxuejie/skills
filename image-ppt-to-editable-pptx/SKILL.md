---
name: image-ppt-to-editable-pptx
description: Self-contained workflow for reconstructing slide screenshots, rendered slide images, AI-generated PPT mockups, image-only presentations, or image-only PDFs into a 16:9 editable PPTX. It directly authors PPTX files, processes/crops images, optionally generates small visual assets, renders previews, compares the result with the source, iterates, and performs final QA. It must not delegate PPT creation to another PPT/PPTX/slides/presentation skill.
---

# Image PPT → Editable PPTX

Reconstruct image-based presentation pages into a **16:9 editable PowerPoint `.pptx`**.

This Skill is an **execution Skill**, not merely a prompt or design guideline. It owns the complete workflow from source inspection through PPTX generation, rendering, comparison, iteration, QA, and delivery.

---

# 0. Self-contained execution rule

## Do not delegate PPT work to another Skill

When this Skill is active:

- **Do not invoke, chain, import, or delegate to any generic PPT, PPTX, slides, presentation, or deck-building Skill.**
- **Do not require another presentation Skill to create, edit, render, inspect, or export the deck.**
- Use the available runtime tools, code execution environment, image tools, and the procedures in this Skill directly.
- An image-generation or multimodal-image tool may be used as an **optional asset generator**, because it creates local visual assets rather than taking over PowerPoint authoring.
- If the user explicitly requests a specific external presentation system, follow the user's request; otherwise this Skill remains self-contained.

This Skill should be sufficient by itself to execute the full task.

---

# 1. Goal and priority order

The target is **not pixel-perfect tracing**.

The target is a deck that:

- looks strongly like the source;
- preserves the source information structure and visual hierarchy;
- keeps primary content editable;
- avoids needless reconstruction complexity;
- corrects obvious AI-generated defects rather than copying them.

Use this priority order:

1. **Overall visual fidelity and information hierarchy**
2. **Editability of primary text, data, labels, charts, and simple graphics**
3. **Reasonable slide structure and maintainability**
4. **Fine-detail similarity**

Use the guiding rule:

> Reconstruct the design intent, not every accidental pixel.

---

# 2. Required outputs

Unless the user requests otherwise, produce:

1. **Editable 16:9 `.pptx`**
2. **Rendered preview images** for all slides
3. **A short reconstruction note** that distinguishes:
   - native editable objects;
   - image assets;
   - simplified/repaired regions;
   - visual approximations, especially approximate chart data.
4. When helpful, a **source-vs-reconstruction contact sheet** or comparison images.

The PPTX is the primary deliverable.

---

# 3. Supported source types

The source may be:

- slide screenshots;
- exported PNG/JPEG pages;
- AI-generated slide mockups;
- image-only PPT/PPTX;
- image-only PDF;
- a mixed deck containing both editable and rasterized content;
- source images plus separate logos/photos/assets.

Preserve source page order whenever it is known.

Default slide size:

- **16:9 widescreen**
- 13.333 × 7.5 inches

Use another ratio only when the user explicitly requests it.

---

# 4. Execution stack

This Skill should directly use a practical local stack rather than another PPT Skill.

## Preferred authoring engine

Use **PptxGenJS** as the default PPTX authoring engine when available.

It is suitable for:

- text boxes;
- shapes;
- lines;
- images;
- tables;
- charts;
- groups/compositions;
- precise slide positioning;
- PowerPoint-native editable objects.

Use **python-pptx** as a fallback or for inspection/validation tasks.

Do not depend on a presentation Skill wrapper.

## Image processing

Use:

- Python + Pillow;
- ImageMagick if available;
- direct cropping/resizing from source images.

Use multimodal/image-generation capability only when it improves local visual assets such as:

- badges;
- medals;
- shields;
- small 3D icons;
- equipment icons;
- decorative symbols;
- a local illustration region that cannot be cleanly extracted.

## Rendering

Preferred render pipeline:

1. PPTX → PDF using **LibreOffice headless**
2. PDF → PNG using **pdftoppm**
3. Compare PNG previews with the source references.

The included script `scripts/render_pptx.py` implements this pipeline.

## Visual comparison

Use both:

- human/multimodal visual comparison;
- optional numeric image-difference checks as supporting evidence.

Do not optimize blindly for pixel metrics. Approximate design reconstruction may be correct even when exact pixels differ.

## Text recognition

Use multimodal visual reading first.

Use OCR only if visual reading is insufficient and the text is important enough to justify OCR. Do not run repeated OCR passes on every slide by default.

---

# 5. Source normalization

Before rebuilding:

1. Put source slide images in stable page order.
2. Normalize filenames, for example:
   - `slide-001.png`
   - `slide-002.png`
3. Record source dimensions.
4. If source is PDF:
   - render pages to images;
   - do not rely only on extracted text for layout.
5. If source is image-only PPTX:
   - render the original deck to page images for visual reference;
   - optionally inspect/extract embedded media if useful.
6. Keep original assets untouched and create working copies for crops.

---

# 6. Analyze slides and identify masters before authoring

## Deck-level analysis: Template & Master elements (母版沉淀分析)

Before creating individual slides, scan the whole deck to identify elements that appear identically or repeat across pages:
- **Title zone & style**: uniform title x/y coordinates, title bar, accent lines, category tags;
- **Headers & Footers**: uniform header text, project names, department labels, footer disclaimers;
- **Slide numbers**: page numbers, total pages, pagination placeholders;
- **Master background & frame**: repeating background gradients, grid lines, brand logos, corner marks, decorative margins.

> [!IMPORTANT]
> **Golden Master Rule (母版复用规则)**:
> If an element appears across all slides or repeats across a family of slides, **DO NOT add it repetitively onto individual slides**. It MUST be defined in the Slide Master / Layout (`pptx.defineSlideMaster` in PptxGenJS or layout templates in python-pptx). Individual slides only instantiate the master and host slide-specific content.

## Slide-level analysis
For every slide, identify:

- title;
- subtitle;
- body text;
- captions;
- labels;
- key numbers;
- charts/tables;
- photographs;
- illustrations;
- cards/panels;
- main alignment system;
- foreground/background layers;
- page margins;
- whitespace;
- dominant palette;
- major decorative motifs;
- possible AI-generated artifacts.

Also identify the intended reading order.

Interpret the **design logic**, not just the pixels.

---

# 7. Classify visible elements

Use four reconstruction classes.

## Class A — Native editable objects

Rebuild these as native PowerPoint objects whenever practical:

- title (slide-specific title text);
- subtitle;
- body copy;
- captions;
- labels;
- key numbers;
- **Simple shapes containing text (简单含字形状)**:
  - ONLY simple shapes enclosing text (such as rounded rectangle info cards, container boxes, pill/capsule tags, button-style labels, circular metric indicators) should have their text extracted and converted into PowerPoint native shapes.
  - **MANDATORY RULE**: NEVER create an empty shape and then superimpose a floating transparent text box on top of it. Always place the text directly inside the shape itself.
- **Tables (表格)**:
  - Normal text extraction and layout into native editable PowerPoint tables (`slide.addTable` / `prs.shapes.add_table`). Maintain cell text, column widths, and header rows editable.
- Simple divider lines, arrows, and basic geometric markers.

Primary text must be real editable text.

## Class B — Prefer native, but appearance wins

Examples:

- charts;
- dashboards;
- information graphics;
- moderately complex flow diagrams;
- translucent panels;
- layered cards;
- gradient components;
- combinations of shapes.

Use native PowerPoint objects if visual quality remains strong.

If full reconstruction would make the slide visibly worse, use:

**visual body as image + editable title/labels/numbers/legend/annotations.**

## Class C — Image assets (Clean Crops from Source / 原图截取原则)

The following complex visuals **MUST be directly cropped from the original source image** and placed back into the editable PPT as image elements. DO NOT attempt to reconstruct them out of dozens/hundreds of fragile vector shapes/lines:

- **Complex line-based compositions (比较复杂的线条组成)**:
  - intricate line networks, topology diagrams, multi-branch circuit/pipeline diagrams, complex relational graphs, flow webs.
- **Diagrams formed by text and shapes (用文字和形状形成的复杂示意图)**:
  - comprehensive architecture diagrams, multi-layer technical frameworks, complex flowchart systems, intricate pipeline schematics.
- **Realistic / skeuomorphic illustrations (采用实物风格绘制的示意图)**:
  - 3D rendered hardware, physical devices, realistic product illustrations, skeuomorphic scene graphics.
- **Photographs and textures**:
  - people, buildings, vehicles, equipment photos, texture fields, complex atmospheric lighting, elaborate AI-generated artwork.

Prefer source assets or clean crops.

Do not force these into dozens of crude shapes.

## Class D — Simplify, repair, or omit

Examples:

- AI gibberish;
- meaningless micro-text;
- tiny random particles;
- malformed pseudo-icons;
- accidental duplicates;
- visual noise;
- impossible structures;
- detail invisible at normal presentation scale.

Reconstruct the **function** of these details, not their exact form.

---

# 8. Coordinate system and layout reconstruction

Use the 16:9 slide as the master coordinate space.

Recommended slide dimensions:

- width: `13.333 in`
- height: `7.5 in`

When mapping source pixels to slide coordinates:

- `x_in = source_x / source_width * 13.333`
- `y_in = source_y / source_height * 7.5`
- `w_in = source_w / source_width * 13.333`
- `h_in = source_h / source_height * 7.5`

Use this as an initial estimate, then visually refine.

Do not assume that every AI-generated element is geometrically consistent. If measured geometry conflicts with a clean layout, prefer the cleaner logical layout unless the discrepancy is visually important.

---

# 9. Build large structure before detail

Author presentations in this structured order:

0. **Slide Master setup**: define repeating elements (uniform title zones, headers, footers, slide numbers, common brand logos/accents) in the Master Layout;
1. **Slide canvas & Master layout assignment**: create slides bound to the appropriate master;
2. **Slide-specific background & major content zones**;
3. **Hero images & cropped complex diagrams**: place cropped schematics, complex line diagrams, or realistic illustrations;
4. **Slide title block**: populate slide-specific title and subtitle;
5. **Cards and containers with embedded text**: add shapes directly containing text (never overlaying transparent text boxes);
6. **Native tables and data charts**: populate editable tables and charts;
7. **Primary body text**: readable, structured editable copy;
8. **Small labels, numbers, and annotations**;
9. **Final alignment and margin polish**.

Do not spend excessive effort on tiny decoration while the large-scale composition is still wrong.

---

# 10. Text and shape-text reconstruction

Rebuild readable primary text as editable text boxes.

Try to match:

- approximate font family;
- font size;
- font weight;
- color;
- line spacing;
- paragraph spacing;
- alignment;
- text-box dimensions;
- wrapping;
- text-to-object spacing.

If the exact font is unavailable:

- choose the closest practical installed font;
- preserve hierarchy before typography identity.

## Shape text rule: Direct text inside shapes (严禁叠加透明文本框)

When an element is a card, rounded rectangle, container box, button, or tag containing text:

> [!CAUTION]
> **Anti-Pattern Prohibition**:
> **NEVER** add an empty shape and then float a separate transparent text box on top of it.
>
> **ALWAYS** configure text directly inside the shape itself:
> - In **PptxGenJS**: use `slide.addShape(shapeType, { text: { text: "...", options: { ... } }, ... })`.
> - In **python-pptx**: use `shape.text_frame` directly (`shape.text_frame.text = "..."`).

### Why overlaying transparent text boxes is strictly banned:
1. **Broken Alignment & Centering**: PowerPoint provides native vertical (`valign`) and horizontal (`align`) text centering inside shapes. Overlaid text boxes frequently drift out of alignment when edited.
2. **Editability Nightmare**: When a user clicks or drags the card in PowerPoint, they accidentally move only the transparent text box or only the shape, desynchronizing the layout.
3. **Padding Inconsistencies**: Native shapes have built-in margins (`margin: [top, right, bottom, left]`); separate text boxes introduce double-offset errors.
4. **Selection Pollution**: It doubles the object count in PowerPoint's Selection Pane, making slide maintenance frustrating.

## Tables (表格)
- Reconstruct tabular data as native PowerPoint tables (`slide.addTable` in PptxGenJS, `slide.shapes.add_table` in python-pptx).
- Populate table cells with clean text, set explicit column widths and row heights, and style header rows consistently.

## AI-generated text artifacts

If the source contains:

- garbled characters;
- fake English;
- meaningless small print;
- image-generation typos;
- repeated nonsense strings,

then:

- restore intended wording only when it can be inferred confidently;
- otherwise remove/simplify nonessential decorative text;
- never invent substantive claims, numbers, names, or conclusions.

---

# 11. Background reconstruction

Backgrounds should usually be **simpler than highly detailed AI-generated source backgrounds**.

Preserve:

- dominant color;
- brightness distribution;
- major gradient direction;
- large geometry;
- major glow/light zones;
- overall atmosphere.

Simplify or omit:

- random particles;
- tiny meaningless lines;
- texture noise;
- many micro-decorations;
- tiny differences among almost identical colors.

Example:

A dense dark-blue technology background can usually be rebuilt using:

- one dark base or gradient;
- a few translucent geometric layers;
- one or two glow regions;
- a small number of meaningful lines or accents.

Do not create hundreds of shapes solely to reproduce background noise.

---

# 12. Small badges, icons, and decorative assets

For small complex assets such as:

- badges;
- medals;
- shields;
- metallic symbols;
- small 3D icons;
- equipment icons;
- small decorative illustrations;

choose the best of:

1. clean source crop;
2. simple native shape reconstruction;
3. generated local image asset using an available image-generation tool.

Generated assets should:

- match the slide visual language;
- preserve the intended semantic category;
- avoid unnecessary text;
- avoid new claims or branding;
- use transparency when useful;
- remain subordinate to the main content.

Do not regenerate major slide visuals merely because generation is available when the source crop is already adequate.

---

# 13. Photos and complex visuals

Use this order:

1. original source asset;
2. clean crop from the source slide;
3. generated stylistically similar replacement;
4. simplified reconstruction.

Preserve when visually important:

- aspect ratio;
- crop logic;
- mask shape;
- corner radius;
- border;
- shadow;
- transparency;
- layer order.

Avoid a large crop that still includes old rasterized text underneath newly reconstructed text.

---

# 14. Charts and quantitative graphics

## Exact data recoverable

When data can be recovered reliably:

- use native PowerPoint charts where practical;
- keep data editable;
- keep labels editable;
- keep titles/legend editable;
- approximately match palette, line width, marker style, axes, spacing.

## Exact data not recoverable

Do not fabricate false precision.

Choose:

- visual-proportion approximation; or
- chart body as image + editable labels/numbers/title.

In the final note, mark such content as:

**“visual approximation; original exact data was not recoverable.”**

For decorative mini-charts, a local image may be preferable to an overbuilt native chart.

---

# 15. Color and effect policy

Match the **design system**, not every sampled pixel.

Preserve relationships among:

- background;
- primary color;
- accent color;
- text;
- highlights;
- muted elements.

If AI generation produced many almost-identical colors, normalize them into a smaller coherent palette.

Approximate rather than obsessively reproduce:

- shadow blur;
- glow radius;
- transparency;
- corner radius;
- outline width;
- gradient stops.

The deck should look right at normal presentation scale.

---

# 16. AI-source repair policy

Repair obvious image-generation mistakes where appropriate.

Typical issues:

- malformed people/hands;
- impossible equipment geometry;
- perspective errors;
- broken icons;
- pseudo-logos;
- fake micro-text;
- incorrect connecting lines;
- logically inconsistent charts;
- duplicate objects;
- arbitrary decoration.

Do not change substantive information unless the intended correction is clear.

When content is ambiguous:

- preserve the visible high-level meaning;
- avoid inventing specifics.

---

# 17. PPTX authoring rules

## Use real editable objects

Whenever an element is intended to be editable, use actual:

- PowerPoint text;
- PowerPoint shapes;
- PowerPoint lines;
- PowerPoint tables;
- PowerPoint charts.

Do not rasterize these after creating them.

## Slide Master deduplication rule (全局重复零件沉淀至母版)

Any visual element that appears across all slides or repeats across multiple slides must be moved into the **Slide Master / Layout**:

- **Fixed Title Zones**: Title position, font, size, header underline, category tags;
- **Fixed Headers & Footers**: Corporate headers, document tags, disclaimers, copyright lines;
- **Slide Numbers**: Page numbering (`slideNumber`), total pages;
- **Recurring Frames / Backgrounds**: Standard background grids, brand logos, corner brackets.

**Implementation**:
- In **PptxGenJS**: Use `pptx.defineSlideMaster({ title: "MASTER_SLIDE", ... })` and pass common objects and `slideNumber`. Individual slides simply reference `{ masterName: "MASTER_SLIDE" }`.
- In **python-pptx**: Configure master slide layouts or base template layouts.

> [!IMPORTANT]
> If a header, footer, page number, or title frame repeats across slides, **NEVER add it manually to each slide**.

## Direct text inside shapes (禁止在形状上叠加透明文本框)

- Shapes like rounded rectangles, cards, chips, and badges that contain text must hold the text inside their own text properties.
- **NEVER** insert a rectangle and then add a second transparent text box on top of it.
- **In PptxGenJS**:
  ```js
  slide.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
    x: 1.0, y: 2.0, w: 3.5, h: 1.8,
    fill: { color: "FFFFFF" },
    line: { color: "E2E8F0", width: 1 },
    rectRadius: 0.1,
    text: {
      text: "Card Title\nCard descriptive body copy",
      options: { fontSize: 13, color: "1E293B", align: "left", valign: "top", margin: [10, 10, 10, 10] }
    }
  });
  ```
- **In python-pptx**:
  ```python
  shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
  shape.text_frame.text = "Card Title\nCard descriptive body copy"
  ```

## Diagram & illustration extraction principle (复杂图表/示意图/实物插图截取原则)

- **Complex line structures** (interconnected networks, topology graphs, multi-branch pipelines):
  Crop directly from original slide image (`crops/diagram-xxx.png`) and place as a picture.
- **Schematics of text and shapes** (system architecture diagrams, workflow panoramas, multi-layer frameworks):
  Crop directly from original slide image and place as a picture.
- **Realistic / skeuomorphic illustrations** (3D hardware, physical equipment, realistic product graphics):
  Crop directly from original slide image and place as a picture.
- **Only simple shapes with text** (cards, standard boxes, pill tags):
  Extract text and convert to native editable shapes with direct text.
- **Tables**:
  Extract text normally and reconstruct as native editable PowerPoint tables.

## Avoid needless fragmentation

Do not turn a simple card into 20 micro-objects if 3–5 objects can represent it.

Prefer:

- logical grouping;
- stable z-order;
- consistent margins;
- repeated component patterns.

## Full-slide screenshot prohibition

Do not use the source page as the complete slide background and claim the slide is reconstructed.

A full-page source image may be used **temporarily for alignment during reconstruction**, but it must be removed or hidden before final delivery unless the user explicitly requests a reference layer.

---

# 18. Render-and-compare loop

After completing an initial slide/deck pass:

1. save PPTX;
2. render PPTX to slide PNGs;
3. compare each render with its source image;
4. identify the largest visual mismatches;
5. edit the PPTX;
6. render again;
7. repeat until remaining differences are low-impact.

Use the included:

- `scripts/render_pptx.py`
- `scripts/make_contact_sheet.py`
- `scripts/visual_diff.py`
- `scripts/check_pptx.py`

when useful.

---

# 19. Comparison priority

Evaluate mismatches in this order:

1. overall composition;
2. major object proportions;
3. hero-image crop and placement;
4. title location/scale;
5. large cards/panels;
6. primary text wrapping;
7. whitespace;
8. dominant colors;
9. z-order/layering;
10. important decorative motifs;
11. micro-details.

Do not use pixel similarity as the sole quality criterion.

Ask:

> Does this still read as the same designed slide?

---

# 20. Iteration stopping rule

Stop refining micro-details when:

- major composition is correct;
- information hierarchy is correct;
- primary text is editable and readable;
- important visuals are visually close;
- remaining mismatch is mostly minor decoration or sub-pixel styling;
- further reconstruction would add large complexity for little visible gain.

---

# 21. Quality acceptance criteria

A finished deck should satisfy all categories below.

## First glance

- composition strongly resembles the source;
- color language is recognizable;
- major hierarchy is preserved;
- the deck does not look like a generic redesign.

## Normal viewing scale

- text is readable;
- spacing feels intentional;
- major images and shapes are correctly proportioned;
- important information appears where expected;
- visual quality is presentation-ready.

## Editing

- titles are editable;
- body text is editable;
- key numbers are editable;
- major labels are editable;
- simple graphics are editable;
- simple tables/charts are editable when practical;
- image-only regions are limited to justified complex visuals;
- the deck is not cluttered with unnecessary micro-objects.

---

# 22. Hard prohibitions

Do not:

1. invoke another PPT/PPTX/slides/presentation Skill;
2. require another Skill to render or validate the PPTX;
3. use the whole source page as the sole final background;
4. claim screenshot-only pages are editable;
5. force every complex visual into PowerPoint shapes;
6. sacrifice visual quality simply to maximize editability;
7. faithfully reproduce obvious AI-generation defects;
8. invent exact chart values;
9. leave old rasterized text under recreated editable text;
10. introduce unrelated icons, claims, branding, or visual concepts;
11. reproduce meaningless background noise as hundreds of shapes;
12. substantially redesign the information hierarchy unless asked;
13. duplicate recurring headers, footers, page numbers, or fixed titles slide-by-slide instead of defining them in the Slide Master (母版);
14. add an empty shape and then overlay a separate transparent text box on top of it instead of setting text directly inside the shape;
15. attempt to deconstruct complex line diagrams, text+shape schematics, or skeuomorphic/realistic illustrations into dozens of fragile shapes instead of directly cropping the original image.

---

# 23. Graceful degradation

When exact reconstruction is impossible:

- preserve the element's function;
- preserve approximate footprint;
- preserve dominant visual character;
- use a local image asset when appropriate;
- keep adjacent primary text editable;
- prefer a clean approximation over a broken “exact” recreation.

When font matching is impossible:

- substitute a close available font;
- preserve hierarchy and fit.

When image generation is unavailable:

- use source crops;
- use simple vectors;
- use neutral simplified local assets.

When exact chart data is unavailable:

- use visual approximation and disclose it.

When a source detail is unreadable and nonessential:

- simplify it rather than hallucinating.

---

# 24. Final QA procedure

Before delivery:

1. run `scripts/check_pptx.py`;
2. verify that recurring elements (title positions, headers, footers, page numbers) are consolidated into the Slide Master rather than duplicated on each slide;
3. verify that shapes containing text do not have floating transparent text boxes overlaid on top;
4. verify that complex line diagrams, schematics, and realistic illustrations are cleanly cropped and placed as picture assets rather than messy shape fragments;
5. render all slides using `scripts/render_pptx.py`;
6. inspect all rendered pages;
7. create a contact sheet if multiple slides exist;
8. verify no accidental overflow/cropping;
9. verify slide dimensions;
10. verify editable-object presence;
11. verify no page is simply one full-slide screenshot;
12. verify source text is not duplicated underneath editable text;
13. verify visual approximation notes are accurate.

If QA reveals a major visual mismatch, revise before delivery.

---

# 25. Final reconstruction note template

Use a short summary such as:

### Native editable objects
- titles, subtitles, body text;
- key numbers and labels;
- simple cards, lines, shapes;
- table/chart objects where data was recoverable.

### Image assets
- photos;
- complex illustrations;
- source crops;
- generated badges/icons;
- complex visual regions.

### Simplified/repaired regions
- AI-generated background noise;
- malformed small decorative details;
- gibberish micro-text;
- structurally inconsistent elements.

### Visual approximations
- identify any chart/diagram whose exact original data or geometry could not be recovered.

---

# 26. Final decision rule

A successful reconstruction should:

- **look like the source design from a distance;**
- **retain the same information structure at normal viewing scale;**
- **keep the content users are likely to change editable;**
- **avoid unnecessary complexity when opened in PowerPoint;**
- **complete the entire workflow without delegating PPT work to another presentation Skill.**
