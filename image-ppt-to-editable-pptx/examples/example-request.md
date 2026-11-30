# Example Request

Use the `image-ppt-to-editable-pptx` Skill on the uploaded slide images.

Requirements:

- output a 16:9 editable `.pptx`;
- do not invoke another PPT/PPTX/slides/presentation Skill;
- preserve the overall layout, colors, and hierarchy;
- make titles, body text, key numbers, and primary labels editable;
- use native PowerPoint shapes for simple cards and geometry;
- keep complex photos/3D artwork/illustrations as local images when appropriate;
- small badges or icons may be regenerated if image-generation capability is available;
- do not reproduce AI-generated gibberish or meaningless background noise;
- keep backgrounds visually similar but structurally simple;
- if chart data cannot be recovered reliably, approximate visually and disclose that;
- render the finished PPTX;
- compare rendered previews against the source;
- iterate on major differences;
- deliver the PPTX, previews, and a short reconstruction note.
