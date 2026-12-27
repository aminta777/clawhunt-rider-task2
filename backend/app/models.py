"""SQLAlchemy models for the ClawHunt 1807 task 2/5 MVP (job-seeker H5).

Schema follows the shared contract v1 (candidate / station / booking /
consent / events). Values are SYNTHETIC ONLY: names and phones are stored
as masked tokens, never as real personal data. Real values live only in
task 5's vault; this MVP stores the token + mask.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .utcnow import utcnow


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid.uuid4())


# The 7 signup slots, in collection order.
SLOT_ORDER = ["name", "phone", "birth_ym", "area_text", "job_type", "has_ebike", "start_text"]
SLOT_LABELS = {
    "name": "姓名",
    "phone": "手机号",
    "birth_ym": "出生年月",
    "area_text": "所在区域",
    "job_type": "工作类型",
    "has_ebike": "有无电动车",
    "start_text": "可到岗时间",
}

CONSENT_VERSION = "v1.0"
CONSENT_RETENTION_DAYS = 180


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    # Masked tokens only, e.g. "王**" / "138****8000". Never a real value.
    name_token: Mapped[str | None] = mapped_column(String, nullable=True)
    phone_token: Mapped[str | None] = mapped_column(String, nullable=True)
    birth_ym: Mapped[str | None] = mapped_column(String, nullable=True)
    area_text: Mapped[str | None] = mapped_column(String, nullable=True)
    job_type: Mapped[str | None] = mapped_column(String, nullable=True)
    has_ebike: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    start_text: Mapped[str | None] = mapped_column(String, nullable=True)
    experience_text: Mapped[str | None] = mapped_column(String, nullable=True)
    health_cert: Mapped[str | None] = mapped_column(String, nullable=True)
    source_channel: Mapped[str] = mapped_column(String, nullable=False, default="unknown")
    station_id: Mapped[str | None] = mapped_column(String, nullable=True)
    # new|collecting|complete|booked|interviewed|hired|rejected|handoff
    status: Mapped[str] = mapped_column(String, nullable=False, default="new")
    consent_version: Mapped[str | None] = mapped_column(String, nullable=True)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    sessions: Mapped[list["AgentSession"]] = relationship(back_populates="candidate")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="candidate")


class AgentSession(Base):
    __tablename__ = "agent_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    candidate_id: Mapped[str] = mapped_column(String, ForeignKey("candidates.id"), nullable=False)
    source_channel: Mapped[str] = mapped_column(String, nullable=False, default="unknown")
    # JSON: {"name": "...", ...} collected slot values (masked where PII)
    slots: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # JSON: [{"role": "ai"|"user", "text": "..."}]
    messages: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    candidate: Mapped["Candidate"] = relationship(back_populates="sessions")


class Station(Base):
    __tablename__ = "stations"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    open_quota: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    candidate_id: Mapped[str] = mapped_column(String, ForeignKey("candidates.id"), nullable=False)
    station_id: Mapped[str] = mapped_column(String, nullable=False)
    slot_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # booked|cancelled|done|no_show
    status: Mapped[str] = mapped_column(String, nullable=False, default="booked")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    candidate: Mapped["Candidate"] = relationship(back_populates="bookings")


class PolicyArticle(Base):
    __tablename__ = "policy_articles"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    topic: Mapped[str] = mapped_column(String, nullable=False)
    question: Mapped[str] = mapped_column(String, nullable=False)
    answer: Mapped[str] = mapped_column(String, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    city: Mapped[str] = mapped_column(String, nullable=False, default="*")


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    candidate_id: Mapped[str] = mapped_column(String, ForeignKey("candidates.id"), nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    accepted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    consented_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class RightsRequest(Base):
    __tablename__ = "rights_requests"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    candidate_id: Mapped[str | None] = mapped_column(String, nullable=True)
    # view|correct|export|withdraw|contact_human
    kind: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="done")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Event(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    # candidate.created|candidate.updated|candidate.completed|
    # booking.created|booking.cancelled|handoff.requested
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    candidate_id: Mapped[str | None] = mapped_column(String, nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
