"""Contract tests for the ClawHunt 1807 task 2/5 MVP (job-seeker H5).

Pins the shared contract v1 as implemented by the mock backend:
- /api/v1 prefix, JSON, error body {code, message}
- agent sessions: 7-slot signup, progress x/7, actions incl. show_stations
- consent: version + time recorded, decline path keeps the phone exit
- policy answers carry a source + disclaimer
- stations / bookings (mock task 3), self-service rights (mock task 5)
- AI identity banner present in every screen (source check)
- session resume (server state) + localStorage recovery helpers

All data is SYNTHETIC (placeholder name / reserved example number).
Tests run against the real backend app on a fresh temp SQLite DB.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WEB_SRC = REPO_ROOT / "web" / "src"

# Synthetic test persona (placeholder values only).
TEST_NAME = "王小明"
TEST_PHONE = "13800138000"
SLOT_ANSWERS = [
    TEST_NAME,          # name
    TEST_PHONE,         # phone
    "1998-05",          # birth_ym
    "朝阳区",           # area_text
    "全职",             # job_type
    "有",               # has_ebike
    "明天",             # start_text
]


def _new_consented_session(client):
    r = client.post("/api/v1/agent/sessions", json={"source_channel": "douyin"})
    assert r.status_code == 201, r.text
    sid = r.json()["session_id"]
    r = client.post("/api/v1/consent", json={"session_id": sid, "version": "v1.0", "accepted": True})
    assert r.status_code == 200, r.text
    return sid


def _drive_slots(client, sid, answers=SLOT_ANSWERS):
    last = None
    for i, text in enumerate(answers, start=1):
        r = client.post(f"/api/v1/agent/sessions/{sid}/messages", json={"text": text})
        assert r.status_code == 200, r.text
        last = r.json()
        assert last["progress"]["done"] == i, last
        assert last["progress"]["total"] == 7
    return last


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_error_shape_on_unknown_session(client):
    r = client.get("/api/v1/agent/sessions/does-not-exist")
    assert r.status_code == 404
    body = r.json()
    assert set(body.keys()) == {"code", "message"}
    assert body["code"] == "not_found"


def test_consent_current_text(client):
    r = client.get("/api/v1/consent/current")
    assert r.status_code == 200
    body = r.json()
    assert body["version"] == "v1.0"
    assert len(body["collects"]) == 7
    assert "身份证号" in body["does_not_collect"]
    assert body["retention_days"] == 180
    assert len(body["rights"]) == 5
    assert body["phone_hotline"] == "400-000-0000"


def test_messages_blocked_before_consent(client):
    r = client.post("/api/v1/agent/sessions", json={"source_channel": "wechat"})
    sid = r.json()["session_id"]
    r = client.post(f"/api/v1/agent/sessions/{sid}/messages", json={"text": "你好"})
    assert r.status_code == 403
    assert r.json()["code"] == "forbidden"


def test_consent_wrong_version_rejected(client):
    r = client.post("/api/v1/agent/sessions", json={"source_channel": "baidu"})
    sid = r.json()["session_id"]
    r = client.post("/api/v1/consent", json={"session_id": sid, "version": "v9.9", "accepted": True})
    assert r.status_code == 400
    assert r.json()["code"] == "bad_request"


def test_consent_decline_records_refusal_and_keeps_phone_exit(client):
    r = client.post("/api/v1/agent/sessions", json={"source_channel": "offline"})
    sid = r.json()["session_id"]
    r = client.post("/api/v1/consent", json={"session_id": sid, "version": "v1.0", "accepted": False})
    assert r.status_code == 200
    body = r.json()
    assert body["accepted"] is False
    assert body["retention_until"] is None
    # Declining still blocks the chat; the phone exit is the way forward.
    r = client.post(f"/api/v1/agent/sessions/{sid}/messages", json={"text": "你好"})
    assert r.status_code == 403
    cur = client.get("/api/v1/consent/current").json()
    assert cur["phone_hotline"] == "400-000-0000"


def test_consent_accept_records_version_and_time(client):
    r = client.post("/api/v1/agent/sessions", json={"source_channel": "douyin"})
    sid = r.json()["session_id"]
    before = datetime.utcnow()
    r = client.post("/api/v1/consent", json={"session_id": sid, "version": "v1.0", "accepted": True})
    assert r.status_code == 200
    body = r.json()
    assert body["version"] == "v1.0"
    assert body["accepted"] is True
    consented_at = datetime.fromisoformat(body["consented_at"].replace("Z", ""))
    assert before - timedelta(seconds=5) <= consented_at <= datetime.utcnow() + timedelta(seconds=5)
    retention = datetime.fromisoformat(body["retention_until"].replace("Z", ""))
    assert (retention - consented_at).days == 180


def test_full_seven_slot_signup(client):
    sid = _new_consented_session(client)
    last = _drive_slots(client, sid)
    assert "show_stations" in last["actions"]
    assert last["progress"]["fields"] == ["姓名", "手机号", "出生年月", "所在区域", "工作类型", "有无电动车", "可到岗时间"]
    state = client.get(f"/api/v1/agent/sessions/{sid}").json()
    assert state["progress"]["done"] == 7
    assert state["slots"]["job_type"] == "fulltime"
    assert state["slots"]["has_ebike"] is True
    assert state["slots"]["birth_ym"] == "1998-05"
    # Masked storage: never the raw name/phone.
    assert state["slots"]["name"] == "王**"
    assert state["slots"]["phone"] == "138****8000"
    assert TEST_PHONE not in str(state["slots"])


def test_empty_message_rejected(client):
    sid = _new_consented_session(client)
    r = client.post(f"/api/v1/agent/sessions/{sid}/messages", json={"text": "   "})
    assert r.status_code == 400
    assert r.json()["code"] == "bad_request"


def test_policy_question_does_not_consume_slot(client):
    sid = _new_consented_session(client)
    r = client.post(f"/api/v1/agent/sessions/{sid}/messages", json={"text": "骑手有保险吗？"})
    assert r.status_code == 200
    body = r.json()
    assert body["progress"]["done"] == 0
    assert "show_policy" in body["actions"]
    assert body["policy"] is not None
    assert body["policy"]["sources"], "policy answer must carry a source"
    assert "仅供参考" in body["policy"]["disclaimer"]
    # The slot question is re-asked after the answer.
    assert "怎么称呼" in body["reply"]


def test_policy_endpoint_sources_and_disclaimer(client):
    r = client.get("/api/v1/policy/answer", params={"q": "工资怎么算"})
    assert r.status_code == 200
    body = r.json()
    assert body["sources"] == ["《骑手薪酬结算办法 v1.8》第 2 条"]
    assert "仅供参考" in body["disclaimer"]
    r = client.get("/api/v1/policy/answer", params={"q": "完全无关的问题"})
    assert r.status_code == 200
    assert r.json()["sources"] == []


def test_stations_sorted_by_distance_with_quota_and_slots(client):
    r = client.get("/api/v1/stations", params={"lat": 39.9042, "lng": 116.4074})
    assert r.status_code == 200
    stations = r.json()
    assert len(stations) == 3
    dists = [s["distance_km"] for s in stations]
    assert dists == sorted(dists)
    for s in stations:
        assert s["open_quota"] > 0
        assert len(s["slots"]) > 0
        assert all(slot["remaining"] > 0 for slot in s["slots"])
    r = client.get("/api/v1/stations/st-999/slots")
    assert r.status_code == 404


def test_booking_flow_reschedule_and_cancel(client):
    sid = _new_consented_session(client)
    _drive_slots(client, sid)
    stations = client.get("/api/v1/stations").json()
    station = stations[0]
    slot = station["slots"][0]["start"]
    r = client.post("/api/v1/bookings", json={"session_id": sid, "station_id": station["id"], "slot_start": slot})
    assert r.status_code == 201, r.text
    booking = r.json()
    assert booking["status"] == "booked"
    assert booking["station_name"] == station["name"]

    # Reschedule to the next available slot.
    slot2 = station["slots"][1]["start"]
    r = client.patch(f"/api/v1/bookings/{booking['id']}", json={"slot_start": slot2})
    assert r.status_code == 200
    assert r.json()["slot_start"].startswith(slot2[:16])

    # Cancel.
    r = client.patch(f"/api/v1/bookings/{booking['id']}", json={"status": "cancelled"})
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    r = client.get(f"/api/v1/bookings/{booking['id']}")
    assert r.json()["status"] == "cancelled"


def test_booking_invalid_slot_rejected(client):
    sid = _new_consented_session(client)
    r = client.post("/api/v1/bookings", json={"session_id": sid, "station_id": "st-001", "slot_start": "1999-01-01T09:00:00Z"})
    assert r.status_code == 400


def test_handoff(client):
    sid = _new_consented_session(client)
    r = client.post(f"/api/v1/agent/sessions/{sid}/handoff", json={})
    assert r.status_code == 200
    assert r.json()["status"] == "handoff_requested"
    assert r.json()["phone_hotline"] == "400-000-0000"


def test_me_view_masked_correct_export(client):
    sid = _new_consented_session(client)
    _drive_slots(client, sid)
    headers = {"X-Session-Token": sid}
    r = client.get("/api/v1/me", headers=headers)
    assert r.status_code == 200
    me = r.json()
    assert me["name_masked"] == "王**"
    assert me["phone_masked"] == "138****8000"
    assert me["consent_version"] == "v1.0"
    assert me["status"] == "complete"
    assert TEST_PHONE not in r.text

    r = client.patch("/api/v1/me", json={"area_text": "海淀区", "start_text": "下周"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["area_text"] == "海淀区"
    assert r.json()["start_text"] == "下周"

    r = client.get("/api/v1/me/export", headers=headers)
    assert r.status_code == 200
    assert r.json()["candidate_id"] == me["candidate_id"]
    assert r.json()["area_text"] == "海淀区"


def test_me_requires_session_token(client):
    r = client.get("/api/v1/me")
    assert r.status_code == 401
    assert r.json()["code"] == "unauthorized"


def test_withdraw_deletes_everything(client, db_engine):
    sid = _new_consented_session(client)
    _drive_slots(client, sid)
    headers = {"X-Session-Token": sid}
    me = client.get("/api/v1/me", headers=headers).json()
    r = client.post("/api/v1/me/withdraw", headers=headers, json={})
    assert r.status_code == 200
    assert r.json()["deleted"] is True
    assert r.json()["candidate_id"] == me["candidate_id"]
    # Server side: session + candidate are gone.
    assert client.get(f"/api/v1/agent/sessions/{sid}").status_code == 404
    assert client.get("/api/v1/me", headers=headers).status_code == 401
    from sqlalchemy import text

    with db_engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM candidates WHERE id = :id"), {"id": me["candidate_id"]}).scalar() == 0
        assert conn.execute(text("SELECT COUNT(*) FROM agent_sessions WHERE id = :id"), {"id": sid}).scalar() == 0


def test_session_resume_returns_server_progress(client):
    """Offline recovery (criterion 6, server side): after a drop, GETting
    the session returns the same progress + messages — nothing is lost."""
    sid = _new_consented_session(client)
    _drive_slots(client, sid, SLOT_ANSWERS[:4])
    state1 = client.get(f"/api/v1/agent/sessions/{sid}").json()
    assert state1["progress"]["done"] == 4
    # Simulate "reconnect": fetch again — identical state.
    state2 = client.get(f"/api/v1/agent/sessions/{sid}").json()
    assert state2 == state1
    assert len(state2["messages"]) == 1 + 4 * 2  # opening + 4 turns


def test_vault_tokenize_mock(client):
    r = client.post("/api/v1/vault/tokenize", json={"type": "phone", "value": TEST_PHONE})
    assert r.status_code == 200
    assert r.json()["masked"] == "138****8000"
    assert r.json()["token"].startswith("tok-phone-")
    r = client.post("/api/v1/vault/tokenize", json={"type": "name", "value": TEST_NAME})
    assert r.json()["masked"] == "王**"


# --- Frontend static checks -------------------------------------------------

AI_BANNER = "本服务由 AI 提供 · 可随时转人工"


def test_ai_banner_on_every_screen():
    """Criterion 3: the AI identity banner is rendered by every screen."""
    screens = ["EntryScreen.jsx", "ConsentScreen.jsx", "ChatScreen.jsx",
               "StationsScreen.jsx", "ResultScreen.jsx", "MeScreen.jsx"]
    for name in screens:
        path = WEB_SRC / "screens" / name
        assert path.exists(), name
        text = path.read_text()
        assert "AiBanner" in text, f"{name} does not render AiBanner"
    banner = (WEB_SRC / "components" / "AiBanner.jsx").read_text()
    assert AI_BANNER in banner
    app = (WEB_SRC / "App.jsx").read_text()
    assert AI_BANNER not in app  # banner lives in the component, not App
    assert "AiBanner" not in app  # screens own it


def test_voice_button_falls_back_to_text():
    chat = (WEB_SRC / "screens" / "ChatScreen.jsx").read_text()
    assert 'data-testid="voice-btn"' in chat
    app = (WEB_SRC / "App.jsx").read_text()
    assert "语音转文字暂不可用" in app
    assert "请直接输入文字" in app


def test_localstorage_recovery_helpers_exist():
    storage = (WEB_SRC / "storage.js").read_text()
    assert "localStorage" in storage
    assert "mergeServerState" in storage
    assert "clearAll" in storage
    # Withdrawal path in App must wipe local storage.
    app = (WEB_SRC / "App.jsx").read_text()
    assert "clearAll()" in app


def test_withdraw_clears_local_cache_in_frontend():
    me_screen = (WEB_SRC / "screens" / "MeScreen.jsx").read_text()
    assert "撤回授权并删除" in me_screen
    assert "me-withdraw-confirm" in me_screen


def test_css_widths_and_font_scaling_audit():
    """Criterion 5 (static part): fluid layout, rem sizing, no fixed
    375px width, wrapping text so 150% system font does not overflow."""
    css = (WEB_SRC / "styles.css").read_text()
    assert "max-width: 430px" in css
    assert "width: 375px" not in css
    assert "overflow-wrap: anywhere" in css
    assert "flex-wrap: wrap" in css
    assert "min-height: 2.75rem" in css  # touch targets in rem, not px
    html = (REPO_ROOT / "web" / "index.html").read_text()
    assert 'width=device-width, initial-scale=1.0' in html
