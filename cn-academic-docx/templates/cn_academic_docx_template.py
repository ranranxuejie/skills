"""
中文学术文档 Docx 生成模板
从 Markdown + BibTeX 生成符合中国学术/公文排版规范的 Word 文档。

用法:
    python cn_academic_docx_template.py \
        --md 一、任务背景与意义.md \
        --bib references.bib \
        --output 输出.docx \
        [--template 模板.docx]  # 可选，提供已排版的 docx 作为样式模板
"""
import re, os, argparse
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from lxml import etree
from PIL import Image as PILImage

# ──────────────────────────────────────────────
# 可配置常量（按需修改）
# ──────────────────────────────────────────────
# 默认字体规则（除非用户主动澄清，统一使用以下字体和颜色）：
#   - 中文字体：宋体
#   - 英文字体：Times New Roman
#   - 文字颜色：黑色（#000000）
# 如需修改，用户须主动声明（如"标题用黑体"、"正文用蓝色"等）。
CN_FONT = '宋体'
EN_FONT = 'Times New Roman'
DEFAULT_FONT_COLOR = '000000'  # 所有文字默认黑色
INDENT_2CHAR = Pt(28)  # 小四 12pt × 2 ≈ 2字符首行缩进

PAGE_WIDTH_CM = 21.0
PAGE_HEIGHT_CM = 29.7
MARGIN_TOP_CM = 2.54
MARGIN_BOTTOM_CM = 2.54
MARGIN_LEFT_CM = 2.3
MARGIN_RIGHT_CM = 2.2

# 样式定义: (字号pt, 加粗, 首行缩进, 行距倍数)
STYLE_DEFS = {
    'Heading 1': dict(size=15, bold=True,  indent=None,    spacing=1.5),
    'Heading 2': dict(size=14, bold=True,  indent=None,    spacing=1.5),
    'Heading 3': dict(size=12, bold=False, indent=None,    spacing=1.5),
    'Normal':    dict(size=12, bold=False, indent=INDENT_2CHAR, spacing=1.5),
}

# 图片最大尺寸（cm）
IMG_MAX_W_CM = 10.0
IMG_MAX_H_CM = 8.0


# ──────────────────────────────────────────────
# 字体辅助
# ──────────────────────────────────────────────
def set_cnen(run):
    """为 run 同时设置中英文字体"""
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn('w:ascii'),    EN_FONT)
    rFonts.set(qn('w:hAnsi'),    EN_FONT)
    rFonts.set(qn('w:eastAsia'), CN_FONT)
    rFonts.set(qn('w:cs'),       EN_FONT)


def R(p, text, bold=False, sup=False, sz=None, color=None):
    """向段落添加一个带格式的 run。默认字体：宋体+TNR，默认颜色：黑色。"""
    from docx.shared import RGBColor
    r = p.add_run(text)
    set_cnen(r)
    if bold: r.bold = True
    if sup:  r.font.superscript = True
    if sz:   r.font.size = Pt(sz)
    # 默认黑色，除非用户主动指定其他颜色
    if color is None:
        r.font.color.rgb = RGBColor(0, 0, 0)
    else:
        r.font.color.rgb = color
    return r


# ──────────────────────────────────────────────
# 样式配置
# ──────────────────────────────────────────────
def cfg_style(style, size, bold, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              indent=None, spacing=None):
    """配置段落样式。默认：宋体+TNR，黑色。"""
    from docx.shared import RGBColor
    from docx.oxml import OxmlElement
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.name = EN_FONT
    # 中英文统一宋体+TNR，除非用户主动澄清
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn('w:eastAsia'), CN_FONT)
    rFonts.set(qn('w:ascii'), EN_FONT)
    rFonts.set(qn('w:hAnsi'), EN_FONT)
    rFonts.set(qn('w:cs'), EN_FONT)
    # 显式设置文字颜色为黑色
    from docx.shared import RGBColor
    color_elem = rPr.find(qn('w:color'))
    if color_elem is None:
        color_elem = OxmlElement('w:color')
        rPr.append(color_elem)
    color_elem.set(qn('w:val'), DEFAULT_FONT_COLOR)
    style.paragraph_format.alignment = align
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after  = Pt(0)
    if indent is not None:
        style.paragraph_format.first_line_indent = indent
    if spacing is not None:
        style.paragraph_format.line_spacing = spacing


def setup_styles(doc, overrides=None):
    """为文档配置所有标准样式，overrides 可覆盖默认值"""
    defs = dict(STYLE_DEFS)
    if overrides:
        defs.update(overrides)

    for name, cfg in defs.items():
        try:
            style = doc.styles[name]
        except KeyError:
            style = doc.styles.add_style(name, 1)  # 1 = WD_STYLE_TYPE.PARAGRAPH
        cfg_style(style, cfg['size'], cfg['bold'],
                  indent=cfg.get('indent'), spacing=cfg.get('spacing'))


