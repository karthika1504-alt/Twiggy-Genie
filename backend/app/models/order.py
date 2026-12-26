from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(
        String(128), nullable=False, default="default", index=True
    )
    restaurant_id: Mapped[str] = mapped_column(
        String(16),
        ForeignKey("restaurants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    # Lifecycle: pending_confirmation -> confirmed | cancelled
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending_confirmation", index=True
    )
    items: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    total_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    eta_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    delivery_address: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    # Single-use token required to transition pending_confirmation -> confirmed
    confirmation_token: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ChatSession(Base):
    """Stores Gemini multi-turn interaction state and user profile per session."""

    __tablename__ = "chat_sessions"

    session_id: Mapped[str] = mapped_column(String(128), primary_key=True, index=True)
    last_interaction_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    profile: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    pending_order_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    pending_high_value_ack: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
