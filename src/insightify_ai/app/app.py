# from collections import Counter

# import requests
# import streamlit as st

# from insightify_ai.database.database import init_db, save_results, load_history, DB_FILE

# API_URL = "http://127.0.0.1:8000/analyze"

# init_db()

# st.set_page_config(page_title="Insightify AI", page_icon="🔍", layout="wide")

# st.title("🔍 Insightify AI")
# st.caption("Ubah customer feedback menjadi insight berharga!🤖📊")

# reviews_text = st.text_area("Reviews")

import re
from collections import Counter, defaultdict
from html import escape as esc

import requests
import streamlit as st

from insightify_ai.database.database import init_db, save_results, load_history

API_URL = "http://127.0.0.1:8000/analyze"
MAX_REVIEW_LEN = 1000

NAV = ["Analisis Ulasan", "Dashboard", "Riwayat Ulasan"]
SENTIMENTS = ["positif", "netral", "negatif"]
SENT = {
    "positif": {"bg": "#ecfdf3", "fg": "#067647", "dot": "#12b76a", "badge": "green"},
    "netral": {"bg": "#fffaeb", "fg": "#b54708", "dot": "#f79009", "badge": "orange"},
    "negatif": {"bg": "#fef3f2", "fg": "#b42318", "dot": "#f04438", "badge": "red"},
}
ACCENT = "#2563eb"  # ganti ke "#7c3aed" kalau mau aksen ungu seperti referensi

init_db()
st.set_page_config(page_title="Insightify AI", page_icon="🔍", layout="centered")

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


# ---------------------------------------------------------------- helpers
def pretty(text: str) -> str:
    """kualitas_produk -> Kualitas Produk"""
    return text.replace("_", " ").title()


def chip(sentiment: str, text: str | None = None) -> str:
    s = SENT.get(sentiment, SENT["netral"])
    return (
        f"<span class='chip' style='background:{s['bg']};color:{s['fg']}'>"
        f"<span class='dot' style='background:{s['dot']}'></span>"
        f"{esc(text or sentiment.capitalize())}</span>"
    )


def bar_row(label: str, pct: int, sentiment: str) -> str:
    c = SENT[sentiment]["dot"]
    return (
        f"<div class='bar-row'><span class='dot' style='background:{c}'></span>"
        f"<span class='bar-lbl'>{label}</span>"
        f"<div class='bar-track'><div class='bar-fill' style='width:{pct}%;background:{c}'></div></div>"
        f"<span class='pct'>{pct}%</span></div>"
    )


def details_html(r: dict) -> str:
    """Skor + sentimen + tema + aspek + rekomendasi (dipakai di tab Analisis & Riwayat)."""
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
            chip(a["sentiment"], pretty(a["category"])) for a in r["aspects"]
        )
    else:
        chips = "<span class='row-sub'>Tidak ada aspek spesifik yang terdeteksi.</span>"
    return (
        tiles
        + f"<div class='sec-lbl'>Aspect Analysis</div>{chips}"
        + "<div class='sec-lbl'>AI Recommendation</div>"
        + f"<div class='reco'>💡 {esc(r['suggestion'] or '-')}</div>"
    )


def call_api(text: str) -> dict:
    """Kirim satu review ke FastAPI. Raise RuntimeError dengan pesan ramah kalau gagal."""
    try:
        resp = requests.post(API_URL, json={"text": text}, timeout=60)
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Tidak bisa terhubung ke API. Pastikan FastAPI sudah jalan "
            "(`uvicorn insightify_ai.api.api:app --reload`)."
        )
    except requests.exceptions.Timeout:
        raise RuntimeError("API terlalu lama merespons (timeout).")

    if resp.status_code != 200:
        try:
            detail = resp.json().get("detail", resp.text)
        except ValueError:
            detail = resp.text
        raise RuntimeError(f"API error {resp.status_code}: {detail}")
    return resp.json()


