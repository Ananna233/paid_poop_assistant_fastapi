"""
poopapp.utils.helpers - 工具函数
==============================
包含辅助函数和工具类
"""

from datetime import datetime


def calc_is_paid(start_time_str: str) -> int:
    """
    根据排便开始时间判断是否带薪。

    判定规则：开始时间在 09:00（含）~ 18:00（不含）之间视为带薪。
    可在此函数内扩展规则（如限定工作日、自定义时间段等）。

    Args:
        start_time_str: 格式为 "YYYY-MM-DD HH:MM:SS" 的时间字符串

    Returns:
        1=带薪，0=非带薪
    """
    dt = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
    return 1 if 9 <= dt.hour < 18 else 0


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
