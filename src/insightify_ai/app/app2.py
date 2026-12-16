import sys
from collections import Counter
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st

# Biar `from insightify_ai...` jalan walaupun streamlit dijalankan dari folder mana pun
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from insightify_ai.database.database import init_db, save_results, load_history  # noqa: E402

API_URL = "http://127.0.0.1:8000/analyze"
MAX_REVIEW_LEN = 500  # sama dengan batas di model Review (FastAPI)

SENTIMENTS = ["positif", "netral", "negatif"]
SENTIMENT_COLORS = {"positif": "#16a34a", "netral": "#d97706", "negatif": "#dc2626"}
SENTIMENT_EMOJI = {"positif": "😊", "netral": "😐", "negatif": "😞"}

init_db()

st.set_page_config(page_title="Insightify AI", page_icon="🔍", layout="wide")


# ---------------------------------------------------------------- helpers
def pretty(text: str) -> str:
    """kualitas_produk -> Kualitas Produk"""
    return text.replace("_", " ").title()


def badge(sentiment: str) -> str:
    color = SENTIMENT_COLORS.get(sentiment, "#6b7280")
    emoji = SENTIMENT_EMOJI.get(sentiment, "")
    return (
        f"<span style='background:{color};color:white;padding:3px 12px;"
        f"border-radius:999px;font-size:0.85rem;font-weight:600;"
        f"white-space:nowrap'>{emoji} {sentiment.capitalize()}</span>"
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


def render_aspects(aspects: list[dict]) -> None:
    st.markdown("**Analisis Aspek**")
    if not aspects:
        st.caption("Tidak ada aspek spesifik yang terdeteksi.")
        return
    cols = st.columns(min(len(aspects), 4))
    for i, a in enumerate(aspects):
        with cols[i % len(cols)]:
            st.caption(pretty(a["category"]))
            st.markdown(badge(a["sentiment"]), unsafe_allow_html=True)


def render_result(r: dict) -> None:
    """Tampilan hasil analisis satu review."""
    with st.container(border=True):
        st.markdown(f"**Review:** _{r['review']}_")

        c1, c2, c3 = st.columns(3)
        with c1:
            st.caption("Sentimen")
            st.markdown(badge(r["label"]), unsafe_allow_html=True)
        with c2:
            st.metric("Customer Score", f"{r['score']}/10")
        with c3:
            st.caption("Tema Utama")
            st.markdown(f"### {r['theme'].capitalize()}")

        render_aspects(r["aspects"])

        st.markdown("**💡 Rekomendasi AI**")
        st.info(r["suggestion"])


def color_scale() -> alt.Scale:
    return alt.Scale(
        domain=SENTIMENTS, range=[SENTIMENT_COLORS[s] for s in SENTIMENTS]
    )


# ---------------------------------------------------------------- header
st.title("🔍 Insightify AI")
st.caption("Ubah customer feedback menjadi insight berharga!🤖📊")

if "last_results" not in st.session_state:
    st.session_state["last_results"] = []

tab_analyze, tab_dashboard, tab_history = st.tabs(
    ["📝 Analisis Ulasan", "📊 Dashboard", "🗂️ Riwayat Ulasan"]
)

# ================================================================ 1. ANALISIS ULASAN
with tab_analyze:
    st.subheader("Analisis Ulasan")
    reviews_text = st.text_area(
        "Reviews",
        height=180,
        placeholder=(
            "Tulis ulasan pelanggan di sini. Untuk beberapa ulasan sekaligus, "
            "pisahkan dengan baris baru (satu ulasan per baris).\n\n"
            "Contoh: Makanannya enak banget, tapi pengirimannya lama."
        ),
        help=f"Satu baris = satu ulasan. Maksimal {MAX_REVIEW_LEN} karakter per ulasan.",
    )

    if st.button("🔎 Analyze", type="primary"):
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
                            data = call_api(line)
                            results.append({"review": line, **data})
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

    for r in st.session_state["last_results"]:
        render_result(r)

# ================================================================ 2. DASHBOARD
with tab_dashboard:
    st.subheader("Dashboard")
    history = load_history()

    if not history:
        st.info("Belum ada data. Analisis beberapa ulasan dulu di tab Analisis Ulasan.")
    else:
        total = len(history)
        avg_score = sum(h["score"] for h in history) / total
        label_counts = Counter(h["label"] for h in history)

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Total Reviews", total)
        m2.metric("Average Score", f"{avg_score:.1f}/10")
        m3.metric("Positive Reviews", label_counts.get("positif", 0))
        m4.metric("Negative Reviews", label_counts.get("negatif", 0))
        m5.metric("Neutral Reviews", label_counts.get("netral", 0))

        st.divider()
        left, right = st.columns(2)

        # --- Sentiment Distribution (pie)
        with left:
            st.markdown("#### Sentiment Distribution")
            df_sent = pd.DataFrame(
                {
                    "sentimen": SENTIMENTS,
                    "jumlah": [label_counts.get(s, 0) for s in SENTIMENTS],
                }
            )
            pie = (
                alt.Chart(df_sent)
                .mark_arc(innerRadius=50)
                .encode(
                    theta="jumlah:Q",
                    color=alt.Color("sentimen:N", scale=color_scale(), title="Sentimen"),
                    tooltip=["sentimen", "jumlah"],
                )
                .properties(height=320)
            )
            st.altair_chart(pie, width="stretch")

        # --- Aspect Analysis Chart (bar)
        aspect_rows = [
            {"aspek": pretty(a["category"]), "sentimen": a["sentiment"]}
            for h in history
            for a in h["aspects"]
        ]
        with right:
            st.markdown("#### Aspect Analysis")
            if aspect_rows:
                df_aspect = (
                    pd.DataFrame(aspect_rows)
                    .groupby(["aspek", "sentimen"])
                    .size()
                    .reset_index(name="jumlah")
                )
                bars = (
                    alt.Chart(df_aspect)
                    .mark_bar()
                    .encode(
                        y=alt.Y("aspek:N", sort="-x", title=None),
                        x=alt.X("jumlah:Q", title="Jumlah", axis=alt.Axis(tickMinStep=1)),
                        color=alt.Color("sentimen:N", scale=color_scale(), title="Sentimen"),
                        tooltip=["aspek", "sentimen", "jumlah"],
                    )
                    .properties(height=320)
                )
                st.altair_chart(bars, width="stretch")
            else:
                st.caption("Belum ada data aspek.")

        st.divider()
        c_left, c_right = st.columns(2)

        # --- Common Complaints: aspek dengan sentimen negatif terbanyak
        with c_left:
            st.markdown("#### Common Complaints")
            complaints = Counter(
                a["category"]
                for h in history
                for a in h["aspects"]
                if a["sentiment"] == "negatif"
            )
            if complaints:
                top = complaints.most_common(5)
                biggest = top[0][1]
                for category, n in top:
                    st.markdown(f"**{pretty(category)}** — {n} keluhan")
                    st.progress(n / biggest)
            else:
                st.success("Belum ada keluhan yang tercatat 🎉")

        # --- Frequent Themes
        with c_right:
            st.markdown("#### Frequent Themes")
            themes = Counter(h["theme"].strip().lower() for h in history if h["theme"])
            if themes:
                df_theme = pd.DataFrame(themes.most_common(8), columns=["tema", "jumlah"])
                theme_chart = (
                    alt.Chart(df_theme)
                    .mark_bar(color="#6366f1")
                    .encode(
                        y=alt.Y("tema:N", sort="-x", title=None),
                        x=alt.X("jumlah:Q", title="Jumlah", axis=alt.Axis(tickMinStep=1)),
                        tooltip=["tema", "jumlah"],
                    )
                    .properties(height=260)
                )
                st.altair_chart(theme_chart, width="stretch")
            else:
                st.caption("Belum ada tema.")

# ================================================================ 3. RIWAYAT ULASAN
with tab_history:
    st.subheader("Riwayat Ulasan")
    history = load_history()

    if not history:
        st.info("Belum ada riwayat ulasan.")
    else:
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
            snippet = h["review"] if len(h["review"]) <= 80 else h["review"][:80] + "…"
            icon = SENTIMENT_EMOJI.get(h["label"], "")
            with st.expander(f"{icon} {snippet}  ·  {h['score']}/10  ·  {h['theme']}"):
                t1, t2, t3 = st.columns(3)
                with t1:
                    st.caption("Sentimen")
                    st.markdown(badge(h["label"]), unsafe_allow_html=True)
                with t2:
                    st.caption("Customer Score")
                    st.markdown(f"**{h['score']}/10**")
                with t3:
                    st.caption("Tema Utama")
                    st.markdown(f"**{h['theme'].capitalize()}**")

                st.markdown(f"**Review lengkap:** {h['review']}")
                render_aspects(h["aspects"])

                st.markdown("**💡 Rekomendasi AI**")
                st.info(h["suggestion"])
