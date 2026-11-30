"""Pure-Python native editable OOXML PowerPoint (.pptx) builder (zero dependencies).

Implements Step 4 of the Top-Conf Figure Gallery workflow: generates genuine clickable,
editable DrawingML shapes, dashed stage zones, directional connectors, and Arial text
boxes in standard 16:9 widescreen slides (13.333 x 7.5 in) without python-pptx.
"""
import os
import zipfile
from xml.sax.saxutils import escape

EMU = 914400  # 1 inch = 914,400 EMU
SLIDE_W = int(13.333 * EMU)
SLIDE_H = int(7.5 * EMU)


def _emu(val_in):
    return int(round(val_in * EMU))


def _hex(color):
    return color.lstrip("#").upper()


class SlideBuilder:
    """Declarative builder for one native editable DrawingML slide (units in inches)."""

    def __init__(self, start_id=10):
        self._sid = start_id
        self._items = []

    def _next_id(self):
        sid = self._sid
        self._sid += 1
        return sid

    def add_box(self, name, x, y, w, h, fill=None, line=None, line_w=1.2, dash=None,
                text="", fs=10.5, bold=False, color="1E293B", align="ctr",
                valign="ctr", geom="roundRect"):
        sid = self._next_id()
        sp = [
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{escape(name)}"/>'
            f'<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
            f'<a:xfrm><a:off x="{_emu(x)}" y="{_emu(y)}"/>'
            f'<a:ext cx="{_emu(w)}" cy="{_emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>',
            f'<a:solidFill><a:srgbClr val="{_hex(fill)}"/></a:solidFill>' if fill else '<a:noFill/>',
        ]
        if line:
            d_xml = f'<a:prstDash val="{dash}"/>' if dash else ''
            sp.append(f'<a:ln w="{int(line_w * 12700)}"><a:solidFill>'
                      f'<a:srgbClr val="{_hex(line)}"/></a:solidFill>{d_xml}</a:ln>')
        else:
            sp.append('<a:ln><a:noFill/></a:ln>')
        sp.append('</p:spPr>')
        if text is not None:
            anchor = {"t": "t", "ctr": "ctr", "b": "b"}.get(valign, "ctr")
            b_attr = ' b="1"' if bold else ''
            paras = [
                f'<a:p><a:pPr algn="{align}"/><a:r><a:rPr lang="en-US" sz="{int(fs * 100)}"{b_attr}>'
                f'<a:solidFill><a:srgbClr val="{_hex(color)}"/></a:solidFill>'
                f'<a:latin typeface="Arial"/></a:rPr><a:t>{escape(ln)}</a:t></a:r></a:p>'
                for ln in str(text).split("\n")
            ]
            sp.append(f'<p:txBody><a:bodyPr wrap="square" anchor="{anchor}" '
                      f'lIns="54000" rIns="54000" tIns="28000" bIns="28000"/>'
                      f'<a:lstStyle/>{"".join(paras)}</p:txBody>')
        sp.append('</p:sp>')
        self._items.append("".join(sp))
        return self

    def add_zone(self, title, x, y, w, h, bg_hex, accent_hex, header_h=0.40, fs=10.5):
        """Add a Top-Conf dashed stage container with a pinned coloured header badge."""
        self.add_box(title, x, y, w, h, fill=bg_hex, line=accent_hex, line_w=1.5, dash="dash", text=None)
        self.add_box(f"{title}_hdr", x + 0.12, y - header_h * 0.45, w - 0.24, header_h,
                     fill=accent_hex, line="FFFFFF", line_w=0.8, text=title, fs=fs, bold=True, color="FFFFFF")
        return self

    def add_arrow(self, name, x1, y1, x2, y2, color="1D5B9B", lw=2.0, dash=None):
        """Add a directional connector arrow from (x1, y1) to (x2, y2) in inches."""
        sid = self._next_id()
        x, y = min(x1, x2), min(y1, y2)
        w, h = max(abs(x2 - x1), 0.001), max(abs(y2 - y1), 0.001)
        fh = ' flipH="1"' if x2 < x1 else ''
        fv = ' flipV="1"' if y2 < y1 else ''
        d_xml = f'<a:prstDash val="{dash}"/>' if dash else ''
        self._items.append(
            f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{sid}" name="{escape(name)}"/>'
            f'<p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>'
            f'<a:xfrm{fh}{fv}><a:off x="{_emu(x)}" y="{_emu(y)}"/>'
            f'<a:ext cx="{_emu(w)}" cy="{_emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
            f'<a:ln w="{int(lw * 12700)}"><a:solidFill><a:srgbClr val="{_hex(color)}"/></a:solidFill>'
            f'{d_xml}<a:tailEnd type="triangle" w="med" len="med"/></a:ln></p:spPr></p:cxnSp>'
        )
        return self

    def add_legend_bar(self, text, x=0.50, y=6.82, w=12.33, h=0.45, fs=9.0):
        """Add a compact bottom semantic legend strip."""
        return self.add_box("Legend", x, y, w, h, fill="F8FAFC", line="CBD5E1",
                            line_w=0.8, text=text, fs=fs, bold=True, color="334155")

    def to_xml(self):
        return "".join(self._items)


def write_pptx(out_path, slides):
    """Write a list of SlideBuilder instances (or raw XML strings) to a .pptx file."""
    slides_xml = [s.to_xml() if isinstance(s, SlideBuilder) else str(s) for s in slides]
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    ct = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" '
        f'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, len(slides_xml) + 1)
    )
    rels = "".join(
        f'<Relationship Id="rId{i}" '
        f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
        f'Target="slides/slide{i}.xml"/>'
        for i in range(1, len(slides_xml) + 1)
    )
    sids = "".join(f'<p:sldId id="{255 + i}" r:id="rId{i}"/>' for i in range(1, len(slides_xml) + 1))
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", f'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>{ct}</Types>')
        zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>')
        zf.writestr("ppt/presentation.xml", f'<?xml version="1.0" encoding="UTF-8"?><p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldIdLst>{sids}</p:sldIdLst><p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/><p:notesSz cx="{SLIDE_H}" cy="{SLIDE_W}"/></p:presentation>')
        zf.writestr("ppt/_rels/presentation.xml.rels", f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
        for i, body in enumerate(slides_xml, 1):
            zf.writestr(f"ppt/slides/slide{i}.xml", f'<?xml version="1.0" encoding="UTF-8"?><p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{body}</p:spTree></p:cSld></p:sld>')
    return out_path
