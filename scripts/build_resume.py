#!/usr/bin/env python3
"""Build ATS-safe PDF and DOCX resumes from public/content/resume.json."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer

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
TM = 0.52 * inch
BM = 0.48 * inch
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


def style(name: str, **kwargs) -> ParagraphStyle:
    base = dict(
        fontName="Helvetica",
        fontSize=10,
        leading=13.4,
        textColor=INK,
        alignment=TA_LEFT,
    )
    base.update(kwargs)
    return ParagraphStyle(name, **base)


S_NAME = style("name", fontName="Helvetica-Bold", fontSize=20, leading=24, alignment=TA_CENTER, textColor=NAVY)
S_TITLE = style("title", fontName="Helvetica-Bold", fontSize=10.5, leading=13.5, alignment=TA_CENTER, textColor=ACCENT)
S_CONTACT = style("contact", fontSize=9.2, leading=12.4, alignment=TA_CENTER, textColor=MUTED)
S_BODY = style("body", fontSize=10, leading=13.6)
S_SKILL = style("skill", fontSize=10, leading=13.4)
S_JOB = style("job", fontName="Helvetica-Bold", fontSize=10.4, leading=13.8, textColor=NAVY)
S_DATES = style("dates", fontSize=9.4, leading=12.6, textColor=MUTED)
S_PROJECT = style("project", fontName="Helvetica-Bold", fontSize=10, leading=13.2, textColor=INK)
S_BULLET = style("bullet", fontSize=9.8, leading=13.1, leftIndent=12, spaceAfter=1.4)


class SectionHeading(Flowable):
    def __init__(self, text: str):
        super().__init__()
        self.text = text

    def wrap(self, aw, ah):
        return CONTENT_W, 20

    def draw(self):
        c = self.canv
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(0, 7, self.text)
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.15)
        c.line(0, 2.5, 28, 2.5)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        c.line(28, 2.5, CONTENT_W, 2.5)


class LeftRight(Flowable):
    def __init__(self, left: str, right: str, lfont="Helvetica-Bold", size=10.2):
        super().__init__()
        self.left = left
        self.right = right
        self.lfont = lfont
        self.size = size

    def wrap(self, aw, ah):
        return CONTENT_W, self.size + 3.5

    def draw(self):
        c = self.canv
        c.setFillColor(NAVY)
        c.setFont(self.lfont, self.size)
        c.drawString(0, 2, self.left)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 9.4)
        c.drawRightString(CONTENT_W, 2, self.right)


class SkillRow(Flowable):
    LABEL_W = 118

    def __init__(self, label: str, value: str):
        super().__init__()
        self.label = f"{label}:"
        self.para = Paragraph(value, S_SKILL)

    def wrap(self, aw, ah):
        _, h = self.para.wrap(CONTENT_W - self.LABEL_W, ah)
        self.h = h
        return CONTENT_W, h + 3.2

    def draw(self):
        c = self.canv
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(0, self.h - 10.2, self.label)
        self.para.drawOn(c, self.LABEL_W, 3.2)


class BulletPara(Paragraph):
    def draw(self):
        super().draw()
        c = self.canv
        c.saveState()
        c.setFillColor(ACCENT)
        c.circle(3.1, self.height - self.style.leading * 0.48, 1.45, stroke=0, fill=1)
        c.restoreState()


def role_header(role: dict) -> list:
    left = f"{role['title']} | {role['company']} | {role['location']}"
    return [
        LeftRight(left, role["dates"]),
        Spacer(1, 2),
    ]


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
        Paragraph(data["name"], S_NAME),
        Paragraph(data["title"], S_TITLE),
        Spacer(1, 3),
        Paragraph(data["contact"], S_CONTACT),
        Paragraph(data["links"], S_CONTACT),
        Spacer(1, 8),
        SectionHeading("Summary"),
        Paragraph(data["summary"], S_BODY),
        Spacer(1, 8),
        SectionHeading("Skills"),
    ]
    for row in data["skills"]:
        story.append(SkillRow(row["label"], row["value"]))
    story.append(Spacer(1, 8))
    story.append(SectionHeading("Experience"))

    for i, role in enumerate(data["experience"]):
        block = role_header(role)
        if role.get("intro"):
            block.append(BulletPara(role["intro"], S_BULLET))
            block.append(Spacer(1, 3))
        for j, project in enumerate(role["projects"]):
            if j:
                block.append(Spacer(1, 4))
            block.append(Paragraph(project["name"], S_PROJECT))
            for bullet in project["bullets"]:
                block.append(BulletPara(bullet, S_BULLET))
        story.append(KeepTogether(block))
        if i == 0:
            story.append(PageBreak())
        elif i < len(data["experience"]) - 1:
            story.append(Spacer(1, 12))

    edu = data["education"]
    story.extend(
        [
            Spacer(1, 12),
            SectionHeading("Education"),
            LeftRight(edu["degree"], edu["dates"]),
            Paragraph(f"{edu['school']} | {edu['detail']}", S_DATES),
        ]
    )

    pages = {"n": 0}

    def count(canvas, _doc):
        pages["n"] = max(pages["n"], canvas.getPageNumber())

    doc.build(story, onFirstPage=count, onLaterPages=count)
    return pages["n"]


def set_run(run, size, bold=False, italic=False, color=None):
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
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
    p = add_para(doc, space_before=9, space_after=4)
    set_run(p.add_run(text), 11.5, bold=True, color="14284B")
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "C6C6C6")
    bdr.append(bottom)
    pPr.append(bdr)
    return p


def add_lr(doc, left: str, right: str, width, bold=True, size=10.5):
    p = add_para(doc, space_after=1)
    p.paragraph_format.tab_stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT)
    set_run(p.add_run(left), size, bold=bold, color="14284B" if bold else "1A1A1A")
    set_run(p.add_run(f"\t{right}"), 10, color="3F3F3F")
    return p


def add_bullet(doc, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.clear()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.left_indent = Inches(0.22)
    set_run(p.add_run(text), 10)
    return p


def build_docx(data: dict, dest: Path) -> None:
    doc = Document()
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11)
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)
    text_w = Inches(8.5 - 1.3)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    p = add_para(doc, space_after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run(data["name"]), 20, bold=True, color="14284B")
    p = add_para(doc, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run(data["title"]), 11, bold=True, color="0F62FE")
    p = add_para(doc, space_after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run(data["contact"]), 10, color="3F3F3F")
    p = add_para(doc, space_after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run("LinkedIn: linkedin.com/in/paresh-tripathy-9a3441256 | GitHub: github.com/paresh720538"), 10, color="3F3F3F")
    p = add_para(doc, space_after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_run(p.add_run("Portfolio: pareshtripathy.dev"), 10, color="3F3F3F")

    add_heading_docx(doc, "Summary")
    set_run(add_para(doc, space_after=2).add_run(data["summary"]), 10.5)

    add_heading_docx(doc, "Skills")
    for row in data["skills"]:
        p = add_para(doc, space_after=1.4)
        p.paragraph_format.left_indent = Inches(1.35)
        p.paragraph_format.first_line_indent = Inches(-1.35)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(1.35), WD_TAB_ALIGNMENT.LEFT)
        set_run(p.add_run(f"{row['label']}:"), 10.5, bold=True, color="14284B")
        set_run(p.add_run("\t" + row["value"]), 10.5)

    add_heading_docx(doc, "Experience")
    for i, role in enumerate(data["experience"]):
        if i == 1:
            br = add_para(doc, space_after=0)
            br.add_run().add_break(WD_BREAK.PAGE)
        add_lr(
            doc,
            f"{role['title']} | {role['company']} | {role['location']}",
            role["dates"],
            text_w,
        )
        if role.get("intro"):
            add_bullet(doc, role["intro"])
        for project in role["projects"]:
            heading = add_para(doc, space_before=3, space_after=1)
            heading.paragraph_format.keep_with_next = True
            set_run(heading.add_run(project["name"]), 10.5, bold=True)
            for bullet in project["bullets"]:
                add_bullet(doc, bullet)

    edu = data["education"]
    add_heading_docx(doc, "Education")
    add_lr(doc, edu["degree"], edu["dates"], text_w)
    set_run(add_para(doc, space_after=0).add_run(f"{edu['school']} | {edu['detail']}"), 10.5)

    doc.core_properties.title = "Paresh Tripathy Resume"
    doc.core_properties.author = "Paresh Tripathy"
    doc.save(str(dest))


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
    text = subprocess.check_output(["pdftotext", "-layout", str(pdf_path), "-"], text=True)
    bad = sorted({c for c in text if ord(c) > 127})
    if bad:
        raise SystemExit(f"PDF extract has non-ASCII: {bad}")
    print(f"pages={pages} pdf={pdf_path.stat().st_size} docx={docx_path.stat().st_size}")


if __name__ == "__main__":
    main()