# ──────────────────────────────────────────────
# 页面设置
# ──────────────────────────────────────────────
def setup_page(doc):
    """A4 纵向，国标页边距"""
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width    = Cm(PAGE_WIDTH_CM)
    sec.page_height   = Cm(PAGE_HEIGHT_CM)
    sec.top_margin    = Cm(MARGIN_TOP_CM)
    sec.bottom_margin = Cm(MARGIN_BOTTOM_CM)
    sec.left_margin   = Cm(MARGIN_LEFT_CM)
    sec.right_margin  = Cm(MARGIN_RIGHT_CM)


# ──────────────────────────────────────────────
# BibTeX 解析
# ──────────────────────────────────────────────
def parse_bib(bib_path):
    """解析 .bib 文件，返回 {key: {a, t, y, j, b}} 字典"""
    with open(bib_path, 'r', encoding='utf-8') as f:
        raw = f.read()

    def _g(body, field):
        m = re.search(rf'{field}\s*=\s*\{{(.+?)\}}', body)
        return m.group(1) if m else ''

    class _empty:
        def group(self, _): return ''

    bib = {}
    for m in re.finditer(r'@\w+\{(\w+),\s*(.*?)\n\}', raw, re.DOTALL):
        k, b = m.group(1), m.group(2)
        bib[k] = {
            'a': _g(b, 'author'),
            't': _g(b, 'title'),
            'y': _g(b, 'year'),
            'j': _g(b, 'journal'),
            'b': (re.search(r'@(\w+)\{', m.group(0)) or _empty()).group(1),
        }
    return bib


def resolve_citations(md_text):
    """扫描 md 中的引用 key，返回去重后的引用顺序列表"""
    order = []
    for m in re.finditer(r'@([A-Za-z]+\d{4}[a-z]?)', md_text):
        if m.group(1) not in order:
            order.append(m.group(1))
    return order


# ──────────────────────────────────────────────
# Markdown → Docx 正文解析
# ──────────────────────────────────────────────
def add_body_text(p, text, cn_num, bold=False):
    """向段落添加正文文本，自动处理 [key1;key2] 引用上标"""
    for seg in re.split(r'(\[[^\]]*@[^\]]*\])', text):
        if re.match(r'\[[^\]]*@[^\]]*\]', seg):
            nums = [str(cn_num[k]) for k in
                    re.sub(r'[@\s]', '', seg[1:-1]).split(';') if k in cn_num]
            R(p, '[' + ','.join(nums) + ']', sup=True)
        elif seg:
            R(p, seg, bold=bold)


def add_image(doc, img_path):
    """插入居中图片，自动缩放"""
    if not os.path.exists(img_path):
        return
    pil = PILImage.open(img_path)
    pw, ph = pil.size
    dpi = pil.info.get('dpi', (96, 96))
    w_cm = pw / dpi[0] * 2.54
    h_cm = ph / dpi[1] * 2.54
    scale = min(IMG_MAX_W_CM / w_cm, IMG_MAX_H_CM / h_cm, 1.0)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.add_run().add_picture(img_path, width=Cm(w_cm * scale), height=Cm(h_cm * scale))


def add_three_line_table(doc, rows):
    """添加三线表：顶线、表头下线、底线各 0.5 磅，无竖线"""
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.alignment = 1  # CENTER

    for ri, row_obj in enumerate(tbl.rows):
        for ci, cell in enumerate(row_obj.cells):
            if ci < len(rows[ri]):
                cell.text = ''
                cp = cell.paragraphs[0]
                cp.alignment = 1  # CENTER
                cp.paragraph_format.first_line_indent = Pt(0)
                run = cp.add_run(rows[ri][ci].replace('**', ''))
                run.font.size = Pt(12)
                run.font.name = EN_FONT
                run.element.rPr.rFonts.set(qn('w:eastAsia'), CN_FONT)
            # 清除默认边框
            tcPr = cell._element.get_or_add_tcPr()
            borders = tcPr.find(qn('w:tcBorders'))
            if borders is not None:
                tcPr.remove(borders)

    def set_row_border(row, position, sz='4'):
        for cell in row.cells:
            tcPr = cell._element.get_or_add_tcPr()
            borders = tcPr.find(qn('w:tcBorders'))
            if borders is None:
                borders = etree.SubElement(tcPr, qn('w:tcBorders'))
            edge = etree.SubElement(borders, qn(f'w:{position}'))
            edge.set(qn('w:val'), 'single')
            edge.set(qn('w:sz'), sz)       # 4 = 0.5 磅
            edge.set(qn('w:space'), '0')
            edge.set(qn('w:color'), '000000')

    if len(rows) > 0:
        set_row_border(tbl.rows[0], 'top', '4')
        set_row_border(tbl.rows[0], 'bottom', '4')
    if len(rows) > 1:
        set_row_border(tbl.rows[-1], 'bottom', '4')


