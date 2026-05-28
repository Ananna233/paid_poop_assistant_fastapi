"""
poopapp.utils.helpers - 工具函数
==============================
包含辅助函数和工具类
"""

from datetime import datetime
from typing import Optional


def parse_work_hours(user: Optional[dict]) -> tuple[int, int]:
    """
    从用户配置中提取工作时段，转为当天分钟数（0-1439）。
    用户未设置时默认 09:00–18:00 → (540, 1080)。

    Args:
        user: 用户配置字典（含 work_start / work_end，格式 HH:MM）

    Returns:
        (work_start_minutes, work_end_minutes)，如 (540, 1080)
    """
    if not user:
        return 540, 1080
    try:
        ws_str = user.get("work_start") or "09:00"
        we_str = user.get("work_end") or "18:00"
        ws_h, ws_m = ws_str.split(":")
        we_h, we_m = we_str.split(":")
        return (int(ws_h) * 60 + int(ws_m), int(we_h) * 60 + int(we_m))
    except (ValueError, IndexError, AttributeError):
        return 540, 1080


def calc_is_paid(start_time_str: str, work_start: int = 540, work_end: int = 1080) -> int:
    """
    根据排便开始时间判断是否带薪（分钟级精度）。

    判定规则：开始时间在 work_start（含）~ work_end（不含）之间视为带薪。
    默认 09:00–18:00（540–1080 分钟），用户可在个人中心自定义。

    Args:
        start_time_str: 格式为 "YYYY-MM-DD HH:MM:SS" 的时间字符串
        work_start:     工作开始分钟数（0-1439），默认 540（09:00）
        work_end:       工作结束分钟数（0-1439），默认 1080（18:00）

    Returns:
        1=带薪，0=非带薪
    """
    dt = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
    current = dt.hour * 60 + dt.minute
    return 1 if work_start <= current < work_end else 0


def format_duration(seconds: float) -> str:
    """
    将秒数格式化为可读字符串。

    Examples:
        45    → "45 秒"
        125   → "2 分 5 秒"
        3700  → "1 小时 1 分 40 秒"
    """
    s = int(seconds)
    if s < 60:
        return f"{s} 秒"
    elif s < 3600:
        return f"{s // 60} 分 {s % 60} 秒"
    else:
        h = s // 3600
        m = (s % 3600) // 60
        sec = s % 60
        return f"{h} 小时 {m} 分 {sec} 秒"
