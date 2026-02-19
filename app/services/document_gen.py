"""Document generation service — creates DOCX and PDF from tailored resume data."""

import logging
from pathlib import Path
from datetime import datetime

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

from app.config import settings

logger = logging.getLogger(__name__)


def generate_docx(tailored_data: dict, filename: str) -> str:
    """
    Generate a DOCX resume from tailored data.
    Returns: file path to the generated DOCX.
    """
    settings.ensure_dirs()
    output_path = str(settings.OUTPUT_DIR / filename)

    doc = Document()

    # Styles
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)

    # Summary
    summary = tailored_data.get("summary", "")
    if summary:
        heading = doc.add_heading("Professional Summary", level=2)
        heading.runs[0].font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        p = doc.add_paragraph(summary)
        p.paragraph_format.space_after = Pt(12)

    # Skills
    skills = tailored_data.get("skills", [])
    if skills:
        heading = doc.add_heading("Skills", level=2)
        heading.runs[0].font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        p = doc.add_paragraph(" • ".join(skills))
        p.paragraph_format.space_after = Pt(12)

    # Experience
    experience = tailored_data.get("experience", [])
    if experience:
        heading = doc.add_heading("Experience", level=2)
        heading.runs[0].font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        for exp in experience:
            title_co = f"{exp.get('title', '')} — {exp.get('company', '')}"
            p = doc.add_paragraph()
            run = p.add_run(title_co)
            run.bold = True
            run.font.size = Pt(12)

            duration = exp.get("duration", "")
            if duration:
                p2 = doc.add_paragraph(duration)
                p2.paragraph_format.space_before = Pt(0)
                p2.runs[0].font.italic = True

            for bullet in exp.get("highlights", []):
                bp = doc.add_paragraph(bullet, style="List Bullet")
                bp.paragraph_format.space_before = Pt(2)
                bp.paragraph_format.space_after = Pt(2)

    # Projects
    projects = tailored_data.get("projects", [])
    if projects:
        heading = doc.add_heading("Projects", level=2)
        heading.runs[0].font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        for proj in projects:
            p = doc.add_paragraph()
            run = p.add_run(proj.get("name", ""))
            run.bold = True
            run.font.size = Pt(12)

            desc = proj.get("description", "")
            if desc:
                doc.add_paragraph(desc)

            techs = proj.get("technologies", [])
            if techs:
                tp = doc.add_paragraph(f"Technologies: {', '.join(techs)}")
                tp.runs[0].font.italic = True

    doc.save(output_path)
    logger.info(f"Generated DOCX: {output_path}")
    return output_path


def generate_pdf(tailored_data: dict, filename: str) -> str:
    """
    Generate a PDF resume from tailored data.
    Returns: file path to the generated PDF.
    """
    settings.ensure_dirs()
    output_path = str(settings.OUTPUT_DIR / filename)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    elements = []

    # Custom styles
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=14,
        spaceAfter=8,
        textColor="#333333",
    )

    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["Normal"],
        fontSize=10.5,
        spaceAfter=6,
        leading=14,
    )

    bold_style = ParagraphStyle(
        "CustomBold",
        parent=styles["Normal"],
        fontSize=11,
        spaceAfter=2,
        leading=14,
    )

    bullet_style = ParagraphStyle(
        "CustomBullet",
        parent=styles["Normal"],
        fontSize=10.5,
        spaceAfter=3,
        leftIndent=20,
        leading=13,
        bulletIndent=10,
    )

    # Summary
    summary = tailored_data.get("summary", "")
    if summary:
        elements.append(Paragraph("Professional Summary", heading_style))
        elements.append(Paragraph(summary, body_style))
        elements.append(Spacer(1, 10))

    # Skills
    skills = tailored_data.get("skills", [])
    if skills:
        elements.append(Paragraph("Skills", heading_style))
        elements.append(Paragraph(" • ".join(skills), body_style))
        elements.append(Spacer(1, 10))

    # Experience
    experience = tailored_data.get("experience", [])
    if experience:
        elements.append(Paragraph("Experience", heading_style))
        for exp in experience:
            title_text = f"<b>{exp.get('title', '')} — {exp.get('company', '')}</b>"
            elements.append(Paragraph(title_text, bold_style))

            duration = exp.get("duration", "")
            if duration:
                elements.append(Paragraph(f"<i>{duration}</i>", body_style))

            for bullet in exp.get("highlights", []):
                elements.append(Paragraph(f"• {bullet}", bullet_style))
            elements.append(Spacer(1, 6))

    # Projects
    projects = tailored_data.get("projects", [])
    if projects:
        elements.append(Paragraph("Projects", heading_style))
        for proj in projects:
            elements.append(Paragraph(f"<b>{proj.get('name', '')}</b>", bold_style))
            desc = proj.get("description", "")
            if desc:
                elements.append(Paragraph(desc, body_style))
            techs = proj.get("technologies", [])
            if techs:
                elements.append(
                    Paragraph(f"<i>Technologies: {', '.join(techs)}</i>", body_style)
                )
            elements.append(Spacer(1, 6))

    doc.build(elements)
    logger.info(f"Generated PDF: {output_path}")
    return output_path
