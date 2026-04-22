"""
poopapp.api.stats - 统计和可视化相关路由
====================================
处理统计数据和图表数据的 API
"""

from fastapi import APIRouter, HTTPException

from poopapp.models.schemas import (
    StatsResponse,
    ChartDataResponse,
    DailyTrendResponse,
    HourlyResponse,
    PaidRatioResponse,
    StatusDistResponse,
    TopLocationsResponse,
    WeeklyAvgResponse,
    HeatmapResponse,
    HeatmapCell,
    TimelineResponse,
    TimelineSession,
)
from poopapp.core import database as db

router = APIRouter(prefix="/api/stats")


@router.get(
    "",
    response_model=StatsResponse,
    tags=["统计"],
    summary="获取全局统计数据",
    description="""
返回排便统计汇总，包括：
- 总次数、带薪次数
- 带薪总时长（秒）、平均时长、历史最长
- 今日次数、今日带薪时长
""",
)
async def get_stats_api() -> StatsResponse:
    """全局统计接口"""
    stats = db.get_stats()
    return StatsResponse(**stats)


@router.get(
    "/chart",
    response_model=ChartDataResponse,
    tags=["可视化"],
    summary="获取全部图表数据（聚合接口）",
    description="""
一次请求返回所有图表所需数据，包括：
- `daily_trend`   最近 30 天日趋势（次数 + 带薪时长）
- `hourly`        24 小时时段分布（总次数 + 带薪次数）
- `paid_ratio`    带薪 vs 非带薪次数与时长
- `status`        排便状态分布（顺畅/正常/艰难）
- `top_locations` TOP 10 地点排行
- `weekly_avg`    最近 12 周平均单次时长（分钟）
- `heatmap`       最近 365 天热点图
- `timeline`      最近 90 天 K 线时间轴
- `base_stats`    基础汇总统计

> 推荐前端优先使用此聚合接口，避免多次请求。
""",
)
async def get_chart_data_api() -> ChartDataResponse:
    """返回全量图表数据（聚合接口）"""
    data = db.get_chart_data()
    heatmap_data  = data["heatmap"]
    timeline_data = data["timeline"]
    return ChartDataResponse(
        daily_trend   = DailyTrendResponse(**data["daily_trend"]),
        hourly        = HourlyResponse(**data["hourly"]),
        paid_ratio    = PaidRatioResponse(**data["paid_ratio"]),
        status        = StatusDistResponse(**data["status"]),
        top_locations = TopLocationsResponse(**data["top_locations"]),
        weekly_avg    = WeeklyAvgResponse(**data["weekly_avg"]),
        heatmap       = HeatmapResponse(
            cells      = [HeatmapCell(**c) for c in heatmap_data["cells"]],
            max_count  = heatmap_data["max_count"],
            start_date = heatmap_data["start_date"],
        ),
        timeline      = TimelineResponse(
            sessions   = [TimelineSession(**s) for s in timeline_data["sessions"]],
            days       = timeline_data["days"],
            start_date = timeline_data["start_date"],
        ),
        base_stats    = StatsResponse(**data["base_stats"]),
    )


@router.get(
    "/daily",
    response_model=DailyTrendResponse,
    tags=["可视化"],
    summary="获取每日排便次数趋势",
    description="返回最近 N 天每天的排便次数与带薪时长（分钟）。无数据的天次数为 0。",
)
async def get_daily_trend_api(days: int = 30) -> DailyTrendResponse:
    """
    Args:
        days: 统计天数（Query 参数，默认 30，最大 365）
    """
    if days < 1 or days > 365:
        raise HTTPException(status_code=422, detail="days 参数范围：1–365")
    data = db.get_daily_trend(days)
    return DailyTrendResponse(**data)


@router.get(
    "/hourly",
    response_model=HourlyResponse,
    tags=["可视化"],
    summary="获取 24 小时时段分布",
    description="返回 0-23 时各小时的排便次数（总次数 + 带薪次数）。",
)
async def get_hourly_api() -> HourlyResponse:
    """24 小时时段分布"""
    data = db.get_hourly_distribution()
    return HourlyResponse(**data)