def page_header(title: str, sub: str) -> None:
    st.markdown(
        f"<div class='page-title'>{title}</div><div class='page-sub'>{sub}</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------- navbar
st.markdown(THEME_CSS, unsafe_allow_html=True)

if "last_results" not in st.session_state:
    st.session_state["last_results"] = []

with st.container(key="navbar"):
    nav_l, nav_r = st.columns([2, 3], vertical_alignment="center")
    with nav_l:
        st.markdown(
            "<div class='logo'><span class='logo-ic'>🔍</span><span>Insightify <b>AI</b></span></div>",
            unsafe_allow_html=True,
        )
    with nav_r:
        picked = st.segmented_control(
            "Menu", NAV, default=NAV[0], key="nav", label_visibility="collapsed"
        )
if picked:
    st.session_state["_page"] = picked
page = st.session_state.get("_page", NAV[0])


# ================================================================ 1. ANALISIS ULASAN
if page == "Analisis Ulasan":
    page_header(
        "Analisis Ulasan", "Ubah customer feedback menjadi insight berharga! 🤖📊"
    )

    with st.container(key="card_input"):
        st.markdown(
            "<div class='card-head'>Customer Review</div>", unsafe_allow_html=True
        )
        reviews_text = st.text_area(
            "Reviews",
            height=170,
            label_visibility="collapsed",
            placeholder=(
                "Tulis ulasan pelanggan di sini. Untuk beberapa ulasan sekaligus, "
                "pisahkan dengan baris baru (satu ulasan per baris).\n\n"
                "Contoh: Makanannya enak banget, tapi pengirimannya lama."
            ),
            help=f"Satu baris = satu ulasan. Maksimal {MAX_REVIEW_LEN} karakter per ulasan.",
        )
        analyze_clicked = st.button("🔎 Analyze", type="primary")

    if analyze_clicked:
        lines = [ln.strip() for ln in reviews_text.splitlines() if ln.strip()]

        if not lines:
            st.warning("Masukkan minimal satu ulasan dulu ya.")
        else:
            results, errors = [], []
            progress = st.progress(0.0)
            with st.spinner("AI sedang menganalisis ulasan..."):
                for i, line in enumerate(lines, start=1):
                    if len(line) > MAX_REVIEW_LEN:
                        errors.append(
                            f"Ulasan #{i} dilewati: lebih dari {MAX_REVIEW_LEN} karakter."
                        )
                    elif len(line) < 2:
                        errors.append(f"Ulasan #{i} dilewati: terlalu pendek.")
                    else:
                        try:
                            results.append({"review": line, **call_api(line)})
                        except RuntimeError as e:
                            errors.append(f"Ulasan #{i}: {e}")
                    progress.progress(i / len(lines))
            progress.empty()

            if results:
                save_results(results)
            st.session_state["last_results"] = results
            for msg in errors:
                st.error(msg)
            if results:
                st.success(f"{len(results)} ulasan berhasil dianalisis dan disimpan.")

    for i, r in enumerate(st.session_state["last_results"]):
        with st.container(key=f"card_result_{i}"):
            st.markdown(
                f"<div class='card-head'>Hasil Analisis</div>"
                f"<div class='review-quote'>“{esc(r['review'])}”</div>"
                + details_html(r),
                unsafe_allow_html=True,
            )

# ================================================================ 2. DASHBOARD
elif page == "Dashboard":
    history = load_history()
    page_header(
        "Analysis Dashboard", "Ringkasan dari seluruh ulasan yang sudah dianalisis"
    )

    if not history:
        with st.container(key="card_empty"):
            st.markdown(
                "<div class='empty'>Belum ada data. Analisis beberapa ulasan dulu di tab "
                "<b>Analisis Ulasan</b>.</div>",
                unsafe_allow_html=True,
            )
    else:
        total = len(history)
        avg_score = sum(h["score"] for h in history) / total
        label_counts = Counter(h["label"] for h in history)
        pct = {s: round(label_counts.get(s, 0) / total * 100) for s in SENTIMENTS}

        # --- strip
        with st.container(key="card_strip"):
            st.markdown(
                f"<div class='strip'><b>Review Overview</b>"
                f"<span>Based on {total} reviews</span></div>",
                unsafe_allow_html=True,
            )

        # --- overall sentiment
        with st.container(key="card_sentiment"):
            st.markdown(
                "<div class='card-head'>Overall Sentiment Analysis</div>",
                unsafe_allow_html=True,
            )
            left, right = st.columns(2)

            with left:
                with st.container(key="inner_tint"):
                    st.markdown(
                        "<div class='stat-box'>"
                        f"<div class='stat'><div class='lbl'>Total Reviews</div><div class='val'>{total}</div></div>"
                        f"<div class='stat'><div class='lbl'>Average Score</div>"
                        f"<div class='val accent'>{avg_score:.1f}<span class='unit'> / 10</span></div></div>"
                        "</div>"
                        + bar_row("Positive", pct["positif"], "positif")
                        + bar_row("Neutral", pct["netral"], "netral")
                        + bar_row("Negative", pct["negatif"], "negatif")
                        + f"<div class='row-sub' style='margin-top:.6rem'>"
                        f"{label_counts.get('positif', 0)} positif · "
                        f"{label_counts.get('netral', 0)} netral · "
                        f"{label_counts.get('negatif', 0)} negatif</div>",
                        unsafe_allow_html=True,
                    )

            with right:
                with st.container(key="inner_out"):
                    st.markdown(
                        "<div class='inner-title'>Sentiment Distribution</div>",
                        unsafe_allow_html=True,
                    )
                    cum, stops = 0.0, []
                    for sname in SENTIMENTS:
                        share = label_counts.get(sname, 0) / total * 100
                        stops.append(
                            f"{SENT[sname]['dot']} {cum:.2f}% {cum + share:.2f}%"
                        )
                        cum += share
                    legend_d = "".join(
                        f"<span><span class='dot' style='background:{SENT[x]['dot']}'></span>"
                        f"{x.capitalize()} ({label_counts.get(x, 0)})</span>"
                        for x in SENTIMENTS
                    )
                    st.markdown(
                        "<div class='donut-wrap'>"
                        f"<div class='donut' style='background:conic-gradient({', '.join(stops)})'>"
                        f"<div class='donut-hole'><div class='val'>{total}</div>"
                        "<div class='lbl'>reviews</div></div></div>"
                        f"<div class='legend' style='margin-top:1.1rem'>{legend_d}</div></div>",
                        unsafe_allow_html=True,
                    )

        # --- aspect analysis
        by_aspect: dict[str, Counter] = defaultdict(Counter)
        for h in history:
            for a in h["aspects"]:
                by_aspect[a["category"]][a["sentiment"]] += 1

        legend = "".join(
            f"<span><span class='dot' style='background:{SENT[s]['dot']}'></span>{s.capitalize()}</span>"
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
                    by_aspect.items(), key=lambda kv: -sum(kv[1].values())
                ):
                    segs = "".join(
                        f"<div title='{s}: {cnt[s]}' style='flex:{cnt[s]};background:{SENT[s]['dot']}'></div>"
                        for s in SENTIMENTS
                        if cnt[s]
                    )
                    rows += (
                        f"<div class='asp-row'><div class='asp-name'>{esc(pretty(cat))}</div>"
                        f"<div class='stack'>{segs}</div>"
                        f"<div class='asp-n'>{sum(cnt.values())} mentions</div></div>"
                    )
                st.markdown(rows, unsafe_allow_html=True)
            else:
                st.markdown(
                    "<div class='empty'>Belum ada data aspek.</div>",
                    unsafe_allow_html=True,
                )

        # --- complaints + themes
        c_left, c_right = st.columns(2)

        with c_left:
            with st.container(key="card_complaints"):
                st.markdown(
                    "<div class='card-head'>Common Complaints</div>",
                    unsafe_allow_html=True,
                )
                complaints = Counter(
                    a["category"]
                    for h in history
                    for a in h["aspects"]
                    if a["sentiment"] == "negatif"
                )
                if complaints:
                    rows = ""
                    for category, n in complaints.most_common(5):
                        rows += (
                            "<div class='list-row' style='background:#fef3f2'>"
                            "<div class='alert-ic'>!</div>"
                            f"<div class='row-main'><div class='row-title'>{esc(pretty(category))}</div>"
                            f"<div class='row-sub'>{round(n / total * 100)}% dari seluruh ulasan</div></div>"
                            f"<div class='pill'>💬 {n}</div></div>"
                        )
                    st.markdown(rows, unsafe_allow_html=True)
                else:
                    st.markdown(
                        "<div class='empty'>Belum ada keluhan tercatat 🎉</div>",
                        unsafe_allow_html=True,
                    )

        with c_right:
            with st.container(key="card_themes"):
                st.markdown(
                    "<div class='card-head'>Frequent Themes</div>",
                    unsafe_allow_html=True,
                )
                themes = Counter(
                    h["theme"].strip().lower() for h in history if h["theme"]
                )
                if themes:
                    tints = ["#eff6ff", "#fffbeb", "#f3f4f6"]
                    rows = ""
                    for i, (theme, n) in enumerate(themes.most_common(5)):
                        rows += (
                            f"<div class='list-row' style='background:{tints[i % 3]}'>"
                            f"<div class='rank'>{i + 1}</div>"
                            f"<div class='row-main'><div class='row-title'>{esc(theme.capitalize())}</div>"
                            f"<div class='row-sub'>{round(n / total * 100)}% dari seluruh ulasan</div></div>"
                            f"<div class='pill'>💬 {n}</div></div>"
                        )
                    st.markdown(rows, unsafe_allow_html=True)
                else:
                    st.markdown(
                        "<div class='empty'>Belum ada tema.</div>",
                        unsafe_allow_html=True,
                    )

# ================================================================ 3. RIWAYAT ULASAN
else:
    history = load_history()
    page_header("Riwayat Ulasan", "Semua ulasan yang pernah dianalisis")

    if not history:
        with st.container(key="card_empty"):
            st.markdown(
                "<div class='empty'>Belum ada riwayat ulasan.</div>",
                unsafe_allow_html=True,
            )
    else:
        with st.container(key="card_filter"):
            f1, f2 = st.columns([3, 1])
            keyword = f1.text_input(
                "🔎 Search", placeholder="Cari kata di review, tema, atau saran..."
            )
            sentiment_filter = f2.selectbox(
                "Sentiment Filter", ["Semua", "positif", "negatif", "netral"]
            )

        shown = list(reversed(history))  # terbaru di atas
        if sentiment_filter != "Semua":
            shown = [h for h in shown if h["label"] == sentiment_filter]
        if keyword.strip():
            kw = keyword.strip().lower()
            shown = [
                h
                for h in shown
                if kw in h["review"].lower()
                or kw in (h["theme"] or "").lower()
                or kw in (h["suggestion"] or "").lower()
            ]

        st.caption(f"Menampilkan {len(shown)} dari {len(history)} ulasan")

        for h in shown:
            clean = re.sub(r"[\[\]*_`$:~<>|\\#]", "", h["review"])
            snippet = clean if len(clean) <= 70 else clean[:70] + "…"
            badge = SENT.get(h["label"], SENT["netral"])["badge"]
            label = (
                f":{badge}-badge[{h['label'].capitalize()}]  **{h['score']}/10**  ·  "
                f"{re.sub(r'[^\w ]', '', h['theme'] or '')}  ·  {snippet}"
            )
            with st.expander(label):
                st.markdown(
                    f"<div class='review-quote'>“{esc(h['review'])}”</div>"
                    + details_html(h),
                    unsafe_allow_html=True,
                )
