import re
from collections import Counter, defaultdict
from html import escape as esc
from pathlib import Path

import requests
import streamlit as st

from insightify_ai.database.database import init_db, load_history, save_results

API_URL = "http://127.0.0.1:8000/analyze"
MAX_REVIEW_LEN = 1000

NAV = ["Analisis Ulasan", "Dashboard", "Riwayat Ulasan"]
SENTIMENTS = ["positif", "netral", "negatif"]
SENT = {
    "positif": {"bg": "#ecfdf3", "fg": "#067647", "dot": "#13865a", "badge": "green"},
    "netral": {"bg": "#fffaeb", "fg": "#b54708", "dot": "#a65b05", "badge": "orange"},
    "negatif": {"bg": "#fef3f2", "fg": "#b42318", "dot": "#bd3c42", "badge": "red"},
}
EXAMPLE_REVIEW = "Makanannya enak, tapi pesanan tiba lebih lambat dari perkiraan."

st.set_page_config(page_title="Insightify AI", page_icon="📊", layout="wide")
init_db()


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
        "<div class='tile'><div class='lbl'>Sentimen</div>"
        f"<div style='padding-top:0.55rem'>{chip(r['label'])}</div></div>"
        "<div class='tile'><div class='lbl'>Skor pelanggan</div>"
        f"<div class='val accent'>{r['score']}<span class='unit'> / 10</span></div></div>"
        "<div class='tile'><div class='lbl'>Tema utama</div>"
        f"<div class='val sm'>{esc((r['theme'] or '-').capitalize())}</div></div>"
        "</div>"
    )
    if r["aspects"]:
        chips = "".join(
            chip(a["sentiment"], f"{pretty(a['category'])} · {a['sentiment'].capitalize()}")
            for a in r["aspects"]
        )
    else:
        chips = "<span class='row-sub'>Tidak ada aspek spesifik yang terdeteksi.</span>"
    return (
        tiles
        + f"<div class='sec-lbl'>Analisis aspek</div>{chips}"
        + "<div class='sec-lbl'>Rekomendasi AI</div>"
        + f"<div class='reco'>{esc(r['suggestion'] or '—')}</div>"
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


def page_header(title: str, subtitle: str) -> None:
    st.html(f"<header class='page-hero'><h1>{title}</h1><p>{subtitle}</p></header>")


st.html(Path(__file__).with_name("theme.html"))

if "last_results" not in st.session_state:
    st.session_state["last_results"] = []

with st.container(key="navbar"):
    brand, menu = st.columns([1, 2], vertical_alignment="center")
    with brand:
        st.html(
            "<div class='logo'><span class='logo-mark' aria-hidden='true'>"
            "<i></i><i></i><i></i></span><span>Insightify <b>AI</b></span></div>"
        )
    with menu:
        page = st.segmented_control(
            "Navigasi utama",
            NAV,
            default=NAV[0],
            required=True,
            key="nav",
            label_visibility="collapsed",
        )


# ================================================================ 1. ANALISIS ULASAN
if page == "Analisis Ulasan":
    page_header(
        "Analisis Ulasan",
        "Temukan sentimen, tema utama, dan saran perbaikan dari ulasan pelanggan.",
    )

    with st.container(key="analysis_layout"):
        form, example = st.columns([2, 1])
        with form, st.container(key="card_input"):
            st.html(
                "<h2 class='card-head'>Ulasan pelanggan</h2>"
                f"<p class='card-copy'>Satu ulasan per baris, maksimal {MAX_REVIEW_LEN} karakter per ulasan.</p>"
            )
            reviews_text = st.text_area(
                "Teks ulasan pelanggan",
                height=190,
                label_visibility="collapsed",
                placeholder="Tulis atau tempel ulasan pelanggan di sini…",
            )
            analyze_clicked = st.button("Analisis ulasan", type="primary")
        with example, st.container(key="card_example"):
            st.html(
                "<h2 class='card-head'>Contoh ulasan</h2>"
                f"<blockquote class='review-quote'>“{esc(EXAMPLE_REVIEW)}”</blockquote>"
            )

    if analyze_clicked:
        lines = [ln.strip() for ln in reviews_text.splitlines() if ln.strip()]

        if not lines:
            st.warning("Masukkan minimal satu ulasan.")
        else:
            results, errors = [], []
            progress = st.progress(0.0, text=f"Memproses 0 dari {len(lines)} ulasan")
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
                    progress.progress(
                        i / len(lines), text=f"Memproses {i} dari {len(lines)} ulasan"
                    )
            progress.empty()

            if results:
                save_results(results)
            st.session_state["last_results"] = results
            for msg in errors:
                st.error(msg)
            if results:
                st.success(f"{len(results)} ulasan berhasil dianalisis dan disimpan.")

    last_results = st.session_state["last_results"]
    if last_results:
        st.html("<h2 class='results-title'>Hasil analisis</h2>")

    for i, r in enumerate(last_results):
        with st.container(key=f"card_result_{i}"):
            st.html(
                f"<blockquote class='review-quote'>“{esc(r['review'])}”</blockquote>"
                + details_html(r),
            )

# ================================================================ 2. DASHBOARD
elif page == "Dashboard":
    history = load_history()
    page_header(
        "Dashboard", "Pantau distribusi sentimen, skor pelanggan, dan aspek yang paling sering disebut."
    )

    if not history:
        with st.container(key="card_empty"):
            st.html(
                "<div class='empty'>Belum ada data. Analisis beberapa ulasan dulu di tab "
                "<b>Analisis Ulasan</b>.</div>",
            )
    else:
        total = len(history)
        avg_score = sum(h["score"] for h in history) / total
        label_counts = Counter(h["label"] for h in history)
        pct = {s: round(label_counts.get(s, 0) / total * 100) for s in SENTIMENTS}

        # --- overall sentiment
        with st.container(key="card_sentiment"):
            st.html(
                "<h2 class='card-head'>Ringkasan sentimen</h2>",
            )
            left, right = st.columns(2)

            with left:
                with st.container(key="inner_tint"):
                    st.html(
                        "<div class='stat-box'>"
                        f"<div class='stat'><div class='lbl'>Total ulasan</div><div class='val'>{total}</div></div>"
                        f"<div class='stat'><div class='lbl'>Skor rata-rata</div>"
                        f"<div class='val accent'>{avg_score:.1f}<span class='unit'> / 10</span></div></div>"
                        "</div>"
                        + bar_row("Positif", pct["positif"], "positif")
                        + bar_row("Netral", pct["netral"], "netral")
                        + bar_row("Negatif", pct["negatif"], "negatif"),
                    )

            with right:
                with st.container(key="inner_out"):
                    st.html(
                        "<h3 class='inner-title'>Distribusi sentimen</h3>",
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
                    st.html(
                        "<div class='donut-wrap'>"
                        f"<div class='donut' style='background:conic-gradient({', '.join(stops)})'>"
                        f"<div class='donut-hole'><div class='val'>{total}</div>"
                        "<div class='lbl'>ulasan</div></div></div>"
                        f"<div class='legend'>{legend_d}</div></div>",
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
            st.html(
                f"<div class='card-heading-row'><h2 class='card-head'>Analisis aspek</h2><div class='legend'>{legend}</div></div>",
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
                    breakdown = ", ".join(f"{s.capitalize()} {cnt[s]}" for s in SENTIMENTS)
                    rows += (
                        f"<div class='asp-row'><div class='asp-name'>{esc(pretty(cat))}</div>"
                        f"<div class='stack' role='img' aria-label='{esc(breakdown)}'>{segs}</div>"
                        f"<div class='asp-n'>{sum(cnt.values())} sebutan</div></div>"
                    )
                st.html(rows)
            else:
                st.html(
                    "<div class='empty'>Belum ada data aspek.</div>",
                )

        # --- complaints + themes
        with st.container(key="dashboard_lists"):
            c_left, c_right = st.columns(2)

        with c_left:
            with st.container(key="card_complaints"):
                st.html(
                    "<h2 class='card-head'>Keluhan terbanyak</h2>",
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
                            "<div class='list-row complaint'>"
                            f"<div class='row-main row-title'>{esc(pretty(category))}</div>"
                            f"<div class='pill'>{n} sebutan</div></div>"
                        )
                    st.html(rows)
                else:
                    st.html(
                        "<div class='empty'>Belum ada keluhan tercatat.</div>",
                    )

        with c_right:
            with st.container(key="card_themes"):
                st.html(
                    "<h2 class='card-head'>Tema teratas</h2>",
                )
                themes = Counter(
                    h["theme"].strip().lower() for h in history if h["theme"]
                )
                if themes:
                    rows = ""
                    for theme, n in themes.most_common(5):
                        rows += (
                            "<div class='list-row'>"
                            f"<div class='row-main'><div class='row-title'>{esc(theme.capitalize())}</div>"
                            f"<div class='row-sub'>{round(n / total * 100)}% dari seluruh ulasan</div></div>"
                            f"<div class='pill'>{n} ulasan</div></div>"
                        )
                    st.html(rows)
                else:
                    st.html(
                        "<div class='empty'>Belum ada tema.</div>",
                    )

# ================================================================ 3. RIWAYAT ULASAN
else:
    history = load_history()
    page_header("Riwayat Ulasan", "Cari dan buka hasil analisis ulasan yang sudah tersimpan.")

    if not history:
        with st.container(key="card_empty"):
            st.html(
                "<div class='empty'>Belum ada riwayat ulasan.</div>",
            )
    else:
        with st.container(key="card_filter"):
            f1, f2 = st.columns([3, 1])
            keyword = f1.text_input(
                "Cari ulasan", placeholder="Cari di ulasan, tema, atau rekomendasi…"
            )
            sentiment_filter = f2.selectbox(
                "Sentimen", ["Semua", *SENTIMENTS], format_func=str.capitalize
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

        if shown:
            st.caption(f"Menampilkan {len(shown)} dari {len(history)} ulasan")
        else:
            st.info(
                "Tidak ada ulasan yang cocok. Coba ubah kata kunci atau filter sentimen."
            )

        for h in shown:
            clean = re.sub(r"[\[\]*_`$:~<>|\\#]", "", h["review"])
            snippet = clean if len(clean) <= 70 else clean[:70] + "…"
            badge = SENT.get(h["label"], SENT["netral"])["badge"]
            label = (
                f":{badge}-badge[{h['label'].capitalize()}]  **{h['score']}/10**  ·  "
                f"{re.sub(r'[^\w ]', '', h['theme'] or '')}  ·  {snippet}"
            )
            with st.expander(label):
                st.html(
                    f"<blockquote class='review-quote'>“{esc(h['review'])}”</blockquote>"
                    + details_html(h),
                )
