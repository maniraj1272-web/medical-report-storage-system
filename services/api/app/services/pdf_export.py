from __future__ import annotations

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _wrap_text(val: Any) -> str:
    if val is None:
        return "—"
    return str(val).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_health_passport_pdf(content: dict[str, Any], references: list[dict[str, Any]], verification_status: str) -> bytes:
    """Generate a printable, source-linked AI Health Passport PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("MBTitle", parent=styles["Heading1"], textColor=colors.HexColor("#0f766e"), fontSize=18, spaceAfter=4)
    h2_style = ParagraphStyle("MBH2", parent=styles["Heading2"], textColor=colors.HexColor("#0f172a"), fontSize=12, spaceBefore=12, spaceAfter=4)
    small_style = ParagraphStyle("MBSmall", parent=styles["Normal"], fontSize=8.5, leading=11, textColor=colors.HexColor("#334155"))
    warn_style = ParagraphStyle("MBWarn", parent=styles["Normal"], fontSize=8, leading=10.5, textColor=colors.HexColor("#92400e"))

    ov = content.get("patient_overview", {})
    story = [
        Paragraph("Medical Report Storage System — AI Health Passport", title_style),
        Paragraph(
            f"<b>Patient:</b> {_wrap_text(ov.get('full_name'))} &nbsp;|&nbsp; "
            f"<b>Medical ID:</b> {_wrap_text(ov.get('medical_id'))} &nbsp;|&nbsp; "
            f"<b>Blood Group:</b> {_wrap_text(ov.get('blood_group'))} ({_wrap_text(ov.get('blood_group_status'))})<br/>"
            f"<b>Status:</b> {_wrap_text(verification_status.replace('_', ' ').title())} &nbsp;|&nbsp; "
            f"<b>Authorized Documents:</b> {_wrap_text(content.get('authorized_document_count', 0))} &nbsp;|&nbsp; "
            f"<b>Generated:</b> {_wrap_text(str(content.get('generated_at', ''))[:19])} UTC",
            small_style,
        ),
        Spacer(1, 8),
        Paragraph(f"<b>SAFETY NOTICE:</b> {_wrap_text(content.get('safety_disclaimer', ''))}", warn_style),
        Spacer(1, 6),
    ]

    def add_table(title: str, headers: list[str], rows: list[list[str]]):
        story.append(Paragraph(title, h2_style))
        if not rows:
            story.append(Paragraph("None documented in authorized records.", small_style))
            return
        data = [[Paragraph(f"<b>{h}</b>", small_style) for h in headers]]
        for r in rows:
            data.append([Paragraph(_wrap_text(c), small_style) for c in r])
        tbl = Table(data, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ccfbf1")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(tbl)

    add_table(
        "Documented Conditions",
        ["Condition", "Status", "Verification", "Source"],
        [[c.get("name"), c.get("status"), c.get("verification_status"), c.get("source_title")] for c in content.get("documented_conditions", [])],
    )
    add_table(
        "Known Allergies",
        ["Substance", "Reaction", "Severity", "Source"],
        [[a.get("substance"), a.get("reaction"), a.get("severity"), a.get("source_title")] for a in content.get("known_allergies", [])],
    )
    add_table(
        "Current Recorded Medications",
        ["Medicine", "Dosage", "Frequency", "Source"],
        [[m.get("medicine_name"), m.get("dosage"), m.get("frequency"), m.get("hospital_name")] for m in content.get("current_medications", [])],
    )
    add_table(
        "Recent Laboratory Results",
        ["Test", "Value", "Reference Range", "Date / Source"],
        [
            [l.get("test_name"), f"{l.get('value')} {l.get('unit') or ''}", l.get("reference_range"), f"{l.get('measured_at')} ({l.get('source_hospital')})"]
            for l in content.get("recent_laboratory_results", [])
        ],
    )
    add_table(
        "Source Evidence References",
        ["Section", "Statement", "Verification"],
        [[r.get("section_name"), r.get("statement"), r.get("verification_status")] for r in references[:25]],
    )

    doc.build(story)
    return buf.getvalue()


def generate_expenses_pdf(patient_name: str, medical_id: str, total_inr: float, expenses: list[dict[str, Any]], policies: list[dict[str, Any]]) -> bytes:
    """Generate a printable healthcare expense & claim checklist PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("ExpTitle", parent=styles["Heading1"], textColor=colors.HexColor("#0f766e"), fontSize=16, spaceAfter=6)
    small_style = ParagraphStyle("ExpSmall", parent=styles["Normal"], fontSize=9, leading=12)

    story = [
        Paragraph("Medical Report Storage System — Healthcare Expense Summary", title_style),
        Paragraph(f"<b>Patient:</b> {_wrap_text(patient_name)} ({_wrap_text(medical_id)}) &nbsp;|&nbsp; <b>Total Spend:</b> INR {total_inr:,.2f}", small_style),
        Spacer(1, 10),
    ]

    data = [["Date", "Category", "Provider", "Description", "Amount (INR)"]]
    for e in expenses:
        data.append([
            _wrap_text(e.get("expense_date")),
            _wrap_text(e.get("category")),
            _wrap_text(e.get("provider_name")),
            _wrap_text(e.get("description")),
            f"{float(e.get('amount_inr', 0)):,.2f}",
        ])
    tbl = Table(data, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#94a3b8")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (4, 1), (4, -1), "RIGHT"),
            ]
        )
    )
    story.append(tbl)

    if policies:
        story.append(Spacer(1, 12))
        story.append(Paragraph("<b>Recorded Insurance Policies (Never submitted automatically)</b>", small_style))
        for p in policies:
            story.append(
                Paragraph(
                    f"• {_wrap_text(p.get('provider_name'))} — {_wrap_text(p.get('policy_type'))} ({_wrap_text(p.get('policy_number_masked'))}), Sum Insured: INR {float(p.get('sum_insured_inr', 0)):,.2f}",
                    small_style,
                )
            )

    doc.build(story)
    return buf.getvalue()
