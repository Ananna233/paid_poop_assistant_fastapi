"""
poopapp.core.database - 数据库操作模块
=====================================
负责 SQLite 数据库的初始化、读写操作。
包含两张表：
  - records：排便记录表
  - unlocked_achievements：已解锁成就记录表

数据库文件 poop.db 存放于项目根目录，删除即可清空所有数据。
"""

import sqlite3
import os
import uuid
import random
from datetime import datetime, date
from typing import Optional

# 数据库文件路径
# Android 上通过 POOP_DB_DIR 环境变量指定可写目录，桌面默认用项目根目录
_db_dir = os.environ.get("POOP_DB_DIR") or os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
DB_PATH = os.path.join(_db_dir, "poop.db")


def get_connection() -> sqlite3.Connection:
    """
    获取数据库连接。
    启用 Row Factory，使查询结果可通过列名访问。
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """初始化数据库：创建所有必要的数据表（若不存在）。"""
    conn = get_connection()
    cursor = conn.cursor()

    # ── 用户配置表 ────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_config (
            user_id     TEXT PRIMARY KEY,
            nickname    TEXT NOT NULL,
            create_time TEXT NOT NULL,
            salary      INTEGER NOT NULL DEFAULT 2500,
            work_start  TEXT NOT NULL DEFAULT '09:00',
            work_end    TEXT NOT NULL DEFAULT '18:00'
        )
    """)

    # 兼容旧数据库：补充 salary / work_start / work_end 列
    for col, definition in [
        ("salary",     "INTEGER NOT NULL DEFAULT 2500"),
        ("work_start", "TEXT NOT NULL DEFAULT '09:00'"),
        ("work_end",   "TEXT NOT NULL DEFAULT '18:00'"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE user_config ADD COLUMN {col} {definition}")
        except sqlite3.OperationalError:
            pass

    # ── 排便记录表 ────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            start_time  TEXT    NOT NULL,
            end_time    TEXT    NOT NULL,
            duration    REAL    NOT NULL,
            is_paid     INTEGER NOT NULL DEFAULT 0,
            location    TEXT    NOT NULL DEFAULT '公司厕所',
            status      TEXT    NOT NULL DEFAULT '正常',
            note        TEXT    NOT NULL DEFAULT '无',
            coordinate  TEXT    NOT NULL DEFAULT '未知地址',
            user_id     TEXT
        )
    """)

    # 兼容旧数据库：若缺少新字段则补充
    for col, definition in [
        ("coordinate", "TEXT NOT NULL DEFAULT '未知地址'"),
        ("user_id",    "TEXT"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE records ADD COLUMN {col} {definition}")
        except sqlite3.OperationalError:
            pass  # 列已存在

    # ── 已解锁成就表 ──────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS unlocked_achievements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            achievement_id  TEXT    NOT NULL UNIQUE,
            unlock_time     TEXT    NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ─────────────────────────────────────────────────────────────
#  用户配置 CRUD
# ─────────────────────────────────────────────────────────────

_NICKNAME_PREFIXES = ["拉屎达人", "摸鱼冠军", "厕所战神", "蹲坑大师", "带薪王者"]


def _random_nickname() -> str:
    prefix = random.choice(_NICKNAME_PREFIXES)
    suffix = random.randint(1000, 9999)
    return f"{prefix}_{suffix}"


def has_user() -> bool:
    """检查是否已有用户配置（首次启动判断）。"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM user_config")
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0