def md_to_docx(doc, md_text, cn_num, base_dir):
    """将 Markdown 文本转为 docx 内容（标题、正文、图片、三线表）"""
    in_tbl = False
    rows = []

    for line in md_text.split('\n'):
        line = line.rstrip()

        # 标题
        if line.startswith('# ') and not line.startswith('## '):
            doc.add_heading(line[2:], level=1); continue
        if line.startswith('## '):
            doc.add_heading(line[3:], level=2); continue
        if line.startswith('### '):
            doc.add_heading(line[4:], level=3); continue

        # 图片
        im = re.match(r'^!\[(.*?)\]\((.+?)\)$', line)
        if im:
            add_image(doc, os.path.join(base_dir, im.group(2))); continue

        # HTML 注释跳过
        if line.strip().startswith('<!--'):
            continue

        # 图注行（图N 或 **图N 开头）
        if re.match(r'^(图\d|\*\*图\d)', line.strip()):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Pt(0)
            R(p, line.strip().replace('**', ''), sz=9)
            continue

        # 表格
        if line.startswith('|'):
            if not in_tbl:
                in_tbl = True; rows = []
            cells = [c.strip() for c in line.split('|')[1:-1]]
            if not all(set(c) <= set('- :') for c in cells):
                rows.append(cells)
            continue
        elif in_tbl:
            in_tbl = False
            if rows:
                add_three_line_table(doc, rows)
            rows = []

        # 空行跳过
        if not line.strip():
            continue

        # 正文段落（支持 **加粗** 和引用上标）
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = INDENT_2CHAR
        for bp in re.split(r'(\*\*.*?\*\*)', line.strip()):
            if bp.startswith('**') and bp.endswith('**'):
                add_body_text(p, bp[2:-2], cn_num, bold=True)
            else:
                add_body_text(p, bp, cn_num)


# ──────────────────────────────────────────────
# 参考文献列表
# ──────────────────────────────────────────────
def add_references(doc, cite_order, bib, cn_num):
    """在文档末尾添加参考文献列表"""
    doc.add_heading('参考文献', level=2)
    for key in cite_order:
        if key not in bib:
            continue
        e = bib[key]
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Cm(0.74)
        R(p, f'[{cn_num[key]}] ', sz=9)
        au_raw = e['a'].replace(' and others', '').split(' and ')
        if len(au_raw) > 3:
            au = au_raw[0].strip().upper() + ', 等'
        else:
            au = ', '.join(a.strip().upper() for a in au_raw)
        R(p, au + '. ', sz=9)
        R(p, e['t'] + ' ', sz=9)
        if e['j']:
            R(p, f'[J]. {e["j"]}, {e["y"]}.', sz=9)
        elif e['b'] in ('techreport', 'misc'):
            R(p, f'[{e["b"][0].upper()}]. {e["y"]}.', sz=9)
        else:
            R(p, f'{e["y"]}.', sz=9)


# ──────────────────────────────────────────────
# 主入口
# ──────────────────────────────────────────────
def generate(md_path, output_path, bib_path=None, template_path=None):
    """
    从 Markdown 生成中文学术规范 docx。

    Args:
        md_path:      Markdown 源文件路径
        output_path:  输出 docx 路径
        bib_path:     BibTeX 文件路径（可选）
        template_path: 样式模板 docx 路径（可选，已有排版的 docx）
    """
    base_dir = os.path.dirname(os.path.abspath(md_path))

    # 创建文档：使用模板或从零创建
    if template_path and os.path.exists(template_path):
        doc = Document(template_path)
        # 清空正文（保留样式定义）
        body = doc.element.body
        for child in list(body):
            if child.tag.endswith('}p') or child.tag.endswith('}tbl'):
                body.remove(child)
    else:
        doc = Document()

    # 页面 + 样式
    setup_page(doc)
    setup_styles(doc)

    # 读取 Markdown
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    # BibTeX（可选）
    bib = {}
    cite_order = resolve_citations(md_text)
    cn_num = {k: i + 1 for i, k in enumerate(cite_order)}

    if bib_path and os.path.exists(bib_path):
        bib = parse_bib(bib_path)

    # 转换
    md_to_docx(doc, md_text, cn_num, base_dir)

    # 参考文献
    if bib:
        add_references(doc, cite_order, bib, cn_num)

    # 保存
    doc.save(output_path)
    print(f"OK -> {output_path}  |  Citations: {len(cite_order)}  |  Size: {os.path.getsize(output_path)} bytes")
    return output_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='从 Markdown 生成中文学术规范 docx')
    parser.add_argument('--md', required=True, help='Markdown 源文件路径')
    parser.add_argument('--output', '-o', help='输出 docx 路径（默认同目录 *_styled.docx）')
    parser.add_argument('--bib', help='BibTeX 参考文献文件路径')
    parser.add_argument('--template', help='样式模板 docx 路径')
    args = parser.parse_args()

    out = args.output
    if not out:
        base, _ = os.path.splitext(args.md)
        out = base + '_styled.docx'

    generate(args.md, out, bib_path=args.bib, template_path=args.template)
