"""
app.api.pages - HTML 页面路由
==============================
处理所有 HTML 页面的渲染
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core import database as db
from app.core import achievements as ach_module
from app.utils.helpers import format_duration

router = APIRouter(tags=["页面"])
templates = Jinja2Templates(directory="templates")


@router.get(
    "/",
    response_class=HTMLResponse,
    summary="首页（核心打卡页面）",
    description="渲染核心打卡页面，展示今日排便次数，提供计时打卡入口。",
)
async def index(request: Request) -> HTMLResponse:
    """
    首页：核心打卡入口。

    - 显示今日已打卡次数
    - 提供地点、状态、备注输入
    - 点击「开始拉屎」启动前端计时器
    - 点击「结束拉屎」调用 POST /api/records 保存记录
    """
    today_count = db.get_today_count()
    return templates.TemplateResponse(
        "index.html",
        context={"request": request, "today_count": today_count},
    )


@router.get(
    "/history",
    response_class=HTMLResponse,
    summary="历史记录页面",
    description="展示所有排便记录（按时间倒序），含是否带薪标识。",
)
async def history_page(request: Request) -> HTMLResponse:
    """
    历史记录页面。

    - 按时间倒序展示全部记录
    - 带薪记录用 ✅ 标识，非带薪用 ❌
    - 时长格式化为人类可读格式（X 分 X 秒）
    """
    records = db.get_all_records()
    # 为模板预处理数据：时长格式化
    for r in records:
        r["duration_str"] = format_duration(r["duration"])
    stats = db.get_stats()
    return templates.TemplateResponse(
        "history.html",
        context={"request": request, "records": records, "stats": stats},
    )


@router.get(
    "/achievements",
    response_class=HTMLResponse,
    summary="成就列表页面",
    description="展示全部成就及其解锁状态，已解锁成就高亮显示。",
)
async def achievements_page(request: Request) -> HTMLResponse:
    """
    成就列表页面。

    - 展示所有 50+ 种成就
    - 已解锁成就高亮显示
    - 隐藏彩蛋成就解锁前仅显示 "???" 占位
    """
    unlocked_ids = db.get_unlocked_achievement_ids()
    all_achievements = ach_module.get_all_achievements_with_status(unlocked_ids)
    unlocked_count = sum(1 for a in all_achievements if a["unlocked"])
    # 按分类分组
    categories: dict[str, list] = {}
    for a in all_achievements:
        cat = a["category"]
        categories.setdefault(cat, []).append(a)
    return templates.TemplateResponse(
        "achievements.html",
        context={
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
    """
    数据统计页面。

    - 使用 Chart.js 绘制多种图表
    - 服务端将图表数据序列化为 JSON 并注入到 HTML
    - 避免页面加载后的额外 AJAX 请求，提升首屏速度
    """
    import json as _json
    chart_data = db.get_chart_data()
    # 将数据序列化为 JSON 字符串，供前端 Chart.js 直接使用
    chart_json = _json.dumps(chart_data, ensure_ascii=False)
    return templates.TemplateResponse(
        request=request,
        name="stats.html",
        context={"request": request, "chart_json": chart_json, "stats": chart_data["base_stats"]},
    )
