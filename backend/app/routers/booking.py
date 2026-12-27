"""Policy Q&A + stations + bookings — task 1/3 contracts, MOCK.

GET  /api/v1/policy/answer?q=
GET  /api/v1/stations?lat=&lng=
GET  /api/v1/stations/{id}/slots
POST /api/v1/bookings
GET  /api/v1/bookings/{id}
PATCH /api/v1/bookings/{id}   (reschedule via slot_start, cancel via status)
"""
from __future__ import annotations
from ..utcnow import utcnow

import math
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AgentSession, Booking, Candidate, Event, PolicyArticle, Station
from ..schemas import BookingCreateRequest, BookingResponse, BookingUpdateRequest, PolicyAnswerResponse, SlotInfo, StationResponse
from ..services.seed import seed_stations_and_policies, slot_list_for

router = APIRouter(prefix="/api/v1", tags=["policy-stations-bookings"])

DISCLAIMER = "本回答来自平台政策库，仅供参考；具体以站点现场说明与合同为准。"
STATION_PHONE = "400-000-0001"  # synthetic station virtual number (mock)


def _haversine_km(lat1, lng1, lat2, lng2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 1)


@router.get("/policy/answer", response_model=PolicyAnswerResponse)
def policy_answer(q: str = Query(default=""), db: Session = Depends(get_db)):
    seed_stations_and_policies(db)
    articles = db.query(PolicyArticle).all()
    best = None
    for a in articles:
        if a.topic in q or any(kw in q for kw in a.question):
            best = a
            break
    if best is None:
        # Fallback: keyword scan over the question text.
        for a in articles:
            if any(kw in q for kw in ("保险", "社保")) and a.topic == "insurance":
                best = a
                break
            if any(kw in q for kw in ("工资", "薪资", "钱", "收入")) and a.topic == "pay":
                best = a
                break
            if any(kw in q for kw in ("体检", "健康证")) and a.topic == "health":
                best = a
                break
            if "补贴" in q and a.topic == "subsidy":
                best = a
                break
            if any(kw in q for kw in ("带什么", "准备", "面试")) and a.topic == "onboarding":
                best = a
                break
    if best is None:
        return PolicyAnswerResponse(
            question=q,
            answer="这个问题我暂时答不上来，已为您转人工，招聘专员会尽快回复您。",
            sources=[],
            disclaimer=DISCLAIMER,
        )
    return PolicyAnswerResponse(
        question=best.question, answer=best.answer, sources=[best.source], disclaimer=DISCLAIMER
    )


@router.get("/stations", response_model=list[StationResponse])
def list_stations(
    lat: float = Query(default=39.9042),
    lng: float = Query(default=116.4074),
    db: Session = Depends(get_db),
):
    seed_stations_and_policies(db)
    out = []
    for st in db.query(Station).order_by(Station.id).all():
        booked = db.query(Booking).filter(Booking.station_id == st.id, Booking.status == "booked").count()
        out.append(
            StationResponse(
                id=st.id,
                name=st.name,
                distance_km=_haversine_km(lat, lng, st.lat, st.lng),
                open_quota=st.open_quota,
                slots=[SlotInfo(**s) for s in slot_list_for(st.id, booked)],
            )
        )
    out.sort(key=lambda s: s.distance_km)
    return out


@router.get("/stations/{station_id}/slots", response_model=list[SlotInfo])
def station_slots(station_id: str, db: Session = Depends(get_db)):
    seed_stations_and_policies(db)
    st = db.query(Station).filter(Station.id == station_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="station not found")
    booked = db.query(Booking).filter(Booking.station_id == station_id, Booking.status == "booked").count()
    return [SlotInfo(**s) for s in slot_list_for(station_id, booked)]


@router.post("/bookings", response_model=BookingResponse, status_code=201)
def create_booking(body: BookingCreateRequest, db: Session = Depends(get_db)):
    sess = db.query(AgentSession).filter(AgentSession.id == body.session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="session not found")
    st = db.query(Station).filter(Station.id == body.station_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="station not found")
    try:
        slot_start = datetime.fromisoformat(body.slot_start.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid slot_start")
    available = {s["start"] for s in slot_list_for(st.id, 0)}
    # Accept any slot the seed generates (compare by minute precision).
    slot_key = slot_start.replace(tzinfo=None).isoformat() + "Z"
    if slot_key not in available and body.slot_start not in available:
        raise HTTPException(status_code=400, detail="slot not available")
    booking = Booking(candidate_id=sess.candidate_id, station_id=st.id, slot_start=slot_start.replace(tzinfo=None), status="booked")
    db.add(booking)
    cand = db.query(Candidate).filter(Candidate.id == sess.candidate_id).first()
    if cand:
        cand.station_id = st.id
        cand.status = "booked"
        cand.updated_at = utcnow()
    db.add(Event(event_type="booking.created", candidate_id=sess.candidate_id, payload={"station_id": st.id, "slot_start": body.slot_start}))
    db.commit()
    return BookingResponse(
        id=booking.id,
        candidate_id=booking.candidate_id,
        station_id=st.id,
        station_name=st.name,
        slot_start=booking.slot_start.isoformat() + "Z",
        status=booking.status,
    )


@router.get("/bookings/{booking_id}", response_model=BookingResponse)
def get_booking(booking_id: str, db: Session = Depends(get_db)):
    b = db.query(Booking).filter(Booking.id == booking_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="booking not found")
    st = db.query(Station).filter(Station.id == b.station_id).first()
    return BookingResponse(
        id=b.id,
        candidate_id=b.candidate_id,
        station_id=b.station_id,
        station_name=st.name if st else b.station_id,
        slot_start=b.slot_start.isoformat() + "Z",
        status=b.status,
    )


@router.patch("/bookings/{booking_id}", response_model=BookingResponse)
def update_booking(booking_id: str, body: BookingUpdateRequest, db: Session = Depends(get_db)):
    b = db.query(Booking).filter(Booking.id == booking_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="booking not found")
    if body.slot_start:
        try:
            b.slot_start = datetime.fromisoformat(body.slot_start.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid slot_start")
    if body.status:
        if body.status not in ("booked", "cancelled", "done", "no_show"):
            raise HTTPException(status_code=400, detail="invalid status")
        b.status = body.status
        if body.status == "cancelled":
            db.add(Event(event_type="booking.cancelled", candidate_id=b.candidate_id, payload={"booking_id": b.id}))
            cand = db.query(Candidate).filter(Candidate.id == b.candidate_id).first()
            if cand and cand.status == "booked":
                cand.status = "complete"
    b.updated_at = utcnow()
    db.commit()
    st = db.query(Station).filter(Station.id == b.station_id).first()
    return BookingResponse(
        id=b.id,
        candidate_id=b.candidate_id,
        station_id=b.station_id,
        station_name=st.name if st else b.station_id,
        slot_start=b.slot_start.isoformat() + "Z",
        status=b.status,
    )
