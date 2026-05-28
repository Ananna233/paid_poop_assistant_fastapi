"""
poopapp.models.schemas - Pydantic 数据模型
======================================
包含所有请求/响应的数据模型定义
"""

from pydantic import BaseModel, Field
from typing import Optional


# ─────────────────────────────────────────────────────────────
#  记录相关模型
# ─────────────────────────────────────────────────────────────

class RecordCreate(BaseModel):
    """创建排便记录的请求体"""

    start_time: str = Field(
        ...,
        description="排便开始时间，格式：YYYY-MM-DD HH:MM:SS",
        example="2025-04-13 09:30:00",
    )
    end_time: str = Field(
        ...,
        description="排便结束时间，格式：YYYY-MM-DD HH:MM:SS",
        example="2025-04-13 09:45:00",
    )
    duration: float = Field(
        ...,
        gt=0,
        description="排便时长（单位：秒，由前端计时后传入）",
        example=900.0,
    )
    location: str = Field(
        default="公司厕所",
        max_length=50,
        description="排便地点，可自由填写",
        example="公司厕所",
    )
    status: str = Field(
        default="正常",
        description="排便状态：顺畅 / 正常 / 艰难",
        example="顺畅",
    )
    note: str = Field(
        default="无",
        description="备注：无 / 刷手机 / 思考人生 / 无手机 / 唱歌 / 意外之喜",
        example="刷手机",
    )
    coordinate: str = Field(
        default="未知地址",
        description="坐标地址（经纬度 + 详细地址，前端获取后传入）",
        example="39.9042,116.4074 北京市东城区",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "start_time": "2025-04-13 09:30:00",
                "end_time":   "2025-04-13 09:45:00",
                "duration":   900.0,
                "location":   "公司厕所",
                "status":     "正常",
                "note":       "刷手机",
                "coordinate": "未知地址",
            }
        }


class RecordUpdate(BaseModel):
    """更新排便记录的请求体（所有字段可选，仅更新传入的字段）"""

    start_time: Optional[str] = Field(
        None, description="排便开始时间，格式：YYYY-MM-DD HH:MM:SS"
    )
    end_time: Optional[str] = Field(
        None, description="排便结束时间，格式：YYYY-MM-DD HH:MM:SS"
    )
    is_paid: Optional[int] = Field(
        None, description="是否带薪（1=带薪，0=非带薪），不传则根据 start_time 自动计算"
    )
    location: Optional[str] = Field(
        None, max_length=50, description="排便地点"
    )
    status: Optional[str] = Field(
        None, description="排便状态：顺畅 / 正常 / 艰难"
    )
    note: Optional[str] = Field(
        None, description="备注"
    )


# ─────────────────────────────────────────────────────────────
#  用户相关模型
# ─────────────────────────────────────────────────────────────

class UserSetup(BaseModel):
    """首次设置用户昵称的请求体"""
    nickname: str = Field(
        default="",
        max_length=30,
        description="用户昵称，为空则随机生成",
        example="打工小趴菜",
    )


class NicknameUpdate(BaseModel):
    """修改昵称的请求体"""
    nickname: str = Field(
        ...,
        min_length=1,
        max_length=30,
        description="新昵称，不能为空",
        example="厕所战神",
    )


class WorkHoursUpdate(BaseModel):
    """修改工作时段的请求体"""
    work_start: str = Field(
        ...,
        description="工作开始时间，格式 HH:MM",
        example="09:00",
    )
    work_end: str = Field(
        ...,
        description="工作结束时间，格式 HH:MM",
        example="18:00",
    )


class SalaryUpdate(BaseModel):
    """修改月薪的请求体"""
    salary: int = Field(
        ...,
        ge=0,
        le=999999,
        description="月薪（元），整数",
        example=2500,
    )


class UserResponse(BaseModel):
    """用户信息响应体"""
    user_id:     str = Field(..., description="用户唯一 ID（UUID）")
    nickname:    str = Field(..., description="用户昵称")
    create_time: str = Field(..., description="首次创建时间")


class AchievementInfo(BaseModel):
    """成就信息"""
    id:          str
    name:        str
    rarity:      str
    category:    str
    description: str
    condition:   str
    hidden:      bool


class RecordResponse(BaseModel):
    """保存记录成功后的响应体"""
    success:         bool = Field(True, description="是否成功")
    record_id:       int  = Field(..., description="新记录的 ID")
    is_paid:         int  = Field(..., description="是否带薪（1=带薪，0=非带薪）")
    today_count:     int  = Field(..., description="今日累计次数（含本次）")
    newly_unlocked:  list[AchievementInfo] = Field(
        default_factory=list,
        description="本次新解锁的成就列表（hidden=True 的彩蛋成就不在此列表中显示）",
    )


# ─────────────────────────────────────────────────────────────
#  统计相关模型
# ─────────────────────────────────────────────────────────────