def get_user() -> Optional[dict]:
    """获取当前用户配置，无数据则返回 None。"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_config LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def create_user(nickname: str = "") -> dict:
    """创建用户配置（首次启动）。昵称为空则随机生成。"""
    user_id = str(uuid.uuid4())
    real_nickname = nickname.strip() or _random_nickname()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO user_config (user_id, nickname, create_time, salary, work_start, work_end) VALUES (?, ?, ?, 2500, '09:00', '18:00')",
        (user_id, real_nickname, now),
    )
    conn.commit()
    conn.close()
    return {"user_id": user_id, "nickname": real_nickname, "create_time": now}


def update_nickname(user_id: str, nickname: str) -> bool:
    """更新用户昵称，返回是否成功。"""
    new_nickname = nickname.strip()
    if not new_nickname:
        return False
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE user_config SET nickname = ? WHERE user_id = ?",
        (new_nickname, user_id),
    )
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def update_work_hours(user_id: str, work_start: str, work_end: str) -> bool:
    """更新用户的工作时段（格式 HH:MM）。"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE user_config SET work_start = ?, work_end = ? WHERE user_id = ?",
        (work_start, work_end, user_id),
    )
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def update_salary(user_id: str, salary: int) -> bool:
    """更新用户的月薪（整数，单位元）。"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE user_config SET salary = ? WHERE user_id = ?",
        (salary, user_id),
    )
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


# ─────────────────────────────────────────────────────────────
#  排便记录 CRUD
# ─────────────────────────────────────────────────────────────

def save_record(
    start_time: str,
    end_time: str,
    duration: float,
    is_paid: int,
    location: str,
    status: str,
    note: str,
    coordinate: str = "未知地址",
    user_id: Optional[str] = None,
) -> int:
    """插入一条新的排便记录，返回新记录的自增 ID。"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO records (start_time, end_time, duration, is_paid, location, status, note, coordinate, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (start_time, end_time, duration, is_paid, location, status, note, coordinate, user_id),
    )
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def get_all_records() -> list[dict]:
    """
    获取所有排便记录，按开始时间倒序排列（最新的在前）。

    Returns:
        记录字典列表
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM records ORDER BY start_time DESC")
    records = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return records


def get_all_records_asc() -> list[dict]:
    """
    获取所有排便记录（升序），用于成就检测逻辑。

    Returns:
        记录字典列表（按时间正序）
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM records ORDER BY start_time ASC")
    records = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return records


def get_today_records() -> list[dict]:
    """
    获取今日（自然日）的所有排便记录。

    Returns:
        今日记录字典列表
    """
    today_prefix = date.today().strftime("%Y-%m-%d")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM records WHERE start_time LIKE ? ORDER BY start_time ASC",
        (f"{today_prefix}%",),
    )
    records = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return records


def get_today_count() -> int:
    """
    获取今日排便次数。

    Returns:
        今日记录条数（整数）
    """
    today_prefix = date.today().strftime("%Y-%m-%d")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM records WHERE start_time LIKE ?",
        (f"{today_prefix}%",),
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_record_by_id(record_id: int) -> Optional[dict]:
    """
    根据记录 ID 查询单条记录。

    Args:
        record_id: 记录主键 ID

    Returns:
        记录字典，不存在则返回 None
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM records WHERE id = ?", (record_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def delete_record(record_id: int) -> bool:
    """
    删除指定 ID 的排便记录。

    Args:
        record_id: 记录主键 ID

    Returns:
        True=删除成功，False=记录不存在
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM records WHERE id = ?", (record_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def update_record(record_id: int, **kwargs) -> bool:
    """
    更新指定记录的字段。仅更新传入的字段。

    Args:
        record_id: 记录主键 ID
        **kwargs: 要更新的字段名和值

    Returns:
        True=更新成功，False=记录不存在或无变更
    """
    if not kwargs:
        return False
    conn = get_connection()
    cursor = conn.cursor()
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [record_id]
    cursor.execute(f"UPDATE records SET {set_clause} WHERE id = ?", values)
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def get_stats() -> dict:
    """
    获取全局统计数据。

    Returns:
        包含以下字段的字典：
        - total_count:   总记录条数
        - paid_count:    带薪记录条数
        - paid_duration: 带薪总时长（秒）
        - avg_duration:  平均单次时长（秒）
        - max_duration:  历史最长单次时长（秒）
        - today_count:   今日记录条数
        - today_paid_duration: 今日带薪时长（秒）
    """
    conn = get_connection()
    cursor = conn.cursor()
    today_prefix = date.today().strftime("%Y-%m-%d")

    cursor.execute("SELECT COUNT(*) FROM records")
    total_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM records WHERE is_paid = 1")
    paid_count = cursor.fetchone()[0]

    cursor.execute("SELECT COALESCE(SUM(duration), 0) FROM records WHERE is_paid = 1")
    paid_duration = cursor.fetchone()[0]

    cursor.execute("SELECT COALESCE(AVG(duration), 0) FROM records")
    avg_duration = cursor.fetchone()[0]

    cursor.execute("SELECT COALESCE(MAX(duration), 0) FROM records")
    max_duration = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM records WHERE start_time LIKE ?", (f"{today_prefix}%",)
    )
    today_count = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COALESCE(SUM(duration), 0) FROM records WHERE is_paid = 1 AND start_time LIKE ?",
        (f"{today_prefix}%",),
    )
    today_paid_duration = cursor.fetchone()[0]

    conn.close()
    return {
        "total_count": total_count,
        "paid_count": paid_count,
        "paid_duration": paid_duration,
        "avg_duration": round(avg_duration, 1),
        "max_duration": max_duration,
        "today_count": today_count,
        "today_paid_duration": today_paid_duration,
    }


