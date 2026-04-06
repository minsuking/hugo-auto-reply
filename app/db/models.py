from datetime import datetime
from sqlalchemy import Boolean, DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base


class CommentRule(Base):
    __tablename__ = "comment_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trigger_type: Mapped[str] = mapped_column(String(20), default="contains")  # exact / contains
    trigger_value: Mapped[str] = mapped_column(String(255), index=True)
    response_type: Mapped[str] = mapped_column(String(30), default="private_reply")
    response_text: Mapped[str] = mapped_column(Text)
    media_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ProcessedComment(Base):
    __tablename__ = "processed_comments"
    __table_args__ = (
        UniqueConstraint("comment_id", name="uq_processed_comment_comment_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    comment_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    media_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    from_user_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    matched_rule_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="processed")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)