"""
poopapp.api.pages - HTML 页面路由
==============================
处理所有 HTML 页面的渲染
"""

import os
import re

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from poopapp.core import database as db
from poopapp.core import achievements as ach_module
from poopapp.utils.helpers import format_duration

_BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

router = APIRouter(tags=["页面"])
templates = Jinja2Templates(directory=os.path.join(_BASE, "templates"))


def _read_version() -> str:
    # 优先从 buildozer.spec 读取（打包时会被 include 进去）
    for spec_path in (
            os.path.join(_BASE, "buildozer.spec"),
            os.path.join(os.path.dirname(_BASE), "buildozer.spec"),
    ):
        try:
            with open(spec_path, "r", encoding="utf-8") as f:
                for line in f:
                    m = re.match(r"^\s*version\s*=\s*(\S+)", line)
                    if m:
                        return m.group(1)
        except Exception:
            pass
    return "1.0.6"


APP_VERSION = _read_version()


@router.get(
    "/",
    response_class=HTMLResponse,
    summary="首页（核心打卡页面）",
    description="渲染核心打卡页面，展示今日排便次数，提供计时打卡入口。",
)
async def index(request: Request) -> HTMLResponse:
    today_count = db.get_today_count()
    user = db.get_user()
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "today_count": today_count, "user": user},
    )


@router.get(
    "/history",
    response_class=HTMLResponse,
    summary="历史记录页面",
    description="展示所有排便记录（按时间倒序），含是否带薪标识。",
)
async def history_page(request: Request) -> HTMLResponse:
    records = db.get_all_records()
    for r in records:
        r["duration_str"] = format_duration(r["duration"])
    stats = db.get_stats()
    return templates.TemplateResponse(
        "history.html",
        {"request": request, "records": records, "stats": stats},
    )


@router.get(
    "/achievements",
    response_class=HTMLResponse,
    summary="成就列表页面",
    description="展示全部成就及其解锁状态，已解锁成就高亮显示。",
)
async def achievements_page(request: Request) -> HTMLResponse:
    unlocked_ids = db.get_unlocked_achievement_ids()
    all_achievements = ach_module.get_all_achievements_with_status(unlocked_ids)
    unlocked_count = sum(1 for a in all_achievements if a["unlocked"])
    categories: dict[str, list] = {}
    for a in all_achievements:
        cat = a["category"]
        categories.setdefault(cat, []).append(a)
    return templates.TemplateResponse(
        "achievements.html",
        {
            "request": request,
            "categories": categories,
            "total": len(all_achievements),
            "unlocked_count": unlocked_count,
        },
    )


@router.get(
    "/stats",
    response_class=HTMLResponse,
    summary="数据统计页面",
    description="展示数据可视化图表（Chart.js），服务端注入 JSON 数据。",
)
async def stats_page(request: Request) -> HTMLResponse:
    import json as _json
    chart_data = db.get_chart_data()
    chart_json = _json.dumps(chart_data, ensure_ascii=False)
    return templates.TemplateResponse(
        "stats.html",
        {"request": request, "chart_json": chart_json, "stats": chart_data["base_stats"]},
    )


@router.get(
    "/profile",
    response_class=HTMLResponse,
    summary="个人中心页面",
    description="展示用户信息（昵称、唯一ID），支持修改昵称。",
)
async def profile_page(request: Request) -> HTMLResponse:
    user = db.get_user()
    return templates.TemplateResponse(
        "profile.html",
        {"request": request, "user": user, "version": APP_VERSION},
    )