# ─────────────────────────────────────────────────────────────
#  成就解锁操作
# ─────────────────────────────────────────────────────────────

def unlock_achievement(achievement_id: str) -> None:
    """
    解锁指定成就（已解锁则忽略，不重复记录）。

    Args:
        achievement_id: 成就 ID，如 "T01"
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT OR IGNORE INTO unlocked_achievements (achievement_id, unlock_time)
        VALUES (?, ?)
        """,
        (achievement_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()


def get_unlocked_achievement_ids() -> set[str]:
    """
    获取所有已解锁成就的 ID 集合。

    Returns:
        成就 ID 的字符串集合，如 {"T01", "F06"}
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT achievement_id FROM unlocked_achievements")
    ids = {row[0] for row in cursor.fetchall()}
    conn.close()
    return ids


def is_achievement_unlocked(achievement_id: str) -> bool:
    """
    检查某个成就是否已解锁。

    Args:
        achievement_id: 成就 ID

    Returns:
        True=已解锁，False=未解锁
    """
    return achievement_id in get_unlocked_achievement_ids()


def get_unlock_time(achievement_id: str) -> Optional[str]:
    """
    获取成就的解锁时间。

    Args:
        achievement_id: 成就 ID

    Returns:
        解锁时间字符串，未解锁则返回 None
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT unlock_time FROM unlocked_achievements WHERE achievement_id = ?",
        (achievement_id,),
    )
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None


# ─────────────────────────────────────────────────────────────
#  可视化数据查询
# ─────────────────────────────────────────────────────────────

def get_daily_trend(days: int = 30) -> dict:
    """
    获取最近 N 天每日排便次数与带薪时长趋势。

    Args:
        days: 统计天数，默认 30 天

    Returns:
        {
          "labels":         ["2025-04-01", ...],  # 日期列表
          "counts":         [2, 0, 3, ...],        # 每日次数
          "paid_minutes":   [15.0, 0, 22.5, ...],  # 每日带薪时长（分钟）
        }
    """
    from datetime import timedelta
    conn = get_connection()
    cursor = conn.cursor()

    # 生成最近 N 天的日期标签（保证连续，无数据的天填 0）
    today = date.today()
    date_labels = [
        (today - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d")
        for i in range(days)
    ]

    cursor.execute(
        """
        SELECT
            substr(start_time, 1, 10)         AS day,
            COUNT(*)                           AS cnt,
            COALESCE(SUM(CASE WHEN is_paid=1 THEN duration ELSE 0 END)/60.0, 0) AS paid_min
        FROM records
        WHERE start_time >= ?
        GROUP BY day
        """,
        (date_labels[0] + " 00:00:00",),
    )
    row_map = {row[0]: (row[1], round(row[2], 1)) for row in cursor.fetchall()}
    conn.close()

    counts: list[int]      = [row_map.get(d, (0, 0.0))[0] for d in date_labels]
    paid_mins: list[float] = [row_map.get(d, (0, 0.0))[1] for d in date_labels]
    return {"labels": date_labels, "counts": counts, "paid_minutes": paid_mins}


def get_hourly_distribution() -> dict:
    """
    获取 0-23 小时各时段的排便次数分布（全量记录）。

    Returns:
        {
          "labels": ["0时", "1时", ..., "23时"],
          "counts": [0, 0, 2, ..., 5, ...],
          "paid_counts": [0, 0, 0, ..., 3, ...]  # 各时段带薪次数
        }
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            CAST(substr(start_time, 12, 2) AS INTEGER) AS hour,
            COUNT(*)                                    AS cnt,
            SUM(CASE WHEN is_paid=1 THEN 1 ELSE 0 END) AS paid_cnt
        FROM records
        GROUP BY hour
        ORDER BY hour
        """
    )
    hour_map: dict[int, tuple[int, int]] = {
        row[0]: (row[1], row[2]) for row in cursor.fetchall()
    }
    conn.close()

    labels      = [f"{h}时" for h in range(24)]
    counts      = [hour_map.get(h, (0, 0))[0] for h in range(24)]
    paid_counts = [hour_map.get(h, (0, 0))[1] for h in range(24)]
    return {"labels": labels, "counts": counts, "paid_counts": paid_counts}


