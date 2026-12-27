"""Mock Agent session engine (task 1 contract, mock implementation).

Rule-based slot filling over the 7 signup slots, in fixed order. No LLM
is called in the MVP: the full delivery swaps this module for the task 1
Agent engine behind the same /api/v1/agent/sessions contract.

Masking: the name and phone the user types are stored ONLY as masked
tokens (name: first char + "**", phone: 138****8000 style). The raw value
is never persisted and never leaves this function.
"""
from __future__ import annotations
from ..utcnow import utcnow

import re
from datetime import datetime

from ..models import SLOT_LABELS, SLOT_ORDER

TOTAL = len(SLOT_ORDER)

# Policy keywords -> article topic. A policy question is answered inline
# and does NOT consume the current slot.
POLICY_KEYWORDS = {
    "保险": "insurance",
    "社保": "insurance",
    "工资": "pay",
    "薪资": "pay",
    "多少钱": "pay",
    "收入": "pay",
    "体检": "health",
    "健康证": "health",
    "补贴": "subsidy",
    "电动车补贴": "subsidy",
    "入职": "onboarding",
    "带什么": "onboarding",
    "准备": "onboarding",
}

SLOT_QUESTIONS = {
    "name": ("您好，我是 AI 招聘助手。请问您怎么称呼？（只需告诉我您的姓名）", []),
    "phone": ("请留下您的手机号，站长会用虚拟号联系您，不会泄露给他人。", []),
    "birth_ym": ("请问您的出生年月？例如 1998-05 或 1998年5月。", ["1998-05", "2000-01"]),
    "area_text": ("您现在住在哪个区 / 街道？我们按距离给您推荐站点。", ["朝阳区", "海淀区"]),
    "job_type": ("您想做全职还是兼职？", ["全职", "兼职", "还没定"]),
    "has_ebike": ("您现在有电动车吗？", ["有", "没有"]),
    "start_text": ("您最快什么时候可以到岗？", ["明天", "下周", "随时"]),
}

PHONE_RE = re.compile(r"1[3-9]\d{9}")
BIRTH_RE = re.compile(r"(19|20)\d{2}[-年](0?[1-9]|1[0-2])([-月]|$)")


def mask_name(name: str) -> str:
    name = name.strip()
    return (name[:1] + "**") if name else ""


def mask_phone(phone: str) -> str:
    phone = phone.strip()
    return f"{phone[:3]}****{phone[-4:]}" if len(phone) == 11 else "****"


def next_pending_slot(slots: dict) -> str | None:
    for slot in SLOT_ORDER:
        if slot not in slots:
            return slot
    return None


def progress_of(slots: dict) -> dict:
    done = [s for s in SLOT_ORDER if s in slots]
    return {"done": len(done), "total": TOTAL, "fields": [SLOT_LABELS[s] for s in done]}


def _extract(slot: str, text: str):
    """Return the (masked) value for `slot` from free text, or None."""
    t = text.strip()
    if slot == "name":
        if 1 <= len(t) <= 6 and not any(ch.isdigit() for ch in t) and "？" not in t:
            return mask_name(t)
        return None
    if slot == "phone":
        m = PHONE_RE.search(t)
        return mask_phone(m.group(0)) if m else None
    if slot == "birth_ym":
        m = BIRTH_RE.search(t)
        if m:
            year = m.group(0)[:4]
            month = int(m.group(2))
            return f"{year}-{month:02d}"
        return None
    if slot == "area_text":
        return t if 2 <= len(t) <= 30 else None
    if slot == "job_type":
        if "全职" in t:
            return "fulltime"
        if "兼职" in t:
            return "parttime"
        if "没定" in t or "未定" in t or "都可以" in t:
            return "undecided"
        return None
    if slot == "has_ebike":
        if "没有" in t or "无" in t or "还没" in t:
            return False
        if "有" in t:
            return True
        return None
    if slot == "start_text":
        return t if 1 <= len(t) <= 20 else None
    return None


def _policy_topic(text: str) -> str | None:
    for kw, topic in POLICY_KEYWORDS.items():
        if kw in text:
            return topic
    return None


def handle_message(slots: dict, text: str, policy_lookup) -> dict:
    """One turn of the mock agent.

    Returns {"reply", "quick_replies", "actions", "policy", "completed"}.
    `policy_lookup(topic)` returns a policy article dict or None.
    """
    topic = _policy_topic(text)
    if topic:
        article = policy_lookup(topic)
        if article:
            pending = next_pending_slot(slots)
            follow = ""
            if pending:
                follow = f"\n\n我们继续：{SLOT_QUESTIONS[pending][0]}"
            return {
                "reply": article["answer"] + follow,
                "quick_replies": list(SLOT_QUESTIONS[pending][1]) if pending else [],
                "actions": ["show_policy"],
                "policy": {
                    "question": article["question"],
                    "answer": article["answer"],
                    "sources": [article["source"]],
                    "disclaimer": "本回答来自平台政策库，仅供参考；具体以站点现场说明与合同为准。",
                },
                "completed": False,
            }

    pending = next_pending_slot(slots)
    if pending is None:
        return {
            "reply": "您的 7 项信息已齐全，可以选站点预约到站面试了。",
            "quick_replies": [],
            "actions": ["show_stations"],
            "policy": None,
            "completed": True,
        }

    value = _extract(pending, text)
    if value is None:
        q, qr = SLOT_QUESTIONS[pending]
        return {
            "reply": f"没太听清，麻烦再说一次。{q}",
            "quick_replies": qr,
            "actions": [],
            "policy": None,
            "completed": False,
        }

    slots[pending] = value
    nxt = next_pending_slot(slots)
    if nxt is None:
        return {
            "reply": "谢谢，7 项信息都齐了！接下来按距离给您推荐站点，选个时间到站面试。",
            "quick_replies": [],
            "actions": ["show_stations"],
            "policy": None,
            "completed": True,
        }
    q, qr = SLOT_QUESTIONS[nxt]
    return {
        "reply": f"记下了：{SLOT_LABELS[pending]}已收集。{q}",
        "quick_replies": qr,
        "actions": [],
        "policy": None,
        "completed": False,
    }


def opening_message() -> str:
    q, _ = SLOT_QUESTIONS["name"]
    return q


def now_iso() -> str:
    return utcnow().isoformat() + "Z"
