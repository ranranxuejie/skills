import { createRequire } from "module";

const require = createRequire(import.meta.url);
const pptxgen = require("pptxgenjs");

export const WIDE_W = 13.333;
export const WIDE_H = 7.5;

export function createDeck() {
  const pptx = new pptxgen();
  pptx.layout = "LAYOUT_WIDE";
  pptx.author = "Antigravity";
  pptx.subject = "Editable reconstruction from image-based slides";
  pptx.title = "Reconstructed Presentation";
  pptx.lang = "zh-CN";
  pptx.theme = {
    headFontFace: "Microsoft YaHei",
    bodyFontFace: "Microsoft YaHei",
    lang: "zh-CN"
  };
  return pptx;
}

/**
 * Define a Slide Master layout to deduplicate recurring elements.
 * Put headers, footers, pagination, and recurring logos here instead of adding them slide-by-slide.
 */
export function defineDeckMaster(pptx, masterOpts = {}) {
  const masterName = masterOpts.title ?? "MAIN_MASTER";
  const objects = [];

  // Recurring header text if provided
  if (masterOpts.headerText) {
    objects.push({
      text: {
        text: masterOpts.headerText,
        options: {
          x: masterOpts.headerX ?? 0.8,
          y: masterOpts.headerY ?? 0.4,
          w: masterOpts.headerW ?? 8.0,
          h: 0.35,
          fontFace: masterOpts.fontFace ?? "Microsoft YaHei",
          fontSize: masterOpts.headerFontSize ?? 11,
          color: masterOpts.headerColor ?? "64748B",
          bold: true
        }
      }
    });
  }

  // Optional recurring divider line
  if (masterOpts.hasDivider) {
    objects.push({
      line: {
        x: masterOpts.dividerX ?? 0.8,
        y: masterOpts.dividerY ?? 0.8,
        w: masterOpts.dividerW ?? 11.733,
        h: 0,
        line: { color: masterOpts.dividerColor ?? "E2E8F0", width: 1 }
      }
    });
  }

  // Recurring footer text if provided
  if (masterOpts.footerText) {
    objects.push({
      text: {
        text: masterOpts.footerText,
        options: {
          x: masterOpts.footerX ?? 0.8,
          y: masterOpts.footerY ?? 7.0,
          w: masterOpts.footerW ?? 6.0,
          h: 0.3,
          fontFace: masterOpts.fontFace ?? "Microsoft YaHei",
          fontSize: 9,
          color: masterOpts.footerColor ?? "94A3B8"
        }
      }
    });
  }

  if (Array.isArray(masterOpts.objects)) {
    objects.push(...masterOpts.objects);
  }

  pptx.defineSlideMaster({
    title: masterName,
    background: masterOpts.background ?? { color: "FFFFFF" },
    slideNumber: masterOpts.slideNumber ?? {
      x: 12.0,
      y: 7.0,
      fontFace: masterOpts.fontFace ?? "Microsoft YaHei",
      fontSize: 10,
      color: "94A3B8"
    },
    objects
  });

  return masterName;
}

/**
 * Standard text box for standalone text blocks (e.g. titles, paragraphs, labels).
 */
export function addTextBox(slide, text, x, y, w, h, opts = {}) {
  slide.addText(text, {
    x, y, w, h,
    margin: 0,
    valign: "mid",
    fit: "shrink",
    ...opts,
  });
}

/**
 * Add a shape containing text directly inside its text frame.
 *
 * CRITICAL RULE:
 * DO NOT add an empty shape and then float a separate transparent text box on top!
 * Always configure text directly within the shape itself.
 */
export function addCardWithText(slide, text, x, y, w, h, opts = {}) {
  const shapeOpts = {
    x, y, w, h,
    rectRadius: opts.rectRadius ?? 0.1,
    line: {
      color: opts.lineColor ?? "D9DDE5",
      transparency: opts.lineTransparency ?? 100,
      width: opts.lineWidth ?? 1
    },
    fill: {
      color: opts.fillColor ?? "FFFFFF",
      transparency: opts.fillTransparency ?? 0
    },
    shadow: opts.shadow,
  };

  if (text !== undefined && text !== null && text !== "") {
    shapeOpts.text = {
      text,
      options: {
        fontSize: opts.fontSize ?? 13,
        color: opts.textColor ?? "1E293B",
        fontFace: opts.fontFace ?? "Microsoft YaHei",
        bold: opts.bold ?? false,
        align: opts.align ?? "left",
        valign: opts.valign ?? "top",
        margin: opts.margin ?? [10, 12, 10, 12],
        breakLine: true,
        ...opts.textOptions,
      }
    };
  }

  return slide.addShape("roundRect", shapeOpts);
}

/**
 * Backward compatibility alias for addCardWithText
 */
export function addRoundedCard(slide, x, y, w, h, opts = {}) {
  return addCardWithText(slide, opts.text ?? "", x, y, w, h, opts);
}

export function pxToIn(px, sourcePx, slideIn) {
  return px / sourcePx * slideIn;
}