def get_paid_ratio() -> dict:
    """
    获取带薪 vs 非带薪次数及时长占比。

    Returns:
        {
          "count_paid":     7,
          "count_unpaid":   3,
          "duration_paid":  2400.0,    # 秒
          "duration_unpaid":600.0,
        }
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            SUM(CASE WHEN is_paid=1 THEN 1 ELSE 0 END)        AS paid_cnt,
            SUM(CASE WHEN is_paid=0 THEN 1 ELSE 0 END)        AS unpaid_cnt,
            COALESCE(SUM(CASE WHEN is_paid=1 THEN duration ELSE 0 END), 0) AS paid_dur,
            COALESCE(SUM(CASE WHEN is_paid=0 THEN duration ELSE 0 END), 0) AS unpaid_dur
        FROM records
        """
    )
    row = cursor.fetchone()
    conn.close()
    return {
        "count_paid":      row[0] or 0,
        "count_unpaid":    row[1] or 0,
        "duration_paid":   round(row[2], 1),
        "duration_unpaid": round(row[3], 1),
    }


def get_status_distribution() -> dict:
    """
    获取排便状态（顺畅/正常/艰难）分布次数。

    Returns:
        {
          "labels": ["顺畅", "正常", "艰难"],
          "counts": [3, 10, 2]
        }
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT status, COUNT(*) AS cnt
        FROM records
        GROUP BY status
        ORDER BY cnt DESC
        """
    )
    rows = cursor.fetchall()
    conn.close()

    # 保证固定顺序展示
    order = ["顺畅", "正常", "艰难"]
    status_map: dict[str, int] = {row[0]: row[1] for row in rows}
    counts = [status_map.get(s, 0) for s in order]
    return {"labels": order, "counts": counts}


def get_top_locations(top_n: int = 10) -> dict:
    """
    获取排便次数 TOP N 地点排行。

    Args:
        top_n: 返回数量，默认 10

    Returns:
        {
          "labels": ["公司厕所", "家", ...],
          "counts": [15, 8, ...]
        }
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT location, COUNT(*) AS cnt
        FROM records
        GROUP BY location
        ORDER BY cnt DESC
        LIMIT ?
        """,
        (top_n,),
    )
    rows = cursor.fetchall()
    conn.close()

    labels = [row[0] for row in rows]
    counts = [row[1] for row in rows]
    return {"labels": labels, "counts": counts}


def get_weekly_avg_duration(weeks: int = 12) -> dict:
    """
    获取最近 N 周的周均单次排便时长（分钟）。

    Args:
        weeks: 统计周数，默认 12 周

    Returns:
        {
          "labels": ["04/01~04/07", ...],
          "avg_minutes": [12.3, 8.5, ...]
        }
    """
    from datetime import timedelta
    conn = get_connection()
    cursor = conn.cursor()

    today = date.today()
    result_labels: list[str]   = []
    result_avgs:   list[float] = []

    for i in range(weeks - 1, -1, -1):
        # 计算该周的起止日期
        week_end   = today - timedelta(weeks=i)
        week_start = week_end - timedelta(days=6)
        label = f"{week_start.strftime('%m/%d')}~{week_end.strftime('%m/%d')}"

        cursor.execute(
            """
            SELECT COALESCE(AVG(duration), 0)
            FROM records
            WHERE start_time >= ? AND start_time <= ?
            """,
            (
                week_start.strftime("%Y-%m-%d") + " 00:00:00",
                week_end.strftime("%Y-%m-%d")   + " 23:59:59",
            ),
        )
        avg_sec = cursor.fetchone()[0]
        result_labels.append(label)
        result_avgs.append(round(avg_sec / 60, 1))

    conn.close()
    return {"labels": result_labels, "avg_minutes": result_avgs}


