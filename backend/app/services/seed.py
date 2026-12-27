"""Deterministic synthetic seed for the task 2/5 MVP.

3 stations (synthetic names/coordinates around a fictional city centre),
4 policy articles, and bookable slots for the next 3 days (09:00 / 14:00 /
16:00, 5 seats each). No real personal data anywhere.
"""
from __future__ import annotations
from ..utcnow import utcnow

from datetime import datetime, timedelta

from ..models import PolicyArticle, Station

STATIONS = [
    {"id": "st-001", "name": "城东站", "lat": 39.9042, "lng": 116.4074, "open_quota": 12},
    {"id": "st-002", "name": "城西站", "lat": 39.9140, "lng": 116.3420, "open_quota": 8},
    {"id": "st-003", "name": "城南站", "lat": 39.8640, "lng": 116.3980, "open_quota": 5},
]

POLICIES = [
    {
        "topic": "insurance",
        "question": "骑手有保险吗？",
        "answer": "入职后平台为骑手投保人身意外险与第三者责任险，保费由平台承担，保障自接单起生效。",
        "source": "《骑手保障政策 v2.3》第 3 条",
    },
    {
        "topic": "pay",
        "question": "骑手工资怎么算？",
        "answer": "收入按单结算，每单基础配送费加距离补贴与时段奖励；每月 10 日结算上月收入，可提现到银行卡。",
        "source": "《骑手薪酬结算办法 v1.8》第 2 条",
    },
    {
        "topic": "health",
        "question": "入职需要健康证吗？",
        "answer": "需要办理健康证，可到社区卫生服务中心办理，费用约 100 元，平台入职后凭发票报销。",
        "source": "《入职体检与健康证指引 v1.2》第 1 条",
    },
    {
        "topic": "subsidy",
        "question": "电动车有补贴吗？",
        "answer": "自备电动车每月补贴 300 元；也可租用平台合作电动车，月租 299 元含电池与维修。",
        "source": "《电动车补贴办法 v1.5》第 4 条",
    },
    {
        "topic": "onboarding",
        "question": "到站面试要带什么？",
        "answer": "请带身份证原件、健康证（如有），穿舒适的鞋子；到站后站长会带您熟悉站点与配送流程，全程约 30 分钟。",
        "source": "《到站面试须知 v1.1》全文",
    },
]

SLOT_HOURS = [9, 14, 16]
SLOT_SEATS = 5


def seed_stations_and_policies(db) -> dict:
    if db.query(Station).count() == 0:
        for s in STATIONS:
            db.add(Station(**s))
    if db.query(PolicyArticle).count() == 0:
        for p in POLICIES:
            db.add(PolicyArticle(**p))
    db.commit()
    return {"stations": len(STATIONS), "policies": len(POLICIES)}


def slot_list_for(station_id: str, booked_count: int = 0) -> list[dict]:
    """Bookable slots for the next 3 days. `booked_count` reduces seats
    on the first slot (mock quota accounting)."""
    slots = []
    base = utcnow().replace(minute=0, second=0, microsecond=0)
    for day in range(3):
        for h in SLOT_HOURS:
            start = base + timedelta(days=day, hours=h - base.hour)
            if start <= utcnow():
                continue
            remaining = SLOT_SEATS - (booked_count if day == 0 and h == SLOT_HOURS[0] else 0)
            slots.append({"start": start.isoformat() + "Z", "remaining": max(0, remaining)})
    return slots
