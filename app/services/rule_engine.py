from dataclasses import dataclass
from sqlalchemy.orm import Session
from app.db import crud
from app.db.models import CommentRule
from app.services.instagram_service import reply_to_comment, send_private_reply
from app.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ParsedCommentEvent:
    comment_id: str
    media_id: str | None
    from_user_id: str | None
    text: str


def normalize_text(text: str) -> str:
    return (text or "").strip()


def match_rule(text: str, rules: list[CommentRule]) -> CommentRule | None:
    normalized = normalize_text(text)

    for rule in rules:
        trigger = normalize_text(rule.trigger_value)

        if rule.trigger_type == "exact" and normalized == trigger:
            return rule

        if rule.trigger_type == "contains" and trigger in normalized:
            return rule

    return None


def parse_comment_events(payload: dict) -> list[ParsedCommentEvent]:
    events: list[ParsedCommentEvent] = []

    entries = payload.get("entry", [])
    for entry in entries:
        changes = entry.get("changes", [])
        for change in changes:
            value = change.get("value", {})

            # 실제 payload 구조가 다를 수 있어서 최대한 넓게 대응
            comment_id = (
                value.get("id")
                or value.get("comment_id")
                or value.get("target_id")
            )
            media_id = value.get("media_id")
            from_user_id = (
                value.get("from", {}).get("id")
                if isinstance(value.get("from"), dict)
                else value.get("from_user_id")
            )
            text = value.get("text") or value.get("message")

            if comment_id and text:
                events.append(
                    ParsedCommentEvent(
                        comment_id=str(comment_id),
                        media_id=str(media_id) if media_id else None,
                        from_user_id=str(from_user_id) if from_user_id else None,
                        text=str(text),
                    )
                )

    return events


async def process_webhook_payload(payload: dict, db: Session) -> list[dict]:
    results: list[dict] = []

    events = parse_comment_events(payload)
    logger.info("Parsed %s comment event(s)", len(events))

    for event in events:
        logger.info(
            "Processing comment_id=%s media_id=%s from_user_id=%s text=%s",
            event.comment_id,
            event.media_id,
            event.from_user_id,
            event.text,
        )

        existing = crud.get_processed_comment(db, event.comment_id)
        if existing:
            logger.info("Skip duplicate comment_id=%s", event.comment_id)
            results.append(
                {
                    "comment_id": event.comment_id,
                    "status": "skipped_duplicate",
                }
            )
            continue

        rules = crud.get_active_rules(db, media_id=event.media_id)
        rule = match_rule(event.text, rules)

        if not rule:
            crud.create_processed_comment(
                db=db,
                comment_id=event.comment_id,
                media_id=event.media_id,
                from_user_id=event.from_user_id,
                text=event.text,
                matched_rule_id=None,
                status="no_rule_matched",
            )
            results.append(
                {
                    "comment_id": event.comment_id,
                    "status": "no_rule_matched",
                }
            )
            continue

        try:
            if rule.response_type == "private_reply":
                api_result = await send_private_reply(
                    comment_id=event.comment_id,
                    message=rule.response_text,
                )
            elif rule.response_type == "public_reply":
                api_result = await reply_to_comment(
                    comment_id=event.comment_id,
                    message=rule.response_text,
                )
            else:
                raise ValueError(f"Unsupported response_type: {rule.response_type}")

            crud.create_processed_comment(
                db=db,
                comment_id=event.comment_id,
                media_id=event.media_id,
                from_user_id=event.from_user_id,
                text=event.text,
                matched_rule_id=rule.id,
                status="replied",
            )

            results.append(
                {
                    "comment_id": event.comment_id,
                    "status": "replied",
                    "rule_id": rule.id,
                    "api_result": api_result,
                }
            )

        except Exception as exc:
            logger.exception("Failed to reply comment_id=%s", event.comment_id)

            crud.create_processed_comment(
                db=db,
                comment_id=event.comment_id,
                media_id=event.media_id,
                from_user_id=event.from_user_id,
                text=event.text,
                matched_rule_id=rule.id,
                status=f"error:{type(exc).__name__}",
            )

            results.append(
                {
                    "comment_id": event.comment_id,
                    "status": "error",
                    "error": str(exc),
                }
            )

    return results