def get_heatmap_data(days: int = 365) -> dict:
    """
    获取热点图数据：最近 N 天每日排便次数（GitHub 风格贡献热点图）。

    Args:
        days: 统计天数，默认 365 天（约一年）

    Returns:
        {
          "cells":      [{"date": "YYYY-MM-DD", "count": N}, ...],  # 按日期升序
          "max_count":  N,    # 单日最高次数（用于颜色深浅计算）
          "start_date": "YYYY-MM-DD",  # 起始日期
        }
    """
    from datetime import timedelta
    conn = get_connection()
    cursor = conn.cursor()

    today     = date.today()
    start     = today - timedelta(days=days - 1)
    start_str = start.strftime("%Y-%m-%d")

    cursor.execute(
        """
        SELECT substr(start_time, 1, 10) AS day, COUNT(*) AS cnt
        FROM records
        WHERE start_time >= ?
        GROUP BY day
        """,
        (start_str + " 00:00:00",),
    )
    row_map: dict[str, int] = {row[0]: row[1] for row in cursor.fetchall()}
    conn.close()

    # 生成完整日期序列，无数据填 0
    cells: list[dict] = []
    for i in range(days):
        d = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        cells.append({"date": d, "count": row_map.get(d, 0)})

    max_count = max((c["count"] for c in cells), default=0)
    return {"cells": cells, "max_count": max_count, "start_date": start_str}


def get_timeline_data(days: int = 90) -> dict:
    """
    获取 K 线时间轴数据：最近 N 天每条排便记录的当日分钟偏移（0-1439）。
    用于绘制以 0-24h 为 Y 轴、日期为 X 轴的色块时间轴图表。

    Args:
        days: 统计天数，默认 90 天

    Returns:
        {
          "sessions": [{"date", "start_min", "end_min", "duration",
                        "is_paid", "location", "status", "note"}, ...],
          "days":       90,
          "start_date": "YYYY-MM-DD",
        }
    """
    from datetime import timedelta
    conn = get_connection()
    cursor = conn.cursor()

    today     = date.today()
    start     = today - timedelta(days=days - 1)
    start_str = start.strftime("%Y-%m-%d")

    # 用 CASE WHEN 防止跨零点导致 end_min > 1439
    cursor.execute(
        """
        SELECT
            substr(start_time, 1, 10)                                   AS day,
            (CAST(substr(start_time, 12, 2) AS INTEGER) * 60
             + CAST(substr(start_time, 15, 2) AS INTEGER))              AS start_min,
            CASE
              WHEN (CAST(substr(end_time, 12, 2) AS INTEGER) * 60
                    + CAST(substr(end_time, 15, 2) AS INTEGER)) > 1439
              THEN 1439
              ELSE (CAST(substr(end_time, 12, 2) AS INTEGER) * 60
                    + CAST(substr(end_time, 15, 2) AS INTEGER))
            END                                                          AS end_min,
            duration,
            is_paid,
            location,
            status,
            note
        FROM records
        WHERE start_time >= ?
        ORDER BY start_time ASC
        """,
        (start_str + " 00:00:00",),
    )
    rows = cursor.fetchall()
    conn.close()

    sessions = [
        {
            "date":      row[0],
            "start_min": row[1],
            "end_min":   row[2],
            "duration":  row[3],
            "is_paid":   row[4],
            "location":  row[5],
            "status":    row[6],
            "note":      row[7],
        }
        for row in rows
    ]
    return {"sessions": sessions, "days": days, "start_date": start_str}


def get_chart_data() -> dict:
    """
    一次性获取所有图表所需数据（供前端单次请求加载）。

    Returns:
        包含以下子键的字典：
        - daily_trend:    最近 30 天每日次数与带薪时长
        - hourly:         24 小时时段分布
        - paid_ratio:     带薪 vs 非带薪
        - status:         排便状态分布
        - top_locations:  TOP 10 地点
        - weekly_avg:     最近 12 周平均时长
        - heatmap:        最近 365 天热点图数据
        - timeline:       最近 90 天 K 线时间轴数据
        - base_stats:     基础汇总统计
    """
    return {
        "daily_trend":   get_daily_trend(30),
        "hourly":        get_hourly_distribution(),
        "paid_ratio":    get_paid_ratio(),
        "status":        get_status_distribution(),
        "top_locations": get_top_locations(10),
        "weekly_avg":    get_weekly_avg_duration(12),
        "heatmap":       get_heatmap_data(365),
        "timeline":      get_timeline_data(90),
        "base_stats":    get_stats(),
    }
