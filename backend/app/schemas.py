"""Pydantic request/response models for the task 2/5 MVP.

All responses are JSON under /api/v1. Errors are always
{"code": "<snake_case>", "message": "..."}.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class ErrorResponse(BaseModel):
    code: str
    message: str


# --- agent sessions (task 1 contract, mock) -------------------------------

class SessionCreateRequest(BaseModel):
    source_channel: str = "unknown"


class SessionCreateResponse(BaseModel):
    session_id: str
    token: str


class MessageRequest(BaseModel):
    text: str


class Progress(BaseModel):
    done: int
    total: int
    fields: list[str]


class MessageResponse(BaseModel):
    reply: str
    quick_replies: list[str] = []
    progress: Progress
    actions: list[str] = []
    policy: dict | None = None


class SessionStateResponse(BaseModel):
    session_id: str
    candidate_id: str
    source_channel: str
    status: str
    progress: Progress
    slots: dict
    messages: list[dict]


# --- consent (task 5 contract, mock) --------------------------------------

class ConsentSubmitRequest(BaseModel):
    session_id: str
    version: str
    accepted: bool


class ConsentSubmitResponse(BaseModel):
    version: str
    accepted: bool
    consented_at: str
    retention_until: str | None = None


class ConsentCurrentResponse(BaseModel):
    version: str
    collects: list[str]
    does_not_collect: list[str]
    purpose: str
    retention_days: int
    rights: list[str]
    phone_hotline: str


# --- policy (mock knowledge base) -----------------------------------------

class PolicyAnswerResponse(BaseModel):
    question: str
    answer: str
    sources: list[str]
    disclaimer: str


# --- stations / bookings (task 3 contract, mock) --------------------------

class SlotInfo(BaseModel):
    start: str
    remaining: int


class StationResponse(BaseModel):
    id: str
    name: str
    distance_km: float
    open_quota: int
    slots: list[SlotInfo]


class BookingCreateRequest(BaseModel):
    session_id: str
    station_id: str
    slot_start: str


class BookingResponse(BaseModel):
    id: str
    candidate_id: str
    station_id: str
    station_name: str
    slot_start: str
    status: str


class BookingUpdateRequest(BaseModel):
    slot_start: str | None = None
    status: str | None = None


# --- self-service (task 5 rights, mock) -----------------------------------

class MeResponse(BaseModel):
    candidate_id: str
    name_masked: str | None = None
    phone_masked: str | None = None
    birth_ym: str | None = None
    area_text: str | None = None
    job_type: str | None = None
    has_ebike: bool | None = None
    start_text: str | None = None
    status: str
    consent_version: str | None = None
    consent_at: str | None = None
    retention_until: str | None = None


class MeUpdateRequest(BaseModel):
    area_text: str | None = None
    job_type: str | None = None
    has_ebike: bool | None = None
    start_text: str | None = None
    birth_ym: str | None = None


class WithdrawResponse(BaseModel):
    deleted: bool
    candidate_id: str


# --- vault (task 5 contract, mock) ----------------------------------------

class TokenizeRequest(BaseModel):
    type: str
    value: str


class TokenizeResponse(BaseModel):
    token: str
    masked: str
