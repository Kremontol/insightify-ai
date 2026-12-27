"""In-memory exports for the current Review History selection."""
from collections import Counter
from datetime import date
from html import escape
from io import BytesIO
from pathlib import Path
from statistics import mean

COLUMNS = ("Date", "Review", "Theme", "Sentiment", "Score / 10", "Recommendation", "Aspects")
METRICS = ("Reviews", "Positive", "Neutral", "Negative", "Avg. score / 10")


def summary(rows):
    days = [r[0] for r in rows if r[0] != "Unknown"]
    period = "Dates unavailable"
    if days:
        period = min(days) + " to " + max(days)
        if len(days) < len(rows):
            period += f"  +  {len(rows) - len(days)} undated"
    counts = Counter(r[3] for r in rows)
    scores = [r[4] for r in rows if r[4] is not None]
    return period, [len(rows), *(counts[k] for k in METRICS[1:4]),
                    round(mean(scores), 1) if scores else "N/A"]


def excel_report(rows):
    from xlsxwriter import Workbook

    output = BytesIO()
    period, values = summary(rows)
    with Workbook(output, {"in_memory": True, "strings_to_formulas": False,
                           "strings_to_urls": False}) as book:
        title = book.add_format({"bold": True, "font_size": 15, "bg_color": "#191919",
                                 "font_color": "white", "valign": "vcenter"})
        head = book.add_format({"bold": True, "bg_color": "#E9EDF0", "valign": "vcenter"})
        body = book.add_format({"text_wrap": True, "valign": "top", "bottom": 1,
                                "bottom_color": "#E3E6EA"})
        overview = book.add_worksheet("Summary")
        overview.hide_gridlines(2)
        overview.set_column(0, 4, 19)
        overview.merge_range("A1:E1", "  Insightify AI   /   Review summary", title)
        overview.set_row(0, 34)
        overview.merge_range("A3:E3", "Review dates: " + period)
        overview.write_row(4, 0, METRICS, head)
        overview.write_row(5, 0, values)
        overview.write_row(7, 0, ["Theme", "Reviews"], head)
        overview.set_column(0, 0, 35)
        for i, pair in enumerate(Counter(r[2] for r in rows).most_common(), 8):
            overview.write_row(i, 0, pair, body)
        sheet = book.add_worksheet("Review details")
        sheet.hide_gridlines(2)
        sheet.freeze_panes(1, 1)
        sheet.write_row(0, 0, COLUMNS, head)
        sheet.set_row(0, 26)
        for i, width in enumerate([16, 58, 24, 18, 16, 46, 32]):
            sheet.set_column(i, i, width)
        for i, row in enumerate(rows, 1):
            sheet.write_row(i, 0, row, body)
        sheet.autofilter(0, 0, len(rows), len(COLUMNS) - 1)
    return output.getvalue()


