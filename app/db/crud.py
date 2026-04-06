from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import CommentRule, ProcessedComment


def get_active_rules(db: Session, media_id: str | None = None) -> list[CommentRule]:
    if media_id:
        stmt = (
            select(CommentRule)
            .where(CommentRule.is_active.is_(True))
            .where((CommentRule.media_id == media_id) | (CommentRule.media_id.is_(None)))
            .order_by(CommentRule.id.asc())
        )
    else:
        stmt = (
            select(CommentRule)
            .where(CommentRule.is_active.is_(True))
            .where(CommentRule.media_id.is_(None))
            .order_by(CommentRule.id.asc())
        )

    return list(db.execute(stmt).scalars().all())


def get_processed_comment(db: Session, comment_id: str) -> ProcessedComment | None:
    stmt = select(ProcessedComment).where(ProcessedComment.comment_id == comment_id)
    return db.execute(stmt).scalar_one_or_none()


def create_processed_comment(
    db: Session,
    comment_id: str,
    media_id: str | None,
    from_user_id: str | None,
    text: str | None,
    matched_rule_id: int | None,
    status: str = "processed",
) -> ProcessedComment:
    record = ProcessedComment(
        comment_id=comment_id,
        media_id=media_id,
        from_user_id=from_user_id,
        text=text,
        matched_rule_id=matched_rule_id,
        status=status,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def seed_default_rules(db: Session) -> None:
    stmt = select(CommentRule)
    existing = list(db.execute(stmt).scalars().all())
    if existing:
        return

    defaults = [
        CommentRule(
            trigger_type="exact",
            trigger_value="1",
            response_type="private_reply",
            response_text="1번 안내입니다. DM으로 이어서 도와드릴게요.",
        ),
        CommentRule(
            trigger_type="exact",
            trigger_value="2",
            response_type="private_reply",
            response_text="2번 안내입니다. 필요한 정보 보내드릴게요.",
        ),
        CommentRule(
            trigger_type="exact",
            trigger_value="3",
            response_type="private_reply",
            response_text="3번 안내입니다. 자세한 내용은 답장 주세요.",
        ),
    ]
    db.add_all(defaults)
    db.commit()