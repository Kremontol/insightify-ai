import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent / "feedback.db"

def get_conn(db_file: Path | None = None):
    conn = sqlite3.connect(db_file if db_file is not None else DB_FILE)
    conn.execute("pragma foreign_keys = on")
    return conn

def init_db(db_file: Path | None = None):
    with closing(get_conn(db_file)) as conn, conn:
        conn.execute("begin immediate")
        conn.execute("""
        create table if not exists feedback(
            id integer primary key,
            review text,
            label text,
            score integer,
            theme text,
            suggestion text
        )
        """)
        conn.execute("""
        create table if not exists aspects(
            id integer primary key,
            feedback_id integer not null,
            category text,
            sentiment text,
            foreign key (feedback_id) references feedback(id) on delete cascade
        )
        """)
        columns = {row[1] for row in conn.execute("pragma table_info(feedback)")}
        if "review_date" not in columns:
            conn.execute("alter table feedback add column review_date text")
        conn.execute("create index if not exists aspects_feedback_idx on aspects(feedback_id)")
        conn.execute("create index if not exists feedback_label_idx on feedback(label)")
        conn.execute("create index if not exists feedback_theme_idx on feedback(theme)")


def save_results(results):
    with closing(get_conn()) as conn, conn:
        for r in results:
            curr = conn.execute(
                "insert into feedback (review, label, score, theme, suggestion, review_date) values (?,?,?,?,?,?)",
                (r["review"], r["label"], r["score"], r["theme"], r["suggestion"],
                 r.get("review_date", date.today().isoformat())),
            )
            feedback_id = curr.lastrowid

            conn.executemany(
                "insert into aspects(feedback_id, category, sentiment) values (?,?,?)",
                ((feedback_id, a["category"], a["sentiment"]) for a in r["aspects"]),
            )


def normalize_theme(theme: str | None) -> str:
    return " ".join((theme or "").split()).casefold().capitalize()


def _reviews(conn, where="", params=(), *, newest=False, limit=None, offset=0):
    order = "desc" if newest else "asc"
    paging = "limit ? offset ?" if limit is not None else ""
    if limit is not None:
        params = (*params, limit, offset)
    rows = conn.execute(
        f"""with selected as (
            select id, review, label, score, theme, suggestion, review_date
            from feedback {where} order by id {order} {paging}
        )
        select f.id, review, label, score, theme, suggestion, review_date, a.category, a.sentiment, a.id
        from selected f left join aspects a on a.feedback_id = f.id
        order by f.id {order}, a.id""",
        params,
    )
    history = {}
    for review_id, review, label, score, theme, suggestion, day, category, sentiment, aspect_id in rows:
        if review_id not in history:
            history[review_id] = {
                "id": review_id, "review": review, "review_date": day, "label": label,
                "score": score, "theme": theme, "suggestion": suggestion, "aspects": [],
            }
        if aspect_id is not None:
            history[review_id]["aspects"].append({"category": category, "sentiment": sentiment})
    return list(history.values())


def load_history():
    with closing(get_conn()) as conn:
        history = _reviews(conn)
        for review in history:
            del review["id"]
        return history


def history_filter_options():
    with closing(get_conn()) as conn:
        rows = conn.execute("select theme, count(*) from feedback group by theme")
        total = 0
        themes = set()
        for theme, count in rows:
            total += count
            name = normalize_theme(theme)
            if name:
                themes.add(name)
        return total, sorted(themes)


def _history_filter(conn, keyword: str, sentiment: str | None, themes: tuple[str, ...]):
    filters = []
    params = []
    if sentiment is not None:
        filters.append("label = ?")
        params.append(sentiment)
    if themes:
        conn.create_function("normalized_theme", 1, normalize_theme, deterministic=True)
        placeholders = ", ".join("?" for _ in themes)
        filters.append(f"normalized_theme(theme) in ({placeholders})")
        params.extend(themes)
    if keyword.strip():
        conn.create_function("lower_text", 1, lambda text: (text or "").lower(), deterministic=True)
        filters.append(
            "(instr(lower_text(review), ?) > 0 or instr(lower_text(theme), ?) > 0 "
            "or instr(lower_text(suggestion), ?) > 0)"
        )
        params.extend([keyword.strip().lower()] * 3)
    return ("where " + " and ".join(filters) if filters else ""), tuple(params)


def load_history_page(page, page_size, keyword="", sentiment=None, themes=()):
    with closing(get_conn()) as conn, conn:
        conn.execute("begin")
        where, params = _history_filter(conn, keyword, sentiment, themes)
        count = conn.execute(f"select count(*) from feedback {where}", params).fetchone()[0]
        last_page = max(1, (count + page_size - 1) // page_size)
        page = min(max(1, page), last_page)
        rows = _reviews(conn, where, params, newest=True, limit=page_size, offset=(page - 1) * page_size)
        return rows, count, page, last_page


def load_matching_history(keyword="", sentiment=None, themes=()):
    with closing(get_conn()) as conn:
        where, params = _history_filter(conn, keyword, sentiment, themes)
        return _reviews(conn, where, params, newest=True)


@dataclass
class DashboardStats:
    total: int
    average_score: float
    sentiments: Counter
    aspects: dict[str, Counter]
    aspect_mentions: dict[str, int]
    aspect_complaints: Counter
    themes: Counter
    monthly_themes: Counter


def load_dashboard_stats():
    with closing(get_conn()) as conn, conn:
        conn.execute("begin")
        totals = conn.execute("select label, count(*), sum(score) from feedback group by label").fetchall()
        sentiments = Counter({label: count for label, count, _ in totals})
        total = sum(sentiments.values())
        average = sum(score or 0 for _, _, score in totals) / total if total else 0.0

        aspects = defaultdict(Counter)
        for category, sentiment, count in conn.execute(
            "select category, sentiment, count(*) from aspects group by category, sentiment"
        ):
            aspects[category][sentiment] = count

        mentions = {}
        complaints = Counter()
        for category, review_count, bad_count in conn.execute(
            """select category, count(distinct feedback_id),
                count(distinct case when sentiment = 'negatif' then feedback_id end)
            from aspects group by category"""
        ):
            mentions[category] = review_count
            if bad_count:
                complaints[category] = bad_count

        themes = Counter()
        monthly = Counter()
        for theme, month, count in conn.execute(
            """select theme, substr(review_date, 1, 7), count(*)
            from feedback group by theme, substr(review_date, 1, 7) order by min(id)"""
        ):
            name = normalize_theme(theme)
            if name:
                themes[name] += count
                if month:
                    monthly[month, name] += count

        return DashboardStats(total, average, sentiments, dict(aspects), mentions,
                              complaints, themes, monthly)
