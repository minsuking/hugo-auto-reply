import json
from typing import Any, Dict, Iterable, Optional

import requests

from app.config import settings
from app.db import get_conn, utc_now


def iter_comment_changes(payload: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    """
    Instagram webhook payload에서 comment change만 방어적으로 추출.
    """
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "comments":
                continue

            value = change.get("value", {})
            yield {
                "comment_id": value.get("id") or value.get("comment_id"),
                "media_id": value.get("media", {}).get("id") or value.get("media_id"),
                "parent_id": value.get("parent_id"),
                "from_id": value.get("from", {}).get("id"),
                "username": value.get("from", {}).get("username"),
                "text": value.get("text", "") or "",
                "created_time": value.get("created_time"),
                "raw": change,
            }


def save_comment_if_new(comment: Dict[str, Any]) -> bool:
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT 1 FROM comment_events WHERE comment_id = ?",
            (comment["comment_id"],),
        ).fetchone()
        if exists:
            return False

        conn.execute(
            """
            INSERT INTO comment_events (
                comment_id, media_id, parent_id, from_id,
                username, text, created_time, raw_payload, inserted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                comment["comment_id"],
                comment["media_id"],
                comment["parent_id"],
                comment["from_id"],
                comment["username"],
                comment["text"],
                comment["created_time"],
                json.dumps(comment["raw"], ensure_ascii=False),
                utc_now(),
            ),
        )
        return True


def keyword_matched(text: str) -> bool:
    lowered = (text or "").strip().lower()
    if not lowered:
        return False
    return any(keyword in lowered for keyword in settings.AUTO_REPLY_KEYWORDS)


def create_reply_job(comment_id: str) -> bool:
    now = utc_now()
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT 1 FROM reply_jobs WHERE comment_id = ?",
            (comment_id,),
        ).fetchone()
        if exists:
            return False

        conn.execute(
            """
            INSERT INTO reply_jobs (
                comment_id, status, fail_reason, sent_message_id, created_at, updated_at
            ) VALUES (?, 'pending', NULL, NULL, ?, ?)
            """,
            (comment_id, now, now),
        )
        return True


def update_reply_job(
    comment_id: str,
    status: str,
    fail_reason: Optional[str] = None,
    sent_message_id: Optional[str] = None,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE reply_jobs
            SET status = ?, fail_reason = ?, sent_message_id = ?, updated_at = ?
            WHERE comment_id = ?
            """,
            (status, fail_reason, sent_message_id, utc_now(), comment_id),
        )


def send_private_reply(comment_id: str, message_text: str) -> Dict[str, Any]:
    if not settings.META_ACCESS_TOKEN:
        raise RuntimeError("META_ACCESS_TOKEN is missing")
    if not settings.META_SEND_NODE_ID:
        raise RuntimeError("META_SEND_NODE_ID is missing")

    url = f"https://graph.facebook.com/v25.0/{settings.META_SEND_NODE_ID}/messages"
    headers = {
        "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "recipient": {"comment_id": comment_id},
        "message": {"text": message_text},
    }

    response = requests.post(url, headers=headers, json=payload, timeout=30)

    try:
        data = response.json()
    except Exception:
        data = {"raw_text": response.text}

    if response.status_code >= 400:
        raise RuntimeError(
            f"Meta send failed: status={response.status_code}, body={data}"
        )

    return data


def process_comment_event(comment: Dict[str, Any]) -> None:
    comment_id = comment.get("comment_id")
    if not comment_id:
        return

    is_new = save_comment_if_new(comment)
    if not is_new:
        return

    if not keyword_matched(comment.get("text", "")):
        return

    created = create_reply_job(comment_id)
    if not created:
        return

    try:
        result = send_private_reply(comment_id, settings.AUTO_REPLY_MESSAGE)
        message_id = (
            result.get("message_id")
            or result.get("recipient_id")
            or json.dumps(result, ensure_ascii=False)
        )
        update_reply_job(comment_id, "sent", sent_message_id=str(message_id))
    except Exception as exc:
        update_reply_job(comment_id, "failed", fail_reason=str(exc))