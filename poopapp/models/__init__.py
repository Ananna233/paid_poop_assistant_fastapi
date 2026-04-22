"""
poopapp.models - 数据模型模块
=========================
包含所有 Pydantic 模型定义
"""

from poopapp.models.schemas import (
    # 记录相关
    RecordCreate,
    RecordResponse,
    AchievementInfo,

    # 统计相关
    StatsResponse,

    # 可视化相关
    DailyTrendResponse,
    HourlyResponse,
    PaidRatioResponse,
    StatusDistResponse,
    TopLocationsResponse,
    WeeklyAvgResponse,
    HeatmapCell,
    HeatmapResponse,
    TimelineSession,
    TimelineResponse,
    ChartDataResponse,
)

__all__ = [
    "RecordCreate",
    "RecordResponse",
    "AchievementInfo",
    "StatsResponse",
    "DailyTrendResponse",
    "HourlyResponse",
    "PaidRatioResponse",
    "StatusDistResponse",
    "TopLocationsResponse",
    "WeeklyAvgResponse",
    "HeatmapCell",
    "HeatmapResponse",
    "TimelineSession",
    "TimelineResponse",
    "ChartDataResponse",
]
