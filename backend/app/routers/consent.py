"""Consent + self-service rights endpoints — task 5 contract, MOCK.

POST /api/v1/consent            submit consent (version + time recorded)
GET  /api/v1/consent/current    current consent text (v1.0)
GET  /api/v1/me                view my info (masked)
PATCH /api/v1/me               correct my info
GET  /api/v1/me/export         download a copy (JSON)
POST /api/v1/me/withdraw       withdraw consent + delete everything
POST /api/v1/vault/tokenize    mock vault tokenize

Auth for /me: X-Session-Token header == agent session id (the job-seeker
session token per the contract; staff Bearer JWT is NOT used here).
"""
from __future__ import annotations
from ..utcnow import utcnow

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    CONSENT_RETENTION_DAYS,
    CONSENT_VERSION,
    AgentSession,
    Booking,
    Candidate,
    ConsentRecord,
    Event,
    RightsRequest,
)
from ..schemas import (
    ConsentCurrentResponse,
    ConsentSubmitRequest,
    ConsentSubmitResponse,
    MeResponse,
    MeUpdateRequest,
    TokenizeRequest,
    TokenizeResponse,
    WithdrawResponse,
)
from ..services.agent import mask_name, mask_phone
from ..services.seed import seed_stations_and_policies

router = APIRouter(prefix="/api/v1", tags=["consent-rights"])

PHONE_HOTLINE = "400-000-0000"

CONSENT_TEXT = {
    "collects": ["姓名", "手机号", "出生年月", "所在区域", "工作类型", "有无电动车", "可到岗时间"],
    "does_not_collect": ["身份证号", "银行卡号", "家庭住址门牌号", "人脸照片", "位置实时轨迹"],
    "purpose": "仅用于骑手报名、站点推荐与到站面试预约；录用与淘汰始终由人确认，AI 不做决定。",
    "retention_days": CONSENT_RETENTION_DAYS,
    "rights": ["查看我的信息", "更正我的信息", "下载信息副本", "撤回授权并删除", "联系人工"],
}


@router.get("/consent/current", response_model=ConsentCurrentResponse)
def consent_current():
    return ConsentCurrentResponse(
        version=CONSENT_VERSION,
        collects=CONSENT_TEXT["collects"],
        does_not_collect=CONSENT_TEXT["does_not_collect"],
        purpose=CONSENT_TEXT["purpose"],
        retention_days=CONSENT_TEXT["retention_days"],
        rights=CONSENT_TEXT["rights"],
        phone_hotline=PHONE_HOTLINE,
    )


@router.post("/consent", response_model=ConsentSubmitResponse)
def submit_consent(body: ConsentSubmitRequest, db: Session = Depends(get_db)):
    if body.version != CONSENT_VERSION:
        raise HTTPException(status_code=400, detail=f"unknown consent version: {body.version}")
    sess = db.query(AgentSession).filter(AgentSession.id == body.session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="session not found")
    now = utcnow()
    retention = now + timedelta(days=CONSENT_RETENTION_DAYS) if body.accepted else None
    db.add(ConsentRecord(candidate_id=sess.candidate_id, version=body.version, accepted=body.accepted, consented_at=now))
    cand = db.query(Candidate).filter(Candidate.id == sess.candidate_id).first()
    if cand and body.accepted:
        cand.consent_version = body.version
        cand.consent_at = now
        cand.retention_until = retention
        cand.status = "collecting"
        cand.updated_at = now
    db.commit()
    return ConsentSubmitResponse(
        version=body.version,
        accepted=body.accepted,
        consented_at=now.isoformat() + "Z",
        retention_until=retention.isoformat() + "Z" if retention else None,
    )


def _candidate_from_token(db: Session, token: str | None) -> Candidate:
    if not token:
        raise HTTPException(status_code=401, detail="missing session token")
    sess = db.query(AgentSession).filter(AgentSession.id == token).first()
    if not sess or sess.status == "withdrawn":
        raise HTTPException(status_code=401, detail="invalid session token")
    cand = db.query(Candidate).filter(Candidate.id == sess.candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="candidate not found")
    return cand


def _me_payload(cand: Candidate) -> MeResponse:
    return MeResponse(
        candidate_id=cand.id,
        name_masked=cand.name_token,
        phone_masked=cand.phone_token,
        birth_ym=cand.birth_ym,
        area_text=cand.area_text,
        job_type=cand.job_type,
        has_ebike=cand.has_ebike,
        start_text=cand.start_text,
        status=cand.status,
        consent_version=cand.consent_version,
        consent_at=cand.consent_at.isoformat() + "Z" if cand.consent_at else None,
        retention_until=cand.retention_until.isoformat() + "Z" if cand.retention_until else None,
    )


@router.get("/me", response_model=MeResponse)
def view_me(x_session_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    cand = _candidate_from_token(db, x_session_token)
    db.add(RightsRequest(candidate_id=cand.id, kind="view"))
    db.commit()
    return _me_payload(cand)


@router.patch("/me", response_model=MeResponse)
def correct_me(
    body: MeUpdateRequest,
    x_session_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    cand = _candidate_from_token(db, x_session_token)
    for field in ("area_text", "job_type", "has_ebike", "start_text", "birth_ym"):
        value = getattr(body, field)
        if value is not None:
            setattr(cand, field, value)
    cand.updated_at = utcnow()
    db.add(RightsRequest(candidate_id=cand.id, kind="correct"))
    db.add(Event(event_type="candidate.updated", candidate_id=cand.id, payload={"fields": [f for f in ("area_text", "job_type", "has_ebike", "start_text", "birth_ym") if getattr(body, f) is not None]}))
    db.commit()
    return _me_payload(cand)


@router.get("/me/export")
def export_me(x_session_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    cand = _candidate_from_token(db, x_session_token)
    db.add(RightsRequest(candidate_id=cand.id, kind="export"))
    db.commit()
    payload = _me_payload(cand).model_dump()
    payload["exported_at"] = utcnow().isoformat() + "Z"
    payload["note"] = "本副本仅含您提交给本服务的信息（姓名与手机号为掩码形式）。"
    return payload


@router.post("/me/withdraw", response_model=WithdrawResponse)
def withdraw_me(x_session_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    cand = _candidate_from_token(db, x_session_token)
    candidate_id = cand.id
    db.add(RightsRequest(candidate_id=candidate_id, kind="withdraw"))
    db.query(Booking).filter(Booking.candidate_id == candidate_id).delete()
    db.query(AgentSession).filter(AgentSession.candidate_id == candidate_id).delete()
    db.query(ConsentRecord).filter(ConsentRecord.candidate_id == candidate_id).delete()
    db.query(Candidate).filter(Candidate.id == candidate_id).delete()
    db.commit()
    return WithdrawResponse(deleted=True, candidate_id=candidate_id)


@router.post("/vault/tokenize", response_model=TokenizeResponse)
def vault_tokenize(body: TokenizeRequest, db: Session = Depends(get_db)):
    """Mock vault: returns a synthetic token + mask. No real value is stored."""
    seed_stations_and_policies(db)
    if body.type == "phone":
        token = f"tok-phone-{body.value[-4:]}" if len(body.value) >= 4 else "tok-phone-0000"
        return TokenizeResponse(token=token, masked=mask_phone(body.value))
    if body.type == "name":
        token = f"tok-name-{abs(hash(body.value)) % 10000:04d}"
        return TokenizeResponse(token=token, masked=mask_name(body.value))
    raise HTTPException(status_code=400, detail="unsupported tokenize type")
