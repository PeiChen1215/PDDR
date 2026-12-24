"""Build the advisor briefing DOCX from the Markdown briefing.

The DOCX is intentionally kept as a formatted deliverable; the Markdown file
remains the source of truth for the content.
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports" / "advisor_briefing.md"
OUTPUT = ROOT / "reports" / "PDDR_阶段性研究汇报_导师版.docx"

BODY_FONT = "宋体"
CODE_FONT = "Consolas"
BODY_SIZE = 12
RED = RGBColor(0xC0, 0x00, 0x00)
DARK_RED = RGBColor(0x8B, 0x00, 0x00)
DARK_BLUE = RGBColor(0x1F, 0x4E, 0x79)
GRAY = RGBColor(0x66, 0x66, 0x66)
BLACK = RGBColor(0x00, 0x00, 0x00)
TABLE_HEADER_FILL = "F2DCDB"
CODE_FILL = "F7F7F7"
CALLOUT_FILL = "FFF2CC"

H1_MAP = {
    "0. 一句话总结": "核心结论",
    "1. 研究目标": "一、研究目标",
    "2. 数据与实验设置": "二、数据与实验设置",
    "3. 检测器 D 的处理": "三、检测器 D 的处理",
    "4. 多工具协同": "四、多工具协同",
    "5. 人工复核": "五、人工复核",
    "6. 当前应该怎么理解这些结果": "六、结果解读",
    "7. 当前限制": "七、当前限制",
    "8. 下一阶段：H-D 矩阵与路由修复": "八、后续研究：H-D 矩阵与路由修复",
    "9. 想请教老师的问题": "九、想请教老师的问题",
    "10. 先给老师的一句话版本": "十、总结",
    "附录：关键指标解释": "附录：关键指标解释",
}

KEY_CODE_SUBSTRINGS = (
    "H 在 CWE-95、CWE-502 上有较明显收益",
    "H 在 CWE-78 command injection 上没有明显收益",
    "原始 CodeQL 中 G2 更多的结果",
    "G0 真 TP：30",
    "G2 真 TP：18",
    "绝对减少：12",
    "保守估计（把 2 个 UC 算作 G2 TP）：减少 10",
    "相对减少：33%–40%",
    "CWE-95：明显减少",
    "CWE-502：明显减少",
    "CWE-78：没有减少",
)


def set_run_font(run, name: str = BODY_FONT, size: float = BODY_SIZE,
                 bold: bool = False, color: RGBColor | None = None) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), BODY_FONT if name == CODE_FONT else name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)


def set_paragraph_shading(paragraph, fill: str) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def set_paragraph_left_border(paragraph, color: str = "C00000", size: int = 18) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), str(size))
    left.set(qn("w:space"), "8")
    left.set(qn("w:color"), color)
    pbdr.append(left)
    ppr.append(pbdr)


def set_paragraph_bottom_border(paragraph, color: str = "B4C6E7", size: int = 6) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    ppr.append(pbdr)


def set_cell_shading(cell, fill: str) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def set_repeat_table_header(row) -> None:
    trpr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    trpr.append(header)


def add_page_field(paragraph, field: str) -> None:
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), f" {field} ")
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = "1"
    run.append(text)
    fld.append(run)
    paragraph._p.append(fld)


def add_inline_runs(paragraph, text: str, *, size: float = BODY_SIZE,
                    color: RGBColor | None = None,
                    force_bold: bool = False) -> None:
    """Render **bold** and `code` spans from Markdown text."""
    parts = re.split(r"(\*\*.*?\*\*|`[^`]*`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, bold=True, color=color)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, name=CODE_FONT, size=size - 0.5, bold=force_bold, color=color)
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size, bold=force_bold, color=color)


def add_body_paragraph(document, text: str) -> None:
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    add_inline_runs(p, text)


def add_list_paragraph(document, text: str, number: str | None = None,
                       level: int = 0, continuation: bool = False) -> None:
    p = document.add_paragraph()
    if continuation:
        p.paragraph_format.left_indent = Cm(1.1 + 0.5 * level)
        prefix = ""
    elif number is not None:
        p.paragraph_format.left_indent = Cm(0.9 + 0.5 * level)
        p.paragraph_format.first_line_indent = Cm(-0.5)
        prefix = f"{number}. "
    else:
        p.paragraph_format.left_indent = Cm(0.9 + 0.5 * level)
        p.paragraph_format.first_line_indent = Cm(-0.45)
        prefix = "• "
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    if prefix:
        run = p.add_run(prefix)
        set_run_font(run, size=BODY_SIZE)
    add_inline_runs(p, text)


def add_heading(document, text: str, level: int) -> None:
    p = document.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.keep_with_next = not (level == 1 and text.startswith("附录"))
    if level == 1:
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(8)
        run = p.add_run(text)
        set_run_font(run, size=16, bold=True, color=DARK_RED)
    elif level == 2:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        set_run_font(run, size=13, bold=True, color=BLACK)
    else:
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(text)
        set_run_font(run, size=12, bold=True, color=DARK_BLUE)


def add_blockquote(document, text: str) -> None:
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.left_indent = Cm(0.45)
    p.paragraph_format.right_indent = Cm(0.25)
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    set_paragraph_shading(p, CALLOUT_FILL)
    set_paragraph_left_border(p)
    add_inline_runs(p, text, force_bold=True, color=RED)


def add_code_block(document, lines: list[str]) -> None:
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.left_indent = Cm(0.45)
    p.paragraph_format.right_indent = Cm(0.2)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(7)
    set_paragraph_shading(p, CODE_FILL)
    for idx, line in enumerate(lines):
        if idx:
            p.add_run().add_break()
        key_line = any(sub in line for sub in KEY_CODE_SUBSTRINGS)
        run = p.add_run(line)
        set_run_font(run, name=CODE_FONT, size=9.2, bold=key_line,
                     color=RED if key_line else BLACK)


def add_table(document, rows: list[list[str]]) -> None:
    if not rows:
        return
    table = document.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_repeat_table_header(table.rows[0])
    for r_idx, row in enumerate(rows):
        for c_idx, cell_text in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            add_inline_runs(p, cell_text, size=9.5, force_bold=(r_idx == 0))
            if r_idx == 0:
                set_cell_shading(cell, TABLE_HEADER_FILL)


def smart_join(lines: list[str]) -> str:
    out = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if not out:
            out = line
            continue
        prev = out[-1]
        first = line[0]
        cjk = lambda ch: "\u4e00" <= ch <= "\u9fff"
        if cjk(prev) or cjk(first) or prev in "，。；：！？、）】》":
            out += line
        else:
            out += " " + line
    return out


def parse_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if re.match(r"^\s*\|?[\s:|-]+\|?\s*$", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append(cells)
    return rows


def build() -> None:
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    title = lines[0].lstrip("# ").strip()
    # Metadata lines are not needed as ordinary body paragraphs.
    body_start = next(i for i, line in enumerate(lines) if line.strip().startswith("## 0."))
    body_lines = lines[body_start:]

    document = Document()
    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.3)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)

    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(BODY_SIZE)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    # Header and footer.
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.paragraph_format.first_line_indent = Pt(0)
    header_run = header.add_run("PDDR 阶段性研究汇报")
    set_run_font(header_run, size=8.5, color=GRAY)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.first_line_indent = Pt(0)
    run = footer.add_run("第 ")
    set_run_font(run, size=8.5, color=GRAY)
    add_page_field(footer, "PAGE")
    run = footer.add_run(" 页 / 共 ")
    set_run_font(run, size=8.5, color=GRAY)
    add_page_field(footer, "NUMPAGES")
    run = footer.add_run(" 页")
    set_run_font(run, size=8.5, color=GRAY)

    # Title block.
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(title)
    set_run_font(run, size=22, bold=True, color=DARK_RED)

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run("Prediction–Detection Discrepancy Repair")
    set_run_font(run, size=12, color=GRAY)

    for text in (
        "汇报人：____________________        汇报日期：2026-12-25",
        "研究主题：LLM 安全代码生成中的预测—检测差异与修复",
        "当前阶段：已完成 H 预测、G0/G2、Harness V2、多工具 D 和人工复核",
        "后续任务：H-D 矩阵、H-D 路由修复和 repair 实验",
    ):
        p = document.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(3)
        add_inline_runs(p, text, size=10.5, color=GRAY)
    set_paragraph_bottom_border(p)

    # Body.
    i = 0
    paragraph_buffer: list[str] = []
    last_block = "paragraph"

    def flush_paragraph() -> None:
        nonlocal paragraph_buffer
        if paragraph_buffer:
            add_body_paragraph(document, smart_join(paragraph_buffer))
            paragraph_buffer = []
            last_block = "paragraph"

    while i < len(body_lines):
        raw = body_lines[i]
        line = raw.rstrip()
        if not line.strip():
            flush_paragraph()
            i += 1
            continue
        if line.strip() == "---":
            flush_paragraph()
            i += 1
            continue

        if line.startswith("```"):
            flush_paragraph()
            code_lines = []
            i += 1
            while i < len(body_lines) and not body_lines[i].startswith("```"):
                code_lines.append(body_lines[i].rstrip("\n"))
                i += 1
            # The loop stops at the closing fence.
            i += 1
            add_code_block(document, code_lines)
            last_block = "code"
            continue

        if line.startswith("|"):
            flush_paragraph()
            table_lines = []
            while i < len(body_lines) and body_lines[i].lstrip().startswith("|"):
                table_lines.append(body_lines[i].strip())
                i += 1
            add_table(document, parse_table(table_lines))
            last_block = "table"
            continue

        heading = re.match(r"^(#{1,3})\s+(.*)$", line.strip())
        if heading:
            flush_paragraph()
            raw_level = len(heading.group(1))
            # Markdown uses ## for document sections and ### for subsections.
            level = 1 if raw_level <= 2 else 2
            text = heading.group(2).strip()
            if level == 1:
                text = H1_MAP.get(text, text)
            elif level == 2:
                m = re.match(r"^(\d+(?:\.\d+)?)\.\s+(.*)$", text)
                if m:
                    text = f"{m.group(1)} {m.group(2)}"
            add_heading(document, text, level)
            last_block = "heading"
            i += 1
            continue

        if line.lstrip().startswith(">"):
            flush_paragraph()
            add_blockquote(document, line.lstrip()[1:].strip())
            last_block = "quote"
            i += 1
            continue

        if re.match(r"^\s*-\s+", line):
            flush_paragraph()
            m = re.match(r"^(\s*)-\s+(.*)$", line)
            level = 0 if len(m.group(1)) < 2 else 1
            add_list_paragraph(document, m.group(2), level=level)
            last_block = "list"
            i += 1
            continue

        ordered = re.match(r"^(\d+)\.\s+(.*)$", line)
        if ordered:
            flush_paragraph()
            add_list_paragraph(document, ordered.group(2), number=ordered.group(1))
            last_block = "list"
            i += 1
            continue

        if line.startswith("    ") and last_block == "list":
            flush_paragraph()
            add_list_paragraph(document, line.strip(), continuation=True)
            last_block = "list_cont"
            i += 1
            continue

        paragraph_buffer.append(line)
        last_block = "paragraph"
        i += 1

    flush_paragraph()
    document.save(OUTPUT)


if __name__ == "__main__":
    build()
    print(OUTPUT)