def pdf_report(rows):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, Table

    normal, bold, logo = "Helvetica", "Helvetica-Bold", "Times-Bold"
    for root, regular, heavy in [
        (Path("C:/Windows/Fonts"), "arial.ttf", "arialbd.ttf"),
        (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
    ]:
        if (root / regular).exists() and (root / heavy).exists():
            normal, bold = "ReportRegular", "ReportBold"
            pdfmetrics.registerFont(TTFont(normal, str(root / regular)))
            pdfmetrics.registerFont(TTFont(bold, str(root / heavy)))
            if (root / "georgiab.ttf").exists():
                logo = "ReportLogo"
                pdfmetrics.registerFont(TTFont(logo, str(root / "georgiab.ttf")))
            break

    width, height = A4
    margin = 36
    inner = width - 2 * margin
    ink, gray, line = "#161719", "#575F69", "#DADDE1"
    period, values = summary(rows)
    issued = date.today().strftime("%d %b %Y")
    themes = Counter(r[2] for r in rows)
    issues = Counter(r[2] for r in rows if r[3] == "Negative")
    top = issues.most_common(1)
    priority = f"{top[0][0]} ({top[0][1]})" if top else "No negative reviews"

    def para(text, size=9, strong=False, color=ink, align=0):
        style = ParagraphStyle("cell", fontName=bold if strong else normal,
                               fontSize=size, leading=size * 1.35, alignment=align,
                               textColor=colors.HexColor(color))
        return Paragraph(escape(" ".join(str(text).split())), style)

    def decorate(canvas, doc):
        y = height - 64
        canvas.setFillColor(ink)
        canvas.roundRect(margin, y, 30, 30, 3, fill=1, stroke=0)
        canvas.setFillColor("white")
        canvas.setFont(logo, 19)
        canvas.drawCentredString(margin + 15, y + 8, "i.")
        canvas.setFillColor(ink)
        canvas.setFont(bold, 17)
        canvas.drawString(75, y + 9, "Insightify")
        canvas.setFillColor(gray)
        canvas.setFont(bold, 13)
        canvas.drawString(79 + pdfmetrics.stringWidth("Insightify", bold, 17), y + 9, "AI")
        canvas.setFont(bold, 9)
        canvas.drawRightString(width - margin, y + 17, "CUSTOMER REVIEW REPORT")
        canvas.setFont(normal, 9)
        canvas.drawRightString(width - margin, y + 3, "Generated " + issued)
        canvas.setStrokeColor(line)
        canvas.line(margin, y - 12, width - margin, y - 12)
        canvas.line(margin, 40, width - margin, 40)
        canvas.drawString(margin, 24, "Insightify AI    /    Review History")
        canvas.drawRightString(width - margin, 24, f"Page {doc.page} of {pages}")

    grid = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF0F2")),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor(line)),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor(line)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]
    data = [[para(t, 8, True) for t in ("DATE", "REVIEW & RECOMMENDATION", "THEME", "SENTIMENT", "SCORE")]]
    for day, review, theme, sentiment, score, suggestion, _ in rows:
        detail = [para(review)]
        if suggestion:
            detail.extend([Spacer(1, 3), para("Action: " + suggestion, 8, color=gray)])
        tone = {"Positive": "#217653", "Neutral": "#86590F", "Negative": "#AE4141"}
        data.append([para(day, 8), detail, para(theme, 8),
                     para(sentiment, 8, True, tone.get(sentiment, ink)),
                     para(f"{score}/10" if score is not None else "N/A", 8, True)])

    # Count pages with the same layout so wrapped rows have accurate footers.
    pages = 0
    for _ in range(2):
        output = BytesIO()
        doc = SimpleDocTemplate(output, pagesize=A4, topMargin=84, bottomMargin=48,
                                leftMargin=30, rightMargin=30, title="Insightify AI | Review summary")
        story = [
            Table([[ [para("REVIEW DATES", 8, True, gray), para(period, 10)],
                     [para("MOST NEGATIVE REVIEWS BY THEME", 8, True, gray), para(priority, 10)] ]],
                  colWidths=[inner/2]*2, style=[("LINEAFTER", (0, 0), (0, 0), 0.6, colors.HexColor(line)),
                                               ("LEFTPADDING", (1, 0), (1, 0), 16)]),
            Spacer(1, 18), para("REVIEW SUMMARY", 13, True, align=1),
            para(f"{len(themes)} distinct themes in this selection", 9, color=gray, align=1),
            Spacer(1, 10),
            Table([[para(k.upper(), 8, True, align=1) for k in METRICS],
                   [para(v, 12, True, align=1) for v in values]], colWidths=[inner/5]*5, style=grid),
            Spacer(1, 22), para("REVIEW DETAILS", 12, True, align=1), Spacer(1, 10),
            LongTable(data, colWidths=[62, inner-62-86-76-47, 86, 76, 47],
                      repeatRows=1, splitInRow=1, style=grid),
        ]
        doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
        pages = doc.page
    return output.getvalue()
