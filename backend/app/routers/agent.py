"""Agent session endpoints — task 1 contract, MOCK implementation.

POST /api/v1/agent/sessions
POST /api/v1/agent/sessions/{id}/messages
GET  /api/v1/agent/sessions/{id}
POST /api/v1/agent/sessions/{id}/handoff
"""
from __future__ import annotations
from ..utcnow import utcnow

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AgentSession, Candidate, ConsentRecord, Event
from ..models import CONSENT_RETENTION_DAYS, SLOT_ORDER
from ..schemas import (
    MessageRequest,
    MessageResponse,
    Progress,
    SessionCreateRequest,
    SessionCreateResponse,
    SessionStateResponse,
)
from ..services import agent as agent_svc
from ..services.seed import seed_stations_and_policies

router = APIRouter(prefix="/api/v1/agent", tags=["agent"])


def _get_session(db: Session, session_id: str) -> AgentSession:
    s = db.query(AgentSession).filter(AgentSession.id == session_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="session not found")
    return s


def _consented(db: Session, candidate_id: str) -> bool:
    return (
        db.query(ConsentRecord)
        .filter(ConsentRecord.candidate_id == candidate_id, ConsentRecord.accepted.is_(True))
        .first()
        is not None
    )


def _emit(db: Session, event_type: str, candidate_id: str | None, payload: dict | None = None):
    db.add(Event(event_type=event_type, candidate_id=candidate_id, payload=payload or {}))


@router.post("/sessions", response_model=SessionCreateResponse, status_code=201)
def create_session(body: SessionCreateRequest, db: Session = Depends(get_db)):
    seed_stations_and_policies(db)
    cand = Candidate(source_channel=body.source_channel, status="new")
    db.add(cand)
    db.flush()
    sess = AgentSession(
        candidate_id=cand.id,
        source_channel=body.source_channel,
        slots={},
        messages=[{"role": "ai", "text": agent_svc.opening_message()}],
    )
    db.add(sess)
    _emit(db, "candidate.created", cand.id, {"source_channel": body.source_channel})
    db.commit()
    return SessionCreateResponse(session_id=sess.id, token=sess.id)


@router.get("/sessions/{session_id}", response_model=SessionStateResponse)
def get_session(session_id: str, db: Session = Depends(get_db)):
    sess = _get_session(db, session_id)
    slots = sess.slots or {}
    return SessionStateResponse(
        session_id=sess.id,
        candidate_id=sess.candidate_id,
        source_channel=sess.source_channel,
        status=sess.status,
        progress=Progress(**agent_svc.progress_of(slots)),
        slots=slots,
        messages=sess.messages or [],
    )


@router.post("/sessions/{session_id}/messages", response_model=MessageResponse)
def post_message(session_id: str, body: MessageRequest, db: Session = Depends(get_db)):
    sess = _get_session(db, session_id)
    if sess.status == "withdrawn":
        raise HTTPException(status_code=410, detail="session withdrawn")
    if not _consented(db, sess.candidate_id):
        raise HTTPException(status_code=403, detail="consent required before chatting")
    text = (body.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text must not be empty")

    def policy_lookup(topic: str):
        from ..models import PolicyArticle

        row = db.query(PolicyArticle).filter(PolicyArticle.topic == topic).first()
        if not row:
            return None
        return {"question": row.question, "answer": row.answer, "source": row.source}

    slots = dict(sess.slots or {})
    result = agent_svc.handle_message(slots, text, policy_lookup)
    messages = list(sess.messages or [])
    messages.append({"role": "user", "text": text})
    messages.append({"role": "ai", "text": result["reply"]})
    sess.messages = messages
    sess.slots = slots
    sess.updated_at = utcnow()

    cand = db.query(Candidate).filter(Candidate.id == sess.candidate_id).first()
    if cand:
        cand.name_token = slots.get("name")
        cand.phone_token = slots.get("phone")
        cand.birth_ym = slots.get("birth_ym")
        cand.area_text = slots.get("area_text")
        cand.job_type = slots.get("job_type")
        cand.has_ebike = slots.get("has_ebike")
        cand.start_text = slots.get("start_text")
        cand.status = "complete" if result["completed"] else "collecting"
        cand.updated_at = utcnow()
        if result["completed"] and cand.status == "complete":
            _emit(db, "candidate.completed", cand.id, {"slots": list(slots.keys())})
    db.commit()
    return MessageResponse(
        reply=result["reply"],
        quick_replies=result["quick_replies"],
        progress=Progress(**agent_svc.progress_of(slots)),
        actions=result["actions"],
        policy=result["policy"],
    )


@router.post("/sessions/{session_id}/handoff")
def handoff(session_id: str, db: Session = Depends(get_db)):
    sess = _get_session(db, session_id)
    cand = db.query(Candidate).filter(Candidate.id == sess.candidate_id).first()
    if cand:
        cand.status = "handoff"
        cand.updated_at = utcnow()
    _emit(db, "handoff.requested", sess.candidate_id, {"session_id": session_id})
    db.commit()
    return {"status": "handoff_requested", "phone_hotline": "400-000-0000"}
