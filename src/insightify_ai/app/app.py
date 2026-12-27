import csv
import io
from datetime import date
import re
from collections import Counter
from html import escape as esc
from pathlib import Path

import requests
import streamlit as st

from insightify_ai.database import database as db
from insightify_ai.app.reports import excel_report, pdf_report

API_URL = "http://127.0.0.1:8000/analyze"
MAX_REVIEW_LEN = 1000
HISTORY_PAGE_SIZE = 20

NAV = ["Analyze Reviews", "Dashboard", "Review History"]
SENTIMENTS = ["positif", "netral", "negatif"]
SENT = {
    "positif": {"label": "Positive", "bg": "#e8f7ee", "fg": "#256448", "dot": "#39ad80", "badge": "green"},
    "netral": {"label": "Neutral", "bg": "#fff6e4", "fg": "#765019", "dot": "#e4ae52", "badge": "orange"},
    "negatif": {"label": "Negative", "bg": "#fff0ef", "fg": "#913e3c", "dot": "#e6817f", "badge": "red"},
}
ACCENT = "#2e9871"

<<<<<<< Updated upstream
st.set_page_config(page_title="Insightify AI", page_icon="📊", layout="wide")
init_db()
THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, .stApp, [class*="css"], button, input, textarea {
    font-family: 'Inter', 'Source Sans Pro', sans-serif;
}
.stApp { background: #f4f6fa; color: #1f2937; }
header[data-testid="stHeader"], #MainMenu, footer { display: none; }
[data-testid="stMainBlockContainer"] { max-width: 920px; padding: 1.2rem 1rem 4rem; }
[data-testid="stVerticalBlock"] { gap: 1.1rem; }
html,
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    scrollbar-gutter: stable;
}
.stApp input::placeholder,
.stApp textarea::placeholder {
    color: #7b8494 !important;
    -webkit-text-fill-color: #7b8494 !important;
    opacity: 1 !important;
}

.stApp input,
.stApp textarea {
    color: #1f2937 !important;
    -webkit-text-fill-color: #1f2937 !important;
    caret-color: #1f2937 !important;
}

.stApp [data-testid="stWidgetLabel"] p {
    color: #1f2937 !important;
}
.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] p {
    color: #4b5563 !important;
    opacity: 1 !important;
}

/* ---- navbar */
.st-key-navbar {
    background: #fff; border-radius: 16px; padding: 0.8rem 1.3rem;
    box-shadow: 0 1px 3px rgba(16,24,40,.06), 0 4px 16px rgba(16,24,40,.04);
}
.st-key-navbar [data-testid="stMarkdownContainer"] p { margin: 0; }
.st-key-navbar [data-testid="stWidgetLabel"] { display: none; }
.logo { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 1.3rem; margin-bottom: 15px}
.logo-ic { width: 34px; height: 34px; border-radius: 9px; background: #dbeafe;
           display: inline-flex; align-items: center; justify-content: center; font-size: 1rem;}
