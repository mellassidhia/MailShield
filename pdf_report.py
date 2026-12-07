import html
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# ---------------------------------------------------------------
# 1. Colors and text styles
# ---------------------------------------------------------------

DECISION_COLORS = {
    "ACCEPTED": colors.HexColor("#16a34a"),
    "SUSPICIOUS": colors.HexColor("#d97706"),
    "QUARANTINE": colors.HexColor("#dc2626"),
}
DECISION_TEXT = {
    "ACCEPTED": "The email can go to the inbox.",
    "SUSPICIOUS": "Be careful with this email.",
    "QUARANTINE": "The email is blocked and its links are blacklisted.",
}

styles = getSampleStyleSheet()
title_style = ParagraphStyle("title", parent=styles["Title"], textColor=colors.HexColor("#312e81"), alignment=0)
heading_style = ParagraphStyle("heading", parent=styles["Heading3"], textColor=colors.HexColor("#4f46e5"), spaceBefore=14)
text_style = styles["BodyText"]
link_style = ParagraphStyle("link", parent=styles["Code"], fontSize=8, leading=10)

# ---------------------------------------------------------------
# 2. Build the PDF of one analysis
# ---------------------------------------------------------------


def safe(text):
    return html.escape(str(text))


def make_pdf(result, thresholds):
    decision = result["decision"]
    color = DECISION_COLORS[decision]

    story = [
        Paragraph("MailShield analysis report", title_style),
        Paragraph(datetime.now().strftime("Generated on %Y-%m-%d at %H:%M:%S"), text_style),
        Spacer(1, 0.5 * cm),
    ]

    summary = Table(
        [
            ["From", Paragraph(safe(result["sender"]), text_style)],
            ["Subject", Paragraph(safe(result["subject"]), text_style)],
            ["Risk score", f"{result['score_percent']}%"],
            ["Decision", decision],
            ["Analysis time", f"{result['analysis_ms']} ms"],
        ],
        colWidths=[3.5 * cm, 13 * cm],
    )
    summary.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#6b7280")),
                ("TEXTCOLOR", (1, 3), (1, 3), color),
                ("FONTNAME", (1, 3), (1, 3), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story += [summary, Spacer(1, 0.3 * cm), Paragraph(DECISION_TEXT[decision], text_style)]

    story.append(Paragraph("Thresholds used", heading_style))
    story.append(
        Paragraph(
            f"Suspicious from {thresholds['suspect'] * 100:.0f}%, quarantine from {thresholds['quarantine'] * 100:.0f}%.",
            text_style,
        )
    )

    story.append(Paragraph("Clues found", heading_style))
    if result["clues"]:
        for clue in result["clues"]:
            story.append(Paragraph("- " + safe(clue), text_style))
    else:
        story.append(Paragraph("No rule-based clue found. The score comes mainly from the wording of the email.", text_style))

    story.append(Paragraph("Links in the email", heading_style))
    if result["links"]:
        for link in result["links"]:
            story.append(Paragraph(safe(link), link_style))
    else:
        story.append(Paragraph("No link found.", text_style))
    for link in result["blocked_links"]:
        story.append(Paragraph("Blocked link (already in the blacklist): " + safe(link), text_style))
    for link in result["new_blacklisted_links"]:
        story.append(Paragraph("Added to the blacklist: " + safe(link), text_style))

    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm).build(story)
    return buffer.getvalue()

# ---------------------------------------------------------------
# 3. Build the PDF of a batch analysis
# ---------------------------------------------------------------


def make_batch_pdf(batch_results, thresholds):
    small_style = ParagraphStyle("small", parent=text_style, fontSize=8, leading=10)

    story = [
        Paragraph("MailShield batch analysis report", title_style),
        Paragraph(datetime.now().strftime("Generated on %Y-%m-%d at %H:%M:%S"), text_style),
        Paragraph(
            f"Thresholds: suspicious from {thresholds['suspect'] * 100:.0f}%, "
            f"quarantine from {thresholds['quarantine'] * 100:.0f}%.",
            text_style,
        ),
        Paragraph("Summary", heading_style),
    ]

    summary = [["Emails analyzed", len(batch_results)]]
    for decision in ["ACCEPTED", "SUSPICIOUS", "QUARANTINE"]:
        summary.append([decision.capitalize(), int((batch_results["decision"] == decision).sum())])
    summary_table = Table(summary, colWidths=[5 * cm, 3 * cm])
    summary_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(summary_table)

    story.append(Paragraph("Results (highest risk first)", heading_style))
    rows = [["File", "Subject", "Score", "Decision"]]
    row_colors = []
    sorted_results = batch_results.sort_values("score_percent", ascending=False)
    for number, (_, row) in enumerate(sorted_results.iterrows(), start=1):
        rows.append(
            [
                Paragraph(safe(row["file"]), small_style),
                Paragraph(safe(row["subject"][:90]), small_style),
                f"{row['score_percent']}%",
                row["decision"],
            ]
        )
        row_colors.append(("TEXTCOLOR", (3, number), (3, number), DECISION_COLORS[row["decision"]]))

    table = Table(rows, colWidths=[4.2 * cm, 7.3 * cm, 1.8 * cm, 2.7 * cm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (3, 1), (3, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#e5e7eb")),
            ]
            + row_colors
        )
    )
    story.append(table)

    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm).build(story)
    return buffer.getvalue()