import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent / "feedback.db"

def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("pragma foreign_keys = on")
    return conn

def init_db():
    conn = get_conn()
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
    conn.commit()
    conn.close()

def save_results(results):
    conn = get_conn()
    for r in results:
        curr = conn.execute(
            "insert into feedback (review, label, score, theme, suggestion) values (?,?,?,?,?)",
            (r["review"], r["label"], r["score"], r["theme"], r["suggestion"]),
        )
        feedback_id = curr.lastrowid

        for a in r["aspects"]:
            conn.execute(
                "insert into aspects(feedback_id, category, sentiment) values (?,?,?)",
                (feedback_id, a["category"], a["sentiment"]),
            )
    conn.commit()
    conn.close()

def load_history():
    conn = get_conn()
    rows = conn.execute(
        "select id, review, label, score, theme, suggestion from feedback"
    ).fetchall()

    history = []
    for id_, review, label, score, theme, suggestion in rows:
        aspect_rows = conn.execute(
            "select category, sentiment from aspects where feedback_id = ?", (id_,),
        ).fetchall()
        history.append({
            "review": review,
            "label": label,
            "score": score,
            "theme": theme,
            "suggestion": suggestion,
            "aspects": [{"category": c, "sentiment": s} for c, s in aspect_rows],
        })
    conn.close()
    return history