@router.get(
    "/paid-ratio",
    response_model=PaidRatioResponse,
    tags=["可视化"],
    summary="获取带薪占比数据",
    description="返回带薪 vs 非带薪的次数与时长统计，用于绘制甜甜圈图。",
)
async def get_paid_ratio_api() -> PaidRatioResponse:
    """带薪占比数据"""
    data = db.get_paid_ratio()
    return PaidRatioResponse(**data)


@router.get(
    "/status",
    response_model=StatusDistResponse,
    tags=["可视化"],
    summary="获取排便状态分布",
    description="返回顺畅/正常/艰难三种状态的次数分布。",
)
async def get_status_dist_api() -> StatusDistResponse:
    """排便状态分布"""
    data = db.get_status_distribution()
    return StatusDistResponse(**data)


@router.get(
    "/locations",
    response_model=TopLocationsResponse,
    tags=["可视化"],
    summary="获取地点排行榜",
    description="返回排便次数最多的 TOP N 地点（按次数降序）。",
)
async def get_top_locations_api(top_n: int = 10) -> TopLocationsResponse:
    """
    Args:
        top_n: 返回前 N 个地点（Query 参数，默认 10，最大 50）
    """
    if top_n < 1 or top_n > 50:
        raise HTTPException(status_code=422, detail="top_n 参数范围：1–50")
    data = db.get_top_locations(top_n)
    return TopLocationsResponse(**data)


@router.get(
    "/weekly-avg",
    response_model=WeeklyAvgResponse,
    tags=["可视化"],
    summary="获取周均时长趋势",
    description="返回最近 N 周的周平均单次排便时长（分钟），用于绘制趋势折线图。",
)
async def get_weekly_avg_api(weeks: int = 12) -> WeeklyAvgResponse:
    """
    Args:
        weeks: 统计周数（Query 参数，默认 12，最大 52）
    """
    if weeks < 1 or weeks > 52:
        raise HTTPException(status_code=422, detail="weeks 参数范围：1–52")
    data = db.get_weekly_avg_duration(weeks)
    return WeeklyAvgResponse(**data)


@router.get(
    "/heatmap",
    response_model=HeatmapResponse,
    tags=["可视化"],
    summary="获取热点图数据（GitHub 风格）",
    description="""
返回最近 N 天每日排便次数，用于绘制类 GitHub Contribution 热点图。

返回字段：
- `cells`      日期格子列表（按升序），每格含 `date` 和 `count`
- `max_count`  单日最高次数（前端据此计算色阶深浅）
- `start_date` 起始日期（格式 YYYY-MM-DD）
""",
)
async def get_heatmap_api(days: int = 365) -> HeatmapResponse:
    """
    Args:
        days: 统计天数（Query 参数，默认 365，最大 730）
    """
    if days < 7 or days > 730:
        raise HTTPException(status_code=422, detail="days 参数范围：7–730")
    data = db.get_heatmap_data(days)
    return HeatmapResponse(
        cells      = [HeatmapCell(**c) for c in data["cells"]],
        max_count  = data["max_count"],
        start_date = data["start_date"],
    )


@router.get(
    "/timeline",
    response_model=TimelineResponse,
    tags=["可视化"],
    summary="获取 K 线时间轴数据",
    description="""
返回最近 N 天每条排便记录的当日分钟偏移，用于绘制：
- Y 轴 = 0-24 小时（0-1440 分钟）
- X 轴 = 日期
- 每次排便 = 一个色块（类股票 K 线图）

返回字段（每条 session）：
- `date`      日期
- `start_min` 当日起始分钟（0-1439）
- `end_min`   当日结束分钟（最大 1439，跨零点则截断）
- `duration`  实际时长（秒）
- `is_paid`   是否带薪
- `location`  地点
- `status`    状态
- `note`      备注
""",
)
async def get_timeline_api(days: int = 90) -> TimelineResponse:
    """
    Args:
        days: 统计天数（Query 参数，默认 90，最大 365）
    """
    if days < 7 or days > 365:
        raise HTTPException(status_code=422, detail="days 参数范围：7–365")
    data = db.get_timeline_data(days)
    return TimelineResponse(
        sessions   = [TimelineSession(**s) for s in data["sessions"]],
        days       = data["days"],
        start_date = data["start_date"],
    )