class StatsResponse(BaseModel):
    """统计数据响应体"""
    total_count:        int   = Field(..., description="总排便次数")
    paid_count:         int   = Field(..., description="带薪次数")
    paid_duration:      float = Field(..., description="带薪总时长（秒）")
    avg_duration:       float = Field(..., description="平均单次时长（秒）")
    max_duration:       float = Field(..., description="历史最长单次时长（秒）")
    today_count:        int   = Field(..., description="今日次数")
    today_paid_duration:float = Field(..., description="今日带薪时长（秒）")


# ─────────────────────────────────────────────────────────────
#  可视化图表数据模型
# ─────────────────────────────────────────────────────────────

class DailyTrendResponse(BaseModel):
    """日趋势图数据（最近 N 天）"""
    labels:        list[str]   = Field(..., description="日期列表，格式 YYYY-MM-DD")
    counts:        list[int]   = Field(..., description="各日排便次数")
    paid_minutes:  list[float] = Field(..., description="各日带薪时长（分钟）")


class HourlyResponse(BaseModel):
    """24 小时时段分布数据"""
    labels:      list[str] = Field(..., description="时段标签，如 '9时'")
    counts:      list[int] = Field(..., description="各小时总次数")
    paid_counts: list[int] = Field(..., description="各小时带薪次数")


class PaidRatioResponse(BaseModel):
    """带薪 vs 非带薪次数与时长占比"""
    count_paid:      int   = Field(..., description="带薪次数")
    count_unpaid:    int   = Field(..., description="非带薪次数")
    duration_paid:   float = Field(..., description="带薪总时长（秒）")
    duration_unpaid: float = Field(..., description="非带薪总时长（秒）")


class StatusDistResponse(BaseModel):
    """排便状态分布"""
    labels: list[str] = Field(..., description="状态名称列表")
    counts: list[int] = Field(..., description="对应次数")


class TopLocationsResponse(BaseModel):
    """地点排行榜"""
    labels: list[str] = Field(..., description="地点名称列表（按次数降序）")
    counts: list[int] = Field(..., description="对应次数")


class WeeklyAvgResponse(BaseModel):
    """周均时长趋势"""
    labels:      list[str]   = Field(..., description="周标签，如 '04/01~04/07'")
    avg_minutes: list[float] = Field(..., description="各周平均单次时长（分钟）")


class HeatmapCell(BaseModel):
    """热点图单日数据"""
    date:  str = Field(..., description="日期，格式 YYYY-MM-DD")
    count: int = Field(..., description="当日排便次数")


class HeatmapResponse(BaseModel):
    """GitHub 风格热点图数据（最近 N 天）"""
    cells:      list[HeatmapCell] = Field(..., description="按日期升序的每日记录格子")
    max_count:  int               = Field(..., description="单日最高次数（用于色阶计算）")
    start_date: str               = Field(..., description="起始日期，格式 YYYY-MM-DD")


class TimelineSession(BaseModel):
    """K 线时间轴单条排便记录"""
    date:      str   = Field(..., description="日期，格式 YYYY-MM-DD")
    start_min: int   = Field(..., description="当日起始分钟数（0=00:00, 540=09:00）")
    end_min:   int   = Field(..., description="当日结束分钟数，最大 1439（超过则截断）")
    duration:  float = Field(..., description="实际时长（秒），用于 tooltip 展示")
    is_paid:   int   = Field(..., description="是否带薪（1=带薪，0=非带薪）")
    location:  str   = Field(..., description="排便地点")
    status:    str   = Field(..., description="排便状态")
    note:      str   = Field(..., description="备注")


class TimelineResponse(BaseModel):
    """K 线时间轴数据（最近 N 天）"""
    sessions:   list[TimelineSession] = Field(..., description="全部排便记录（按时间升序）")
    days:       int                   = Field(..., description="统计天数")
    start_date: str                   = Field(..., description="起始日期，格式 YYYY-MM-DD")


class ChartDataResponse(BaseModel):
    """
    图表聚合数据（一次请求返回全部可视化所需数据，
    减少前端请求次数）
    """
    daily_trend:   DailyTrendResponse   = Field(..., description="最近 30 天日趋势")
    hourly:        HourlyResponse        = Field(..., description="24 小时时段分布")
    paid_ratio:    PaidRatioResponse     = Field(..., description="带薪占比")
    status:        StatusDistResponse    = Field(..., description="排便状态分布")
    top_locations: TopLocationsResponse  = Field(..., description="TOP 10 地点")
    weekly_avg:    WeeklyAvgResponse     = Field(..., description="最近 12 周平均时长")
    heatmap:       HeatmapResponse       = Field(..., description="最近 365 天热点图")
    timeline:      TimelineResponse      = Field(..., description="最近 90 天 K 线时间轴")
    base_stats:    StatsResponse         = Field(..., description="基础汇总统计")
