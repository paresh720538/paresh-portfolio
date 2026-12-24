#!/usr/bin/env python3
"""Build ATS-safe PDF and DOCX resumes from public/content/resume.json."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]
RESUME_JSON = ROOT / "public" / "content" / "resume.json"
PUBLIC = ROOT / "public"
DESKTOP = Path.home() / "Desktop"

NAVY = HexColor("#14284B")
ACCENT = HexColor("#0F62FE")
INK = HexColor("#1A1A1A")
MUTED = HexColor("#3F3F3F")
RULE = HexColor("#C6C6C6")

PAGE_W, PAGE_H = letter
LM = RM = 0.62 * inch
TM = 0.55 * inch
BM = 0.52 * inch
CONTENT_W = PAGE_W - LM - RM


def load_resume() -> dict:
    return json.loads(RESUME_JSON.read_text(encoding="utf-8"))


def assert_ascii(value: str, where: str) -> None:
    bad = sorted({c for c in value if ord(c) > 127})
    if bad:
        raise SystemExit(f"Non-ASCII in {where}: {bad}")


def walk_ascii(data, path="root") -> None:
    if isinstance(data, str):
        assert_ascii(data, path)
    elif isinstance(data, dict):
        for key, val in data.items():
            walk_ascii(val, f"{path}.{key}")
    elif isinstance(data, list):
        for i, val in enumerate(data):
            walk_ascii(val, f"{path}[{i}]")


def xml(text: str) -> str:
    return escape(text)


def style(name: str, **kwargs) -> ParagraphStyle:
    base = dict(
        fontName="Helvetica",
        fontSize=10.5,
        leading=13.6,
        textColor=INK,
        alignment=TA_LEFT,
    )
    base.update(kwargs)
    return ParagraphStyle(name, **base)


S_NAME = style("name", fontName="Helvetica-Bold", fontSize=20, leading=24, alignment=TA_CENTER, textColor=NAVY)
S_TITLE = style("title", fontName="Helvetica-Bold", fontSize=11, leading=14, alignment=TA_CENTER, textColor=ACCENT)
S_CONTACT = style("contact", fontSize=9.5, leading=12.4, alignment=TA_CENTER, textColor=MUTED)
S_BODY = style("body", fontSize=10.5, leading=14.2)
S_HEADING = style("heading", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=NAVY, spaceBefore=2, spaceAfter=1)
S_JOB = style("job", fontName="Helvetica-Bold", fontSize=10.5, leading=13.8, textColor=NAVY, spaceBefore=2, spaceAfter=1)
S_PROJECT = style("project", fontName="Helvetica-Bold", fontSize=10.5, leading=13.6, textColor=INK, spaceBefore=3, spaceAfter=1)
S_SKILL = style("skill", fontSize=10.5, leading=13.8, spaceAfter=1.2)
S_BULLET = style("bullet", fontSize=10.2, leading=13.3, leftIndent=14, firstLineIndent=-10, spaceAfter=1.6)
S_BULLET_P2 = style("bulletp2", fontSize=10.5, leading=16.2, leftIndent=14, firstLineIndent=-10, spaceAfter=4.6)
S_EDU = style("edu", fontSize=10.5, leading=13.6, textColor=INK)


class HeadingRule(Flowable):
    def wrap(self, aw, ah):
        return CONTENT_W, 6

    def draw(self):
        c = self.canv
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.15)
        c.line(0, 3.2, 28, 3.2)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        c.line(28, 3.2, CONTENT_W, 3.2)


def heading_block(text: str) -> list:
    return [Paragraph(xml(text), S_HEADING), HeadingRule(), Spacer(1, 4)]


def bullet(text: str, bullet_style: ParagraphStyle) -> Paragraph:
    return Paragraph(f"- {xml(text)}", bullet_style)


def link_lines(data: dict) -> list[str]:
    parts = [part.strip() for part in data["links"].split("|")]
    if len(parts) >= 3:
        return [parts[0], " | ".join(parts[1:])]
    return [data["links"]]


def role_line(role: dict) -> str:
    return f"{role['title']} | {role['company']} | {role['location']} | {role['dates']}"


def build_pdf(data: dict, dest: Path) -> int:
    doc = SimpleDocTemplate(
        str(dest),
        pagesize=letter,
        leftMargin=LM,
        rightMargin=RM,
        topMargin=TM,
        bottomMargin=BM,
        title="Paresh Tripathy Resume",
        author="Paresh Tripathy",
        subject="Senior Software Engineer Resume",
    )
    story = [
        Paragraph(xml(data["name"]), S_NAME),
        Spacer(1, 6),
        Paragraph(xml(data["title"]), S_TITLE),
        Spacer(1, 3),
        Paragraph(xml(data["contact"]), S_CONTACT),
        *[Paragraph(xml(line), S_CONTACT) for line in link_lines(data)],
        Spacer(1, 8),
        *heading_block("Summary"),
        Paragraph(xml(data["summary"]), S_BODY),
        Spacer(1, 8),
        *heading_block("Skills"),
    ]
    for row in data["skills"]:
        story.append(Paragraph(f"<b>{xml(row['label'])}:</b> {xml(row['value'])}", S_SKILL))
    story.append(Spacer(1, 8))
    story.extend(heading_block("Experience"))

    for i, role in enumerate(data["experience"]):
        bullet_style = S_BULLET if i == 0 else S_BULLET_P2
        lead = [Paragraph(xml(role_line(role)), S_JOB)]
        if role.get("intro"):
            lead.append(bullet(role["intro"], bullet_style))
        first = role["projects"][0]
        lead.append(Paragraph(xml(first["name"]), S_PROJECT))
        for item in first["bullets"]:
            lead.append(bullet(item, bullet_style))
        story.append(KeepTogether(lead))
        for project in role["projects"][1:]:
            pblock = [
                Spacer(1, 4 if i == 0 else 10),
                Paragraph(xml(project["name"]), S_PROJECT),
            ]
            for item in project["bullets"]:
                pblock.append(bullet(item, bullet_style))
            story.append(KeepTogether(pblock))
        if i < len(data["experience"]) - 1:
            story.append(Spacer(1, 8 if i == 0 else 16))

    edu = data["education"]
    story.extend(
        [
            Spacer(1, 16),
            *heading_block("Education"),
            Paragraph(xml(f"{edu['degree']} | {edu['dates']}"), S_JOB),
            Paragraph(xml(f"{edu['school']} | {edu['detail']}"), S_EDU),
        ]
    )

    pages = {"n": 0}

    def count(canvas, _doc):
        pages["n"] = max(pages["n"], canvas.getPageNumber())

    doc.build(story, onFirstPage=count, onLaterPages=count)
    return pages["n"]


def set_run_font(run, name="Calibri"):
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:eastAsia"), name)
    rFonts.set(qn("w:cs"), name)


def set_run(run, size, bold=False, italic=False, color=None):
    set_run_font(run)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_para(doc, space_before=0, space_after=2, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.08
    if align is not None:
        p.alignment = align
    return p


def add_heading_docx(doc, text: str):
    p = doc.add_paragraph(text, style="Heading 1")
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.05
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "C6C6C6")
    bdr.append(bottom)
    pPr.append(bdr)
    for run in p.runs:
        set_run(run, 12, bold=True, color="14284B")
    return p


def add_bullet(doc, text: str):
    p = add_para(doc, space_before=0, space_after=0.6)
    p.paragraph_format.line_spacing = 1.02
    p.paragraph_format.left_indent = Inches(0.22)
    p.paragraph_format.first_line_indent = Inches(-0.14)
    set_run(p.add_run(f"- {text}"), 10.5)
    return p


def configure_docx_styles(doc) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string("1A1A1A")
    heading = doc.styles["Heading 1"]
    heading.font.name = "Calibri"
    heading.font.size = Pt(12)
    heading.font.bold = True
    heading.font.color.rgb = RGBColor.from_string("14284B")
    heading.font.italic = False
    heading.paragraph_format.space_before = Pt(6)
    heading.paragraph_format.space_after = Pt(2)
    heading.paragraph_format.line_spacing = 1.05


def build_docx(data: dict, dest: Path) -> None:
    doc = Document()
    configure_docx_styles(doc)
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11)
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)
        section.header_distance = Inches(0.3)
        section.footer_distance = Inches(0.3)

    p = add_para(doc, space_after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run(data["name"]), 20, bold=True, color="14284B")
    p = add_para(doc, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run(data["title"]), 11, bold=True, color="0F62FE")
    p = add_para(doc, space_after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run(data["contact"]), 10.5, color="3F3F3F")
    for index, line in enumerate(link_lines(data)):
        p = add_para(doc, space_after=0 if index == 0 else 2, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_run(p.add_run(line), 9.5, color="3F3F3F")

    add_heading_docx(doc, "Summary")
    set_run(add_para(doc, space_after=1).add_run(data["summary"]), 10.5)

    add_heading_docx(doc, "Skills")
    for row in data["skills"]:
        p = add_para(doc, space_after=0.4)
        set_run(p.add_run(f"{row['label']}: "), 10.5, bold=True, color="14284B")
        set_run(p.add_run(row["value"]), 10.5)

    add_heading_docx(doc, "Experience")
    for role_index, role in enumerate(data["experience"]):
        role_para = add_para(doc, space_before=2 if role_index == 0 else 14, space_after=1)
        role_para.paragraph_format.keep_with_next = True
        set_run(role_para.add_run(role_line(role)), 10.5, bold=True, color="14284B")
        if role.get("intro"):
            add_bullet(doc, role["intro"])
        for project in role["projects"]:
            heading = add_para(doc, space_before=1 if role_index == 0 else 12, space_after=1)
            heading.paragraph_format.keep_with_next = True
            set_run(heading.add_run(project["name"]), 10.5, bold=True)
            for item in project["bullets"]:
                bp = add_bullet(doc, item)
                if role_index > 0:
                    bp.paragraph_format.space_after = Pt(6.0)
                    bp.paragraph_format.line_spacing = 1.2

    edu = data["education"]
    add_heading_docx(doc, "Education")
    edu_line = add_para(doc, space_after=1)
    set_run(edu_line.add_run(f"{edu['degree']} | {edu['dates']}"), 10.5, bold=True, color="14284B")
    set_run(add_para(doc, space_after=0).add_run(f"{edu['school']} | {edu['detail']}"), 10.5)

    doc.core_properties.title = "Paresh Tripathy Resume"
    doc.core_properties.author = "Paresh Tripathy"
    doc.core_properties.subject = "Senior Software Engineer Resume"
    doc.save(str(dest))


def pdf_text(path: Path, mode: str) -> str:
    args = ["pdftotext"]
    if mode != "default":
        args.append(f"-{mode}")
    args.extend([str(path), "-"])
    return subprocess.check_output(args, text=True)


def assert_ats_text(text: str, source: str) -> None:
    required = [
        "Summary",
        "Skills",
        "Experience",
        "Education",
        "Languages: Python",
        "Backend: FastAPI",
        "Cloud and DevOps: AWS",
        "Data: PostgreSQL",
        "Platform: Dapr",
        "Nuage Biztech",
        "Sep 2025 - Present",
        "Klosiq (Virtual Try-On Application)",
        "Retyre (Tyre Recycling Platform)",
        "Chetu India Pvt Ltd",
        "Jun 2024 - Aug 2025",
        "Hostmud Cloud Solutions",
        "Mar 2023 - Jun 2024",
        "CRS Application",
        "SGPA 8.4 / 10",
        "Apr 2020 - Mar 2024",
        "pareshtripathy071@gmail.com",
        "+91 7205384589",
    ]
    missing = [item for item in required if item not in text]
    if missing:
        raise SystemExit(f"{source} is missing ATS text: {missing}")

    headings = ["Summary", "Skills", "Experience", "Education"]
    positions = [text.find(name) for name in headings]
    if positions != sorted(positions) or any(pos < 0 for pos in positions):
        raise SystemExit(f"{source} section order is not ATS-readable: {list(zip(headings, positions))}")

    pairs = [
        ("Nuage Biztech", "Sep 2025 - Present"),
        ("Chetu India Pvt Ltd", "Jun 2024 - Aug 2025"),
        ("Hostmud Cloud Solutions", "Mar 2023 - Jun 2024"),
        ("B.Tech in Computer Science and Engineering", "Apr 2020 - Mar 2024"),
    ]
    for left, right in pairs:
        start = text.find(left)
        window = text[start : start + 120]
        if right not in window:
            raise SystemExit(f"{source} separated '{right}' from '{left}'")

    skill_at = text.find("Skills")
    experience_at = text.find("Experience")
    skills_block = text[skill_at:experience_at]
    for label, value in [
        ("Languages:", "Python"),
        ("Backend:", "FastAPI"),
        ("Cloud and DevOps:", "AWS"),
        ("Data:", "PostgreSQL"),
        ("Platform:", "Dapr"),
    ]:
        label_at = skills_block.find(label)
        value_at = skills_block.find(value, label_at)
        if label_at < 0 or value_at < 0 or value_at - label_at > 40:
            raise SystemExit(f"{source} split skill '{label}' from '{value}'")


def assert_docx_structure(path: Path) -> None:
    doc = Document(str(path))
    if doc.tables:
        raise SystemExit("DOCX contains tables, which ATS parsers can scramble")
    texts = [p.text for p in doc.paragraphs]
    joined = "\n".join(texts)
    assert_ats_text(joined, "DOCX")
    if any(not p.text.strip() for p in doc.paragraphs):
        raise SystemExit("DOCX contains empty spacer paragraphs")
    if any("\t" in p.text for p in doc.paragraphs):
        raise SystemExit("DOCX still uses tab-aligned fields")
    headers = [p.text for section in doc.sections for p in section.header.paragraphs if p.text.strip()]
    footers = [p.text for section in doc.sections for p in section.footer.paragraphs if p.text.strip()]
    if headers or footers:
        raise SystemExit("DOCX uses header/footer fields")


def assert_pdf_pages(path: Path) -> None:
    page1 = pdf_text_page(path, 1)
    page2 = pdf_text_page(path, 2)
    if "Klosiq" not in page1 or "Retyre" not in page1 or "Headlamp" not in page1:
        raise SystemExit("PDF page 1 is missing the full Nuage role")
    if "Chetu India Pvt Ltd" not in page2 or "CRS Application" not in page2 or "SGPA 8.4 / 10" not in page2:
        raise SystemExit("PDF page 2 is missing Chetu, CRS, or Education")
    if "Chetu India Pvt Ltd" in page1:
        raise SystemExit("PDF page 1 spilled into Chetu")


def assert_docx_pages(path: Path) -> None:
    out_dir = Path("/tmp/resume-docx-ats")
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / "Paresh_Tripathy_Resume.pdf"
    subprocess.check_call(
        ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    pages = int(
        subprocess.check_output(["pdfinfo", str(pdf_path)], text=True)
        .split("Pages:")[1]
        .splitlines()[0]
        .strip()
    )
    if pages != 2:
        raise SystemExit(f"DOCX converted to {pages} pages, expected 2")
    page1 = pdf_text_page(pdf_path, 1)
    page2 = pdf_text_page(pdf_path, 2)
    if "Klosiq" not in page1 or "Retyre" not in page1 or "Headlamp" not in page1:
        raise SystemExit("DOCX page 1 is missing the full Nuage role")
    if "Chetu India Pvt Ltd" not in page2 or "CRS Application" not in page2 or "SGPA 8.4 / 10" not in page2:
        raise SystemExit("DOCX page 2 is missing Chetu, CRS, or Education")
    if "Chetu India Pvt Ltd" in page1 or "Retyre" in page2:
        raise SystemExit("DOCX page break split Nuage or started Chetu on page 1")


def pdf_text_page(path: Path, page: int) -> str:
    return subprocess.check_output(
        ["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(path), "-"],
        text=True,
    )


def main() -> None:
    data = load_resume()
    walk_ascii(data)
    pdf_name = "Paresh_Tripathy_Resume.pdf"
    docx_name = "Paresh_Tripathy_Resume.docx"
    pdf_path = DESKTOP / pdf_name
    docx_path = DESKTOP / docx_name
    pages = build_pdf(data, pdf_path)
    build_docx(data, docx_path)
    shutil.copy2(pdf_path, PUBLIC / "resume.pdf")
    shutil.copy2(docx_path, PUBLIC / docx_name)
    if pages != 2:
        raise SystemExit(f"Expected a 2-page ATS resume, got {pages} pages")
    for mode in ("default", "raw", "layout"):
        text = pdf_text(pdf_path, mode)
        bad = sorted({c for c in text if ord(c) > 127})
        if bad:
            raise SystemExit(f"PDF extract has non-ASCII: {bad}")
        assert_ats_text(text, f"PDF/{mode}")
    try:
        from pdfminer.high_level import extract_text as miner_text

        assert_ats_text(miner_text(str(pdf_path)), "PDF/pdfminer")
    except ImportError:
        pass
    assert_pdf_pages(pdf_path)
    assert_docx_structure(docx_path)
    assert_docx_pages(docx_path)
    print(f"pages={pages} pdf={pdf_path.stat().st_size} docx={docx_path.stat().st_size}")


if __name__ == "__main__":
    main()
