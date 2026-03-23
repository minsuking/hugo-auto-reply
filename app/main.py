from fastapi import FastAPI

from app.config import settings
from app.db import get_conn, init_db
from app.webhook import router as webhook_router

app = FastAPI(title="Instagram Auto Reply MVP")


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "env": settings.APP_ENV,
    }


@app.get("/debug/comments")
def debug_comments():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT comment_id, media_id, username, text, created_time, inserted_at
            FROM comment_events
            ORDER BY id DESC
            LIMIT 100
            """
        ).fetchall()
        return [dict(row) for row in rows]


@app.get("/debug/jobs")
def debug_jobs():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT comment_id, status, fail_reason, sent_message_id, created_at, updated_at
            FROM reply_jobs
            ORDER BY id DESC
            LIMIT 100
            """
        ).fetchall()
        return [dict(row) for row in rows]


app.include_router(webhook_router)