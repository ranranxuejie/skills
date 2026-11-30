# Reconstruction Quality Checklist

Use this checklist before delivery.

## A. Self-contained execution

- [ ] No generic PPT/PPTX/slides/presentation Skill was invoked.
- [ ] PPTX was authored directly by this Skill's runtime workflow.
- [ ] Rendering and QA were performed directly, not delegated to another presentation Skill.

## B. Canvas, slide master, and layout integrity

- [ ] Slide ratio is 16:9 unless otherwise requested.
- [ ] All pages use the same slide size.
- [ ] Global recurring elements (title positions, fixed headers/footers, slide numbers, brand logos, corner marks) are consolidated into the Slide Master (`defineSlideMaster`), NOT duplicated manually on individual slides.
- [ ] No important object unintentionally falls outside the slide.
- [ ] No unexpected placeholder remains.
- [ ] Deck opens successfully.

## C. Visual fidelity

- [ ] Major composition resembles the source.
- [ ] Primary image/visual size is approximately correct.
- [ ] Title block occupies a similar region.
- [ ] Major cards/panels retain relative proportions.
- [ ] Whitespace feels comparable.
- [ ] Color hierarchy matches the source.
- [ ] Layer order is correct.
- [ ] Design character is preserved.

## D. Editability & Shape text standards

- [ ] Main title is editable.
- [ ] Subtitle is editable when present.
- [ ] Body copy is editable.
- [ ] Key numbers are editable.
- [ ] Primary labels are editable.
- [ ] Simple shapes containing text (cards, tags, rounded rects) are native PowerPoint shapes.
- [ ] **NO OVERLAY TEXT BOXES**: Text inside shapes is added directly into the shape's text frame; no transparent text boxes are floating on top of shapes.
- [ ] Simple tables are native PowerPoint tables with editable cells and headers.
- [ ] Charts are native when exact data is recoverable.
- [ ] Image-only regions are limited to justified complex visuals.

## E. Image handling & diagram crop principles

- [ ] No complete source slide screenshot is used as the sole final solution.
- [ ] **Complex line compositions** (networks, topologies, pipelines) are directly cropped from source rather than fragmented into vector lines.
- [ ] **Schematics with text & shapes** (system architectures, comprehensive workflows) are directly cropped from source rather than rebuilt as fragile micro-shapes.
- [ ] **Realistic / skeuomorphic illustrations** (3D hardware, realistic devices) are cleanly cropped from source.
- [ ] Cropped source images do not unnecessarily contain recreated text.
- [ ] Image crops match the intended source composition.
- [ ] Generated badges/icons fit the source style.
- [ ] Generated visual assets contain no accidental text.
- [ ] Transparency is used where beneficial.

## F. Text quality

- [ ] No obvious OCR/reading errors remain.
- [ ] No meaningless AI gibberish was copied unnecessarily.
- [ ] Line wrapping is reasonable.
- [ ] Font substitution preserves hierarchy.
- [ ] Text does not collide with nearby objects.
- [ ] Old raster text is not duplicated under new editable text.

## G. Background complexity

- [ ] Background preserves source mood.
- [ ] Nonessential visual noise is simplified.
- [ ] Background is not built from excessive unnecessary objects.
- [ ] Important large gradients/light regions are retained.

## H. Charts and data

- [ ] Exact data is only claimed when recoverable.
- [ ] Approximate data is clearly identified.
- [ ] Chart labels remain readable.
- [ ] Styling resembles the source.

## I. AI-source repair

- [ ] Obvious malformed details were not blindly reproduced.
- [ ] Fake micro-text was simplified or removed.
- [ ] Substantive information was not invented.
- [ ] Ambiguous content was handled conservatively.

## J. Render comparison

- [ ] Every reconstructed slide was rendered.
- [ ] Every render was visually compared with its source.
- [ ] Major layout mismatches were corrected.
- [ ] Major typography mismatches were corrected.
- [ ] Major image crop/scale mismatches were corrected.
- [ ] Remaining differences are low-impact details.

## K. Final deliverables

- [ ] Editable PPTX exists.
- [ ] Preview images exist.
- [ ] Reconstruction note exists.
- [ ] Visual approximations are disclosed.