.logo b { color: #2563eb; font-weight: 700; }
.st-key-nav { align-self: flex-end; }
.st-key-navbar div[role="radiogroup"] { gap: 4px; background: transparent; border: none; padding: 0; }
.st-key-navbar button[data-variant="segmented_control"] {
    background: transparent; border: none; box-shadow: none; border-radius: 9px;
    font-weight: 600; color: #4b5563; padding: 0.45rem 1rem;
}
.st-key-navbar button[data-variant="segmented_control"]:hover { background: #f3f4f6; }
.st-key-navbar button[data-variant="segmented_control"][aria-checked="true"] {
    background: #eff6ff; color: #2563eb;
}
.st-key-navbar button[data-variant="segmented_control"] p { font-weight: 600; }

/* ---- page title */
.page-title { text-align: center; font-size: 1.9rem; font-weight: 700; margin: 1.1rem 0 0; }
.page-sub { text-align: center; color: #6b7280; margin: -0.4rem 0 0.6rem; }

/* ---- cards */
[class*="st-key-card"] {
    background: #fff; border-radius: 16px; padding: 1.1rem 1.4rem 1.3rem;
    box-shadow: 0 1px 3px rgba(16,24,40,.06), 0 4px 16px rgba(16,24,40,.04);
}
[data-testid="stColumn"]:has([class*="st-key-card"]) > div,
[data-testid="stColumn"]:has([class*="st-key-card"]) > div > [data-testid="stVerticalBlock"],
[data-testid="stColumn"] [class*="st-key-card"] { height: 100%; }
.card-head {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 1.2rem; font-weight: 600; padding-bottom: 0.75rem;
    border-bottom: 1px solid #eef0f4; margin-bottom: 0.9rem;
}
.card-head .side { font-size: 0.8rem; font-weight: 400; color: #6b7280; }
.strip { display: flex; justify-content: space-between; align-items: center; }
.strip b { font-size: 1.05rem; font-weight: 600; }
.strip span { color: #6b7280; font-size: 0.82rem; }
.st-key-card_strip { padding: 1rem 1.4rem !important; min-height: 56px; }
.st-key-card_strip [data-testid="stMarkdownContainer"] { margin: 0; }

/* ---- inner panels */
.st-key-inner_tint, .st-key-inner_out { min-height: 300px; }
.st-key-inner_tint {
    background: linear-gradient(135deg, #eff6ff 0%, #f8fafc 100%);
    border: 1px solid #dbeafe; border-radius: 14px; padding: 1rem;
}
.st-key-inner_out { border: 1px solid #e5e7eb; border-radius: 14px; padding: 1rem; }
.inner-title { font-weight: 600; font-size: 0.95rem; margin-bottom: 0.3rem; }
.stat-box {
    display: flex; justify-content: space-around; background: #fff; border-radius: 12px;
    padding: 1.1rem 0.5rem; margin-bottom: 1rem; box-shadow: 0 1px 3px rgba(16,24,40,.06);
}
.stat { text-align: center; }
.stat + .stat { border-left: 1px solid #eef0f4; padding-left: 2rem; margin-left: 1rem; }
.lbl { color: #6b7280; font-size: 0.78rem; }
.val { font-size: 1.9rem; font-weight: 700; line-height: 1.25; }
.val.accent { color: #2563eb; }
.val .unit { font-size: 0.8rem; font-weight: 400; color: #6b7280; }
.val.sm { font-size: 1.15rem; padding-top: 0.25rem; }

/* ---- donut */
.donut-wrap { display: flex; flex-direction: column; align-items: center; padding: 1.1rem 0 0.4rem; }
.donut { width: 170px; height: 170px; border-radius: 50%; display: flex; align-items: center; justify-content: center; }
.donut-hole { width: 108px; height: 108px; border-radius: 50%; background: #fff;
              display: flex; flex-direction: column; align-items: center; justify-content: center; }
.donut-hole .val { font-size: 1.7rem; }

/* ---- sentiment bars */
.bar-row { display: flex; align-items: center; gap: 10px; margin: 11px 0; font-size: 0.85rem; }
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex: none; }
.bar-lbl { width: 62px; color: #4b5563; }
.bar-track { flex: 1; height: 7px; background: #eceff3; border-radius: 99px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 99px; }
.pct { width: 40px; text-align: right; font-weight: 500; }

/* ---- aspect stacked bars */
.asp-row { display: flex; align-items: center; gap: 14px; margin: 13px 0; font-size: 0.88rem; }
.asp-name { width: 130px; color: #374151; font-weight: 500; }
.stack { flex: 1; display: flex; height: 10px; border-radius: 99px; overflow: hidden; background: #eceff3; }
.stack > div { height: 100%; }
.asp-n { width: 70px; text-align: right; color: #6b7280; font-size: 0.8rem; }
.legend { display: flex; gap: 14px; font-size: 0.78rem; color: #6b7280; font-weight: 400; }
.legend span { display: inline-flex; align-items: center; gap: 6px; }

/* ---- list rows (complaints / themes) */
.list-row { display: flex; align-items: center; gap: 14px; border-radius: 12px; padding: 13px 16px; margin-bottom: 10px; }
.rank { color: #6b7280; font-size: 0.8rem; width: 14px; flex: none; }
.row-main { flex: 1; min-width: 0; }
.row-title { font-weight: 600; font-size: 0.92rem; }
.row-sub { color: #6b7280; font-size: 0.78rem; margin-top: 2px; }
.pill { border: 1px solid #e5e7eb; background: #fff; border-radius: 99px; padding: 2px 11px;
        font-size: 0.8rem; color: #4b5563; white-space: nowrap; flex: none; }
.alert-ic { width: 20px; height: 20px; border: 1.5px solid #f04438; color: #f04438; border-radius: 50%;
            text-align: center; font-size: 0.7rem; line-height: 17px; font-weight: 700; flex: none; }
.empty { color: #6b7280; padding: 1.2rem 0; text-align: center; }

/* ---- analysis result */
.review-quote { font-size: 0.95rem; color: #374151; font-style: italic; margin-bottom: 1rem; }
.tiles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.tile { background: linear-gradient(135deg, #eff6ff, #f8fafc); border: 1px solid #dbeafe;
        border-radius: 12px; padding: 0.9rem 1rem; }
.sec-lbl { font-weight: 600; font-size: 0.9rem; margin: 1.1rem 0 0.55rem; }
.chip { display: inline-flex; align-items: center; gap: 7px; border-radius: 99px; padding: 4px 13px;
        font-size: 0.82rem; font-weight: 500; margin: 0 6px 6px 0; }
.reco { background: #eff6ff; border-left: 4px solid #2563eb; border-radius: 10px;
        padding: 0.85rem 1rem; font-size: 0.92rem; color: #1e3a8a; }
.reco-t { font-weight: 600; margin-bottom: 0.25rem; }

/* ---- inputs, buttons, expander */
.stTextArea textarea, .stTextInput input, div[data-baseweb="select"] > div {
    border-radius: 10px; background: #fff; border: 1px solid #e5e7eb;
}
button[data-testid="stBaseButton-primary"] {
    background: #2563eb; border: none; border-radius: 10px; padding: 0.5rem 1.5rem; font-weight: 600;
}
button[data-testid="stBaseButton-primary"]:hover { background: #1d4ed8; }
[data-testid="stExpander"] {
    background: #fff; border: none; border-radius: 14px;
    box-shadow: 0 1px 3px rgba(16,24,40,.06), 0 4px 16px rgba(16,24,40,.04);
}
[data-testid="stExpander"] details { border: none; border-radius: 14px; }
[data-testid="stExpander"] summary { padding: 0.9rem 1.1rem; background: transparent; }
[data-testid="stExpander"] summary:hover { background: #f8fafc; }
[data-testid="stExpanderDetails"] { padding: 0.2rem 1.1rem 1.2rem; }
</style>
"""
=======
st.set_page_config(page_title="Insightify AI", page_icon="🔍", layout="centered")
>>>>>>> Stashed changes


@st.cache_resource
def prepare_database(path: Path) -> None:
    db.init_db(path)


prepare_database(db.DB_FILE)

# ---------------------------------------------------------------- helpers
ASPECT_LABELS = {
    "pengiriman": "Delivery",
    "rasa": "Taste",
    "kualitas_produk": "Product Quality",
    "harga": "Price",
    "pelayanan": "Service",
    "kemasan": "Packaging",
    "porsi": "Portion Size",
    "kebersihan": "Cleanliness",
    "waktu_tunggu": "Wait Time",
    "lokasi": "Location",
    "lainnya": "Other",
}


def aspect_name(category: str) -> str:
    return ASPECT_LABELS.get(category, category.replace("_", " ").title())


def sentiment_name(value: str) -> str:
    return SENT.get(value, {}).get("label", value.capitalize())


def chip(sentiment: str, text: str | None = None) -> str:
    s = SENT.get(sentiment, SENT["netral"])
    return (
        f"<span class='chip' style='background:{s['bg']};color:{s['fg']}'>"
        f"<span class='dot' style='background:{s['dot']}'></span>"
        f"{esc(text or sentiment_name(sentiment))}</span>"
    )


def sentiment_table(label_counts: Counter[str], total: int) -> str:
    rows = "".join(
        "<tr>"
        f"<th scope='row'><span class='dot' style='background:{SENT[s]['dot']}'></span>"
        f"{sentiment_name(s)}</th>"
        f"<td>{label_counts[s]:,}</td><td>{label_counts[s] / total:.1%}</td>"
        "</tr>"
        for s in SENTIMENTS
    )
    return (
        "<table class='sentiment-table' aria-label='Sentiment breakdown'>"
        "<thead><tr><th scope='col'>Sentiment</th><th scope='col'>Reviews</th>"
        "<th scope='col'>Share</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def show_table(columns, rows, label: str) -> None:
    header = "".join(f"<th scope='col' role='columnheader'>{esc(column)}</th>" for column in columns)
    body = "".join(
        "<tr role='row'>"
        + "".join(
            "<td role='cell'>"
            f"<span class='report-cell-label' aria-hidden='true'>{esc(column)}</span>"
            f"{esc(str(value))}</td>"
            for column, value in zip(columns, row)
        ) + "</tr>"
        for row in rows
    )
    st.html(
        f"<table class='report-table' role='table' aria-label='{esc(label)}'>"
        f"<thead role='rowgroup'><tr role='row'>{header}</tr></thead>"
        f"<tbody role='rowgroup'>{body}</tbody></table>"
    )


def render_sentiment_chart(label_counts: Counter[str], total: int, chart_type: str) -> None:
    sentiments = list(reversed(SENTIMENTS))
    labels = [sentiment_name(sentiment) for sentiment in sentiments]
    rows = [
        {
            "sentiment": sentiment_name(sentiment),
            "count": label_counts[sentiment],
            "share": label_counts[sentiment] / total,
            "order": index,
        }
        for index, sentiment in enumerate(sentiments)
    ]
    color = {
        "field": "sentiment",
        "type": "nominal",
        "scale": {"domain": labels, "range": [SENT[s]["dot"] for s in sentiments]},
        "legend": None,
    }
    encoding = {
        "tooltip": [
            {"field": "sentiment", "type": "nominal", "title": "Sentiment"},
            {"field": "count", "type": "quantitative", "title": "Review count"},
            {"field": "share", "type": "quantitative", "title": "Share", "format": ".1%"},
        ],
    }
    if chart_type == "Doughnut":
        mark = {
            "type": "arc", "innerRadius": 52, "outerRadius": 76,
            "stroke": "#fff", "strokeWidth": 1.5,
        }
        encoding.update(
            theta={"field": "count", "type": "quantitative"},
            color=color,
            order={"field": "order", "type": "quantitative"},
        )
    else:
        encoding.update(
            x={"field": "sentiment", "type": "ordinal", "sort": labels,
               "axis": {"title": None, "labelAngle": 0}},
            y={"field": "count", "type": "quantitative", "title": "Review count",
               "axis": {"tickMinStep": 1}, "scale": {"zero": True}},
        )
        if chart_type == "Bar":
            mark = {"type": "bar"}
            encoding["color"] = color
        else:
            mark = {"type": "line", "point": True, "color": ACCENT}
            encoding["order"] = {"field": "order", "type": "quantitative"}

    chart = {"mark": mark, "encoding": encoding}
    if chart_type == "Doughnut":
        layers = [chart]
        for label, offset, size, weight, fill in (
            (f"{total:,}", -8, 27, 700, "#172b3a"),
            ("Reviews", 15, 13, 500, "#506373"),
        ):
            layers.append(
                {
                    "mark": {
                        "type": "text", "baseline": "middle", "align": "center",
                        "fontSize": size, "fontWeight": weight, "color": fill,
                        "aria": False,
                    },
                    "encoding": {
                        "x": {"value": {"expr": "width / 2"}},
                        "y": {"value": {"expr": f"height / 2 + ({offset})"}},
                        "text": {"value": label},
                    },
                }
            )
        chart = {"layer": layers}

    st.vega_lite_chart(
        rows,
        {
            "description": f"{chart_type} chart showing {total:,} reviews by sentiment.",
            **chart,
            "height": 168,
            "background": "transparent",
            "usermeta": {"embedOptions": {"renderer": "svg"}},
            "config": {
                "axis": {
                    "labelColor": "#424242", "titleColor": "#171717",
                    "labelFontSize": 13, "titleFontSize": 14,
                    "gridColor": "#e8e8e8", "domainColor": "#cccccc", "tickColor": "#cccccc",
                },
                "legend": {"labelColor": "#424242"},
                "view": {"stroke": None},
            },
        },
        width="stretch",
        theme=None,
    )


def details_html(r: dict) -> str:
    """Render analysis details for the review analysis and history pages."""
    tiles = (
        "<div class='tiles'>"
        f"<div class='tile'><div class='lbl'>Sentiment</div>"
        f"<div style='padding-top:0.55rem'>{chip(r['label'])}</div></div>"
        f"<div class='tile'><div class='lbl'>Customer Score</div>"
        f"<div class='val accent'>{r['score']}<span class='unit'> / 10</span></div></div>"
        f"<div class='tile'><div class='lbl'>Main Theme</div>"
        f"<div class='val sm'>{esc((r['theme'] or '-').capitalize())}</div></div>"
        "</div>"
    )
    if r["aspects"]:
        chips = "".join(
            chip(a["sentiment"], aspect_name(a["category"])) for a in r["aspects"]
        )
    else:
        chips = "<span class='row-sub'>No specific aspects were identified.</span>"
    return (
        tiles
        + f"<div class='sec-lbl'>Aspect Analysis</div>{chips}"
        + "<div class='sec-lbl'>AI Recommendation</div>"
        + f"<div class='reco'>{esc(r['suggestion'] or '-')}</div>"
    )


def call_api(text: str) -> dict:
    """Send one review to the API and report connection or response errors."""
    try:
        resp = requests.post(API_URL, json={"text": text}, timeout=60)
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Could not connect to the analysis API. Make sure FastAPI is running "
            "(`uvicorn insightify_ai.api.api:app --reload`)."
        )
    except requests.exceptions.Timeout:
        raise RuntimeError("The analysis API timed out.")

    if resp.status_code != 200:
        try:
            detail = resp.json().get("detail", resp.text)
        except ValueError:
            detail = resp.text
        raise RuntimeError(f"API error {resp.status_code}: {detail}")
    return resp.json()


def csv_reviews(upload, default_date):
    try:
        content = upload.getvalue().decode("utf-8-sig")
        try:
            delimiter = csv.Sniffer().sniff(content[:8192], delimiters=",;\t").delimiter
        except csv.Error:
            delimiter = ","
        reader = csv.reader(io.StringIO(content, newline=""), delimiter=delimiter, strict=True)
        headers = [name.strip() for name in next(reader, [])]
        if not headers or not all(headers) or len(set(headers)) != len(headers):
            st.error("Use a header row with unique, nonempty column names.")
            return []
        rows = [row for row in reader if any(value.strip() for value in row)]
    except (UnicodeDecodeError, csv.Error):
        st.error("Could not read this file. Check the CSV format and save it as UTF-8.")
        return []
    if not rows:
        st.warning("The CSV contains no reviews.")
        return []
    names = [h.casefold() for h in headers]
    text_index = next((i for i, h in enumerate(names) if h in
                       {"review", "reviews", "text", "ulasan", "comment", "feedback"}), 0)
    review_col = st.selectbox("Review column", headers, index=text_index)
    date_options = [h for h in headers if h != review_col]
    date_col = st.selectbox(
        "Date column", [None, *date_options],
        index=next((i for i, h in enumerate(date_options, 1)
                    if h.casefold() in {"date", "review_date", "tanggal"}), 0),
        format_func=lambda name: name or "Use the selected review date",
    )
    text_index = headers.index(review_col)
    date_index = headers.index(date_col) if date_col else None
    entries = []
    for number, row in enumerate(rows, 2):
        if len(row) != len(headers):
            st.error(f"CSV record {number} has the wrong number of columns.")
            return []
        review = row[text_index].strip()
        if not 2 <= len(review) <= MAX_REVIEW_LEN:
            st.error(f"Check record {number}. Reviews must contain 2–{MAX_REVIEW_LEN:,} characters.")
            return []
        raw = row[date_index].strip() if date_index is not None else ""
        try:
            day = date.fromisoformat(raw) if raw else default_date
        except ValueError:
            st.error(f"Invalid date in record {number}. Use YYYY-MM-DD.")
            return []
        entries.append((review, day.isoformat()))
    st.caption(f"{len(entries):,} reviews ready. Preview of the first {min(3, len(entries))}.")
    show_table(("Review", "Date"), entries[:3], "CSV review preview")
    return entries


def show_priorities(mentions, complaints):
    st.html("<h2 class='card-head'>Improvement Priorities</h2>")
    st.caption("Ranked by reviews reporting a problem, then by the negative share for that aspect.")
    if not complaints:
        st.info("No negative aspects recorded.")
        return
    ranked = sorted(complaints, key=lambda c: (
        -complaints[c], -complaints[c] / mentions[c], aspect_name(c)
    ))
    show_table(
        ("Rank", "Aspect", "Negative", "Reviews", "Negative share"),
        (
            (rank, aspect_name(c), complaints[c], mentions[c], f"{complaints[c] / mentions[c]:.1%}")
            for rank, c in enumerate(ranked, 1)
        ),
        "Improvement priorities by number and share of negative reviews",
    )


def show_monthly_themes(counts, review_total):
    st.html("<h2 class='card-head'>Monthly Review Themes</h2>")
    excluded = review_total - sum(counts.values())
    if excluded:
        st.caption(f"Excluded {excluded:,} reviews missing a date or theme.")
    if not counts:
        st.info("Analyze a dated review to start tracking monthly themes.")
        return
    totals = Counter()
    for (_, theme), count in counts.items():
        totals[theme] += count
    selected = st.multiselect("Themes to compare", sorted(totals),
                              default=[name for name, _ in totals.most_common(5)])
    if not selected:
        st.info("Select at least one theme.")
        return
    # Include empty months between the first and last dated reviews.
    first, last = min(counts)[0], max(counts)[0]
    year, month = map(int, first.split("-"))
    months = []
    while f"{year:04d}-{month:02d}" <= last:
        months.append(f"{year:04d}-{month:02d}")
        year, month = year + month // 12, month % 12 + 1
    if len(months) > 1:
        start, end = st.select_slider("Month range", months, value=(months[-min(12, len(months))], months[-1]))
        months = [m for m in months if start <= m <= end]
    data = [{"Month": m, "Theme": t, "Reviews": counts[m, t]} for m in months for t in selected]
    palette = ["#2468ae", "#b55524", "#21815b", "#8250a3", "#b63d55",
               "#288085", "#866621", "#526ab0", "#806449", "#6755a1"]
    colors = [palette[i % len(palette)] for i in range(len(selected))]
    st.vega_lite_chart(data, {
        "mark": {"type": "line", "point": True},
        "autosize": {"type": "fit-x", "contains": "padding", "resize": True},
        "width": "container",
        "encoding": {
            "x": {"field": "Month", "type": "ordinal",
                  "axis": {"labelAngle": -35, "labelOverlap": "greedy"}},
            "y": {"field": "Reviews", "type": "quantitative",
                  "axis": {"tickMinStep": 1}, "scale": {"zero": True}},
            "color": {"field": "Theme", "type": "nominal",
                      "scale": {"domain": selected, "range": colors}, "legend": None},
            "tooltip": [{"field": name, "type": kind} for name, kind in
                        (("Month", "ordinal"), ("Theme", "nominal"), ("Reviews", "quantitative"))],
        },
        "height": 230,
        "config": {"axis": {"labelFontSize": 13, "titleFontSize": 14}},
    }, width="stretch")
    legend = "".join(
        f"<span><span class='dot' style='background:{color}' aria-hidden='true'></span>{esc(theme)}</span>"
        for theme, color in zip(selected, colors)
    )
    st.html(f"<div class='legend'>{legend}</div>")


def page_header(title: str, sub: str) -> None:
    key = "heading_" + title.lower().replace(" ", "_")
    st.container(key=key).html(
        "<header class='page-heading'><div class='page-heading-panel'>"
        f"<h1>{esc(title)}</h1><p>{esc(sub)}</p></div></header>"
    )


def select_history_page(page: int) -> None:
    st.session_state["history_page"] = page


def export_rows(keyword, sentiment, themes):
    return [
        (
            h["review_date"] or "Unknown",
            h["review"],
            db.normalize_theme(h["theme"]) or "Unspecified",
            sentiment_name(h["label"]),
            h["score"],
            h["suggestion"] or "",
            ", ".join(
                f"{aspect_name(a['category'])} ({sentiment_name(a['sentiment'])})"
                for a in h["aspects"]
            ),
        )
        for h in db.load_matching_history(keyword, sentiment, themes)
    ]


# ---------------------------------------------------------------- navbar
if "last_results" not in st.session_state:
    st.session_state["last_results"] = []

with st.container(
    key="navbar", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"
):
    st.markdown(
        Path(__file__).with_name("theme.html").read_text(encoding="utf-8")
        + "\n\n<div class='logo'><span class='logo-ic' aria-hidden='true'>i.</span>"
        "<span>Insightify <b>AI</b></span></div>",
        unsafe_allow_html=True,
        width="content",
    )
    page = st.segmented_control(
        "Main navigation",
        NAV,
        default=NAV[0],
        required=True,
        key="nav",
        label_visibility="collapsed",
        wrap=True,
    )


# ================================================================ 1. REVIEW ANALYSIS
if page == "Analyze Reviews":
    page_header(
        "Review Analysis", "Identify sentiment and key themes, and get recommendations from customer feedback."
    )

    with st.container(key="review_entry"):
        entry, example = st.columns([2, 1], gap="medium")
        with entry, st.container(key="card_input"):
            st.html("<h2 class='card-head'>Customer Reviews</h2>")
            mode = st.radio("Input method", ["Paste text", "Import CSV"], horizontal=True)
            day = st.date_input("Review date", value=date.today(), min_value=date(1900, 1, 1),
                                help="Used for pasted reviews and missing CSV dates.")
            entries = []
            if mode == "Paste text":
                st.caption(f"One review per line. Up to {MAX_REVIEW_LEN:,} characters per review.")
                reviews_text = st.text_area(
                    "Customer reviews", height=145, label_visibility="collapsed",
                    placeholder="Type or paste customer reviews here…",
                )
                entries = [(line.strip(), day.isoformat()) for line in reviews_text.splitlines()
                           if line.strip() and day]
            else:
                upload = st.file_uploader("Upload a UTF-8 CSV with column headers", type=["csv"])
                if upload and day:
                    entries = csv_reviews(upload, day)
            analyze_clicked = st.button("Analyze Reviews", type="primary",
                                        disabled=not day or (mode == "Import CSV" and not entries))

        with example:
            if mode == "Import CSV":
                with st.container(key="csv_example"):
                    st.html("<h2 class='card-head'>CSV Format</h2>")
                    st.caption("Choose the review column and an optional date column. Blank dates use the selected review date.")
                    st.code("review,date\nGreat service,2026-01-12\nSmall portions,2026-02-15", language="text")
            else:
                st.html(
                    "<aside class='review-example' aria-labelledby='review-example-title'>"
                    "<h2 class='card-head' id='review-example-title'>Example Review</h2>"
                    "<blockquote>“The food was great, but delivery took too long.”</blockquote>"
                    "</aside>"
                )

    if analyze_clicked:
        if not entries:
            st.warning("Enter at least one review.")
        else:
            results, errors = [], []
            progress = st.progress(0.0)
            with st.spinner("Analyzing reviews…"):
                for i, (line, review_date) in enumerate(entries, start=1):
                    if len(line) > MAX_REVIEW_LEN:
                        errors.append(
                            f"Review #{i} was skipped because it exceeds {MAX_REVIEW_LEN} characters."
                        )
                    elif len(line) < 2:
                        errors.append(f"Review #{i} was skipped because it is too short.")
                    else:
                        try:
                            results.append({"review": line, **call_api(line), "review_date": review_date})
                        except RuntimeError as e:
                            errors.append(f"Review #{i}: {e}")
                    progress.progress(i / len(entries))
            progress.empty()

            if results:
                db.save_results(results)
            st.session_state["last_results"] = results
            for msg in errors:
                st.error(msg)
            if results:
                review_word = "review" if len(results) == 1 else "reviews"
                st.success(f"Analyzed and saved {len(results)} {review_word}.")

    for i, r in enumerate(st.session_state["last_results"]):
        with st.container(key=f"card_result_{i}"):
            st.markdown(
                f"<h2 class='card-head'>Analysis Results</h2>"
                f"<div class='review-quote'>“{esc(r['review'])}”</div>"
                + details_html(r),
                unsafe_allow_html=True,
            )

# ================================================================ 2. DASHBOARD
elif page == "Dashboard":
    stats = db.load_dashboard_stats()
    page_header(
        "Analysis Dashboard", "See sentiment at a glance, track monthly themes, and prioritize recurring issues."
    )

    if not stats.total:
        with st.container(key="card_empty"):
            st.markdown(
                "<div class='empty'>No data yet. Add your first review in "
                "<b>Analyze Reviews</b>.</div>",
                unsafe_allow_html=True,
            )
    else:
        total = stats.total
        avg_score = stats.average_score
        label_counts = stats.sentiments

        st.html(
            "<section class='overview' aria-label='Review overview'>"
            "<div class='overview-metric'><span class='lbl'>Analyzed Reviews</span>"
            f"<strong class='val'>{total:,}</strong></div>"
            "<div class='overview-metric'><span class='lbl'>Average Score</span>"
            f"<strong class='val'>{avg_score:.1f}<span class='unit'> / 10</span></strong></div>"
            "<div class='overview-metric overview-positive'><span class='lbl'>Positive Reviews</span>"
            f"<strong class='val'>{label_counts['positif'] / total:.1%}</strong></div>"
            "</section>"
        )

        with st.container(key="card_sentiment"):
            st.html("<h2 class='card-head'>Sentiment Distribution</h2>")
            left, right = st.columns([1, 1.3], gap="medium")
            with left:
                st.html(sentiment_table(label_counts, total))
            with right, st.container(key="chart_panel"):
                chart_type = st.selectbox(
                    "Chart type", ("Doughnut", "Bar", "Line"), key="sentiment_chart"
                )
                with st.container(key=f"sentiment_{chart_type.lower()}"):
                    render_sentiment_chart(label_counts, total, chart_type)
                if chart_type == "Line":
                    st.caption("Sentiment categories are ordered from negative to positive.")

        # --- aspect analysis
        by_aspect = stats.aspects

        legend = "".join(
            f"<span><span class='dot' style='background:{SENT[s]['dot']}'></span>{sentiment_name(s)}</span>"
            for s in SENTIMENTS
        )
        with st.container(key="card_aspect"):
            st.markdown(
                f"<div class='card-head'>Aspect Analysis<div class='legend'>{legend}</div></div>",
                unsafe_allow_html=True,
            )
            if by_aspect:
                rows = ""
                for cat, cnt in sorted(
                    by_aspect.items(), key=lambda kv: (-sum(kv[1].values()), aspect_name(kv[0]))
                ):
                    segs = "".join(
                        f"<div title='{sentiment_name(s)}: {cnt[s]}' style='flex:{cnt[s]};background:{SENT[s]['dot']}'></div>"
                        for s in SENTIMENTS
                        if cnt[s]
                    )
                    rows += (
                        f"<div class='asp-row'><div class='asp-name'>{esc(aspect_name(cat))}</div>"
                        f"<div class='stack'>{segs}</div>"
                        f"<div class='asp-n'>{sum(cnt.values())} mentions</div></div>"
                    )
                st.markdown(rows, unsafe_allow_html=True)
            else:
                st.markdown(
                    "<div class='empty'>No aspect data yet.</div>",
                    unsafe_allow_html=True,
                )

        with st.container(key="card_priority"):
            show_priorities(stats.aspect_mentions, stats.aspect_complaints)
        with st.container(key="card_monthly"):
            show_monthly_themes(stats.monthly_themes, total)

        with st.container(key="card_themes"):
            st.html("<h2 class='card-head'>Frequent Themes</h2>")
            themes = stats.themes
            if themes:
                rows = ""
                for theme, n in themes.most_common(5):
                    rows += (
                        "<div class='list-row'>"
                        f"<div class='row-main'><div class='row-title'>{esc(theme.capitalize())}</div>"
                        f"<div class='row-sub'>{round(n / total * 100)}% of all reviews</div></div>"
                        f"<div class='pill'>{n:,} {'review' if n == 1 else 'reviews'}</div></div>"
                    )
                st.markdown(rows, unsafe_allow_html=True)
            else:
                st.markdown(
                    "<div class='empty'>No themes yet.</div>",
                    unsafe_allow_html=True,
                )

# ================================================================ 3. REVIEW HISTORY
else:
    total_reviews, theme_options = db.history_filter_options()
    page_header("Review History", "Search and filter analyzed reviews, then export your results to Excel or PDF.")

    if not total_reviews:
        with st.container(key="card_empty"):
            st.markdown(
                "<div class='empty'>No reviews have been analyzed yet.</div>",
                unsafe_allow_html=True,
            )
    else:
        with st.container(key="card_filter"):
            f1, f2, f3 = st.columns([2, 1, 1])
            keyword = f1.text_input(
                "Search", placeholder="Search reviews, themes, or recommendations…",
                on_change=select_history_page, args=(1,),
            )
            sentiment_filter = f2.selectbox(
                "Sentiment Filter",
                ["All", *SENTIMENTS],
                format_func=sentiment_name,
                on_change=select_history_page, args=(1,),
            )

            selected_themes = f3.multiselect(
                "Theme", theme_options, placeholder="All themes",
                on_change=select_history_page, args=(1,),
            )

        filters = (keyword, None if sentiment_filter == "All" else sentiment_filter, tuple(selected_themes))
        shown, matching, current_page, last_page = db.load_history_page(
            st.session_state.get("history_page", 1), HISTORY_PAGE_SIZE, *filters
        )

        if shown:
            count, export = st.container(key="history_actions").columns([3, 1], vertical_alignment="center")
            if last_page > 1:
                first = (current_page - 1) * HISTORY_PAGE_SIZE + 1
                last = first + len(shown) - 1
                count.caption(f"Showing {first:,}–{last:,} of {matching:,} matching reviews")
            else:
                count.caption(f"Showing {matching:,} of {total_reviews:,} reviews")
            with export.popover("Export", icon=":material/download:", width="stretch"):
                st.caption(f"Export all matching reviews ({matching:,})")
                filename = f"Insightify-Reviews-{date.today().isoformat()}"
                st.download_button(
                    "Excel (.xlsx)", lambda: excel_report(export_rows(*filters)), filename + ".xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    icon=":material/table_view:", on_click="ignore", width="stretch",
                )
                st.download_button(
                    "PDF (.pdf)", lambda: pdf_report(export_rows(*filters)), filename + ".pdf",
                    "application/pdf", icon=":material/picture_as_pdf:",
                    on_click="ignore", width="stretch",
                )
        else:
            st.info("No reviews match. Try a different keyword or filter.")

        if last_page > 1:
            with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center"):
                st.button("Previous", key="history_previous", disabled=current_page == 1,
                          on_click=select_history_page, args=(current_page - 1,))
                st.caption(f"Page {current_page:,} of {last_page:,}", width="content")
                st.button("Next", key="history_next", disabled=current_page == last_page,
                          on_click=select_history_page, args=(current_page + 1,))

        for h in shown:
            clean = re.sub(r"[\[\]*_`$:~<>|\\#]", "", h["review"])
            snippet = clean if len(clean) <= 70 else clean[:70] + "…"
            badge = SENT.get(h["label"], SENT["netral"])["badge"]
            label = (
                f":{badge}-badge[{sentiment_name(h['label'])}]  **{h['score']}/10**  ·  "
                f"{re.sub(r'[^\w ]', '', h['theme'] or '')}  ·  {snippet}"
            )
            detail = st.expander(label, key=f"history_review_{h['id']}", on_change="rerun")
            if detail.open:
                detail.caption(f"Review date: {h['review_date'] or 'Unknown'}")
                detail.markdown(
                    f"<div class='review-quote'>“{esc(h['review'])}”</div>"
                    + details_html(h),
                    unsafe_allow_html=True,
                )
