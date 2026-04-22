"""
achievements.py - 成就系统模块
================================
定义全部成就及其解锁判定逻辑。
每次保存排便记录后，由 main.py 调用 check_achievements() 自动检测并返回
本次新解锁的成就列表。

成就分类：
  T  - 时长成就（单次排便时长相关）
  F  - 频次成就（排便次数、连续性相关）
  P  - 地点成就（排便地点相关）
  W  - 上班成就（工作时间相关）
  S  - 社交成就（好友记录，需后续开发）
  M  - 行为成就（备注/状态相关）
  H  - 隐藏彩蛋成就（解锁后不弹窗，仅在成就列表显示）
"""

from datetime import datetime, timedelta
from typing import Optional

# ─────────────────────────────────────────────────────────────
#  成就完整定义表
# ─────────────────────────────────────────────────────────────

ACHIEVEMENTS: list[dict] = [
    # ───── T 系列：时长成就 ─────────────────────────────────────
    {
        "id": "T01", "name": "飞一样的感觉",
        "rarity": "普通",  "category": "时长",  "hidden": False,
        "description": "快到仿佛没发生过",
        "condition": "单次排便时长 ≤ 30 秒",
    },
    {
        "id": "T02", "name": "闪电出舱",
        "rarity": "稀有",  "category": "时长",  "hidden": False,
        "description": "速度型肠道选手",
        "condition": "单次排便时长 ≤ 20 秒",
    },
    {
        "id": "T03", "name": "卡点小王子",
        "rarity": "普通",  "category": "时长",  "hidden": False,
        "description": "时间管理大师",
        "condition": "单次排便时长刚好 5 / 10 / 15 分钟（允许 ±5 秒误差）",
    },
    {
        "id": "T04", "name": "痣选",
        "rarity": "稀有",  "category": "时长",  "hidden": False,
        "description": "带薪拉屎界的王者",
        "condition": "单次排便时长 ≥ 30 分钟",
    },
    {
        "id": "T05", "name": "厕所钉子户",
        "rarity": "史诗",  "category": "时长",  "hidden": False,
        "description": "建议直接搬工位进厕所",
        "condition": "单次排便时长 ≥ 60 分钟",
    },
    {
        "id": "T06", "name": "蹲穿地心",
        "rarity": "传说",  "category": "时长",  "hidden": False,
        "description": "建议申请工伤",
        "condition": "单次排便时长 ≥ 120 分钟",
    },
    {
        "id": "T07", "name": "快闪常客",
        "rarity": "稀有",  "category": "时长",  "hidden": False,
        "description": "主打一个绝不逗留",
        "condition": "一周内 5 次排便时长 ≤ 1 分钟",
    },

    # ───── F 系列：频次成就 ─────────────────────────────────────
    {
        "id": "F01", "name": "我真的拉了",
        "rarity": "普通",  "category": "频次",  "hidden": False,
        "description": "今天火力很猛",
        "condition": "单日排便 4 次",
    },
    {
        "id": "F02", "name": "喷射战士",
        "rarity": "稀有",  "category": "频次",  "hidden": False,
        "description": "肠道进入狂暴模式",
        "condition": "单日排便 ≥ 5 次",
    },
    {
        "id": "F03", "name": "大腹便便",
        "rarity": "普通",  "category": "频次",  "hidden": False,
        "description": "存货充足，请勿靠近",
        "condition": "连续 3 天未排便后今天记录",
    },
    {
        "id": "F04", "name": "憋屎王者",
        "rarity": "稀有",  "category": "频次",  "hidden": False,
        "description": "铁肛门认证",
        "condition": "连续 5 天未排便后今天记录",
    },
    {
        "id": "F05", "name": "肠道永动机",
        "rarity": "稀有",  "category": "频次",  "hidden": False,
        "description": "规律得令人害怕",
        "condition": "连续 7 天每日至少排便 1 次",
    },
    {
        "id": "F06", "name": "一日三蹲",
        "rarity": "普通",  "category": "频次",  "hidden": False,
        "description": "标准套餐，营养均衡",
        "condition": "单日精准排便 3 次",
    },
    {
        "id": "F07", "name": "半月规律帝",
        "rarity": "史诗",  "category": "频次",  "hidden": False,
        "description": "肠道比闹钟还准",
        "condition": "连续 15 天每日至少排便 1 次",
    },

    # ───── P 系列：地点成就 ─────────────────────────────────────
    {
        "id": "P01", "name": "厕所萌新",
        "rarity": "普通",  "category": "地点",  "hidden": False,
        "description": "刚刚开始探索世界",
        "condition": "累计排便地点达 5 个不同位置",
    },
    {
        "id": "P02", "name": "城市猎人",
        "rarity": "稀有",  "category": "地点",  "hidden": False,
        "description": "全城厕所都有你的痕迹",
        "condition": "累计排便地点达 50 个不同位置",
    },
    {
        "id": "P04", "name": "出差战神",
        "rarity": "稀有",  "category": "地点",  "hidden": False,
        "description": "走到哪拉到哪",
        "condition": "连续 3 天在酒店/宾馆/民宿等地点排便",
    },
    {
        "id": "P05", "name": "景区打卡王",
        "rarity": "稀有",  "category": "地点",  "hidden": False,
        "description": "风景不错，肠道也不错",
        "condition": "在 5A 景区厕所排便（地点包含'景区'等关键词）",
    },
    {
        "id": "P06", "name": "交通工具达人",
        "rarity": "史诗",  "category": "地点",  "hidden": False,
        "description": "移动拉屎大师",
        "condition": "在高铁、飞机、大巴上均排便过",
    },
    {
        "id": "P07", "name": "深夜摸屎人",
        "rarity": "普通",  "category": "地点",  "hidden": False,
        "description": "熬夜党的专属仪式",
        "condition": "在凌晨 2:00–5:00 排便",
    },
    {
        "id": "P08", "name": "路边野蹲",
        "rarity": "史诗",  "category": "地点",  "hidden": False,
        "description": "回归自然，亲近大地",
        "condition": "在野外/户外/山上等地点排便",
    },
    {
        "id": "P09", "name": "海底捞自由",
        "rarity": "稀有",  "category": "地点",  "hidden": False,
        "description": "连锁厕所征服者",
        "condition": "在海底捞、麦当劳、肯德基等知名连锁店内排便",
    },

    # ───── W 系列：上班成就 ─────────────────────────────────────
    {
        "id": "W01", "name": "上班路上",
        "rarity": "普通",  "category": "上班",  "hidden": False,
        "description": "到岗先热身",
        "condition": "上班后 1 小时内（9:00–10:00）排便",
    },
    {
        "id": "W02", "name": "上班即开蹲",
        "rarity": "稀有",  "category": "上班",  "hidden": False,
        "description": "摸鱼从进门开始",
        "condition": "9:00–9:10 内开始排便",
    },
    {
        "id": "W03", "name": "下班冲刺手",
        "rarity": "普通",  "category": "上班",  "hidden": False,
        "description": "卡点下班小天才",
        "condition": "下班前 10 分钟（17:50–18:00）开始排便",
    },
    {
        "id": "W04", "name": "带薪摸鱼大师",
        "rarity": "稀有",  "category": "上班",  "hidden": False,
        "description": "老板看了想开除",
        "condition": "一周内带薪排便总时长 ≥ 2 小时",
    },
    {
        "id": "W05", "name": "摸鱼天花板",
        "rarity": "史诗",  "category": "上班",  "hidden": False,
        "description": "建议直接住厕所",
        "condition": "单日带薪排便总时长 ≥ 1 小时",
    },
    {
        "id": "W06", "name": "会议间隙大师",
        "rarity": "史诗",  "category": "上班",  "hidden": False,
        "description": "时间管理顶级理解",
        "condition": "会议期间偷偷排便（暂需手动触发，未来版本自动检测）",
    },
    {
        "id": "W07", "name": "准时蹲坑人",
        "rarity": "传说",  "category": "上班",  "hidden": False,
        "description": "肠道懂职场",
        "condition": "连续 7 天在同一时段（±30 分钟）排便",
    },
    {
        "id": "W08", "name": "反向摸鱼",
        "rarity": "稀有",  "category": "上班",  "hidden": False,
        "description": "休息才是真放松",
        "condition": "周末排便总时长 > 工作日排便总时长",
    },
    {
        "id": "W09", "name": "工位守护者",
        "rarity": "稀有",  "category": "上班",  "hidden": False,
        "description": "爱岗敬业模范",
        "condition": "整个工作日（今天是周一到周五）0 次带薪排便，且下班后才记录",
    },

    # ───── S 系列：社交成就（需后续扩展好友功能）─────────────
    {
        "id": "S01", "name": "拉拉队",
        "rarity": "普通",  "category": "社交",  "hidden": False,
        "description": "专业记录员上线",
        "condition": "帮朋友记录排便 3 次（需好友功能）",
    },
    {
        "id": "S02", "name": "拉拉队长",
        "rarity": "稀有",  "category": "社交",  "hidden": False,
        "description": "朋友拉屎你负责记账",
        "condition": "帮朋友记录排便 10 次（需好友功能）",
    },
    {
        "id": "S03", "name": "厕所交际花",
        "rarity": "史诗",  "category": "社交",  "hidden": False,
        "description": "人脉遍布厕所",
        "condition": "给 5 个不同好友代记排便（需好友功能）",
    },
    {
        "id": "S04", "name": "最佳损友",
        "rarity": "稀有",  "category": "社交",  "hidden": False,
        "description": "你比他更懂他的肠道",
        "condition": "连续 3 天帮同一朋友代记排便（需好友功能）",
    },
    {
        "id": "S05", "name": "双人成行",
        "rarity": "史诗",  "category": "社交",  "hidden": False,
        "description": "双人同步，默契拉满",
        "condition": "与好友定位相近且同时排便（需好友+定位功能）",
    },
    {
        "id": "S06", "name": "互蹲好友",
        "rarity": "传说",  "category": "社交",  "hidden": False,
        "description": "真正的生死之交",
        "condition": "互相记录对方排便 ≥ 5 次（需好友功能）",
    },

    # ───── M 系列：行为成就 ─────────────────────────────────────
    {
        "id": "M01", "name": "手机重度依赖",
        "rarity": "普通",  "category": "行为",  "hidden": False,
        "description": "没有手机拉不出来",
        "condition": "单次排便 ≥ 20 分钟且备注为「刷手机」",
    },
    {
        "id": "M02", "name": "厕所思想家",
        "rarity": "稀有",  "category": "行为",  "hidden": False,
        "description": "灵感都在厕所产生",
        "condition": "单次排便 ≥ 15 分钟且备注为「思考人生」",
    },
    {
        "id": "M03", "name": "厕所歌神",
        "rarity": "稀有",  "category": "行为",  "hidden": False,
        "description": "麦霸从厕所开始",
        "condition": "备注标记「唱歌」累计达 5 次",
    },
    {
        "id": "M04", "name": "无手机战神",
        "rarity": "史诗",  "category": "行为",  "hidden": False,
        "description": "返璞归真",
        "condition": "备注标记「无手机」累计达 10 次",
    },
    {
        "id": "M05", "name": "意外之喜",
        "rarity": "稀有",  "category": "行为",  "hidden": False,
        "description": "人生处处是惊喜",
        "condition": "备注标记「意外之喜」（本想放屁，结果拉出）",
    },
    {
        "id": "M06", "name": "肠道通杀",
        "rarity": "稀有",  "category": "行为",  "hidden": False,
        "description": "体验卡全开",
        "condition": "一周内顺畅、正常、艰难三种状态全部触发过",
    },
    {
        "id": "M07", "name": "玄学蹲坑",
        "rarity": "史诗",  "category": "行为",  "hidden": False,
        "description": "肠道进入机械模式",
        "condition": "连续 3 次排便时长相差 ≤ 1 秒",
    },
    {
        "id": "M08", "name": "不带走一片云彩",
        "rarity": "普通",  "category": "行为",  "hidden": False,
        "description": "极简生活实践者",
        "condition": "备注为「无」（纯排便）累计达 3 次",
    },
    {
        "id": "M09", "name": "卡点王者",
        "rarity": "传说",  "category": "行为",  "hidden": False,
        "description": "好运从肠道开始",
        "condition": "单次排便时长刚好为吉利时间：8分8秒 / 13分13秒 / 6分6秒 / 18分18秒 / 88秒 / 888秒（±1秒）",
    },

    # ───── H 系列：隐藏彩蛋成就（解锁后不弹窗）─────────────
    {
        "id": "H01", "name": "天选之人",
        "rarity": "传说",  "category": "彩蛋",  "hidden": True,
        "description": "肠道自带精准计时器",
        "condition": "连续 3 次排便的秒数部分完全相同",
    },
    {
        "id": "H02", "name": "厕所锦鲤",
        "rarity": "稀有",  "category": "彩蛋",  "hidden": True,
        "description": "蹲厕所也能撞大运",
        "condition": "拉屎时刚好收到红包/好消息（暂无法自动检测）",
    },
    {
        "id": "H03", "name": "空蹲一场",
        "rarity": "稀有",  "category": "彩蛋",  "hidden": True,
        "description": "白蹲一趟，主打陪伴",
        "condition": "开始计时后 1 分钟内结束（可能是白跑一趟）",
    },
    {
        "id": "H04", "name": "跨年蹲神",
        "rarity": "传说",  "category": "彩蛋",  "hidden": True,
        "description": "以排便开启新一年，圆满收官",
        "condition": "跨年夜（12月31日23时–1月1日0时30分）正在排便",
    },
    {
        "id": "H05", "name": "老板来了",
        "rarity": "彩蛋",  "category": "彩蛋",  "hidden": True,
        "description": "主打一个心惊胆战，速战速决",
        "condition": "单次排便 ≤ 10 秒内匆忙结束",
    },
    {
        "id": "H06", "name": "带薪摸鱼0次",
        "rarity": "彩蛋",  "category": "彩蛋",  "hidden": True,
        "description": "打工人中的卷王，厕所都不待",
        "condition": "整个自然月内完全没有带薪拉屎记录",
    },
]

# 用 ID 快速查找成就信息
ACHIEVEMENT_MAP: dict[str, dict] = {a["id"]: a for a in ACHIEVEMENTS}


# ─────────────────────────────────────────────────────────────
#  成就检测核心函数
# ─────────────────────────────────────────────────────────────

def check_achievements(
    new_record: dict,
    all_records: list[dict],
    unlocked_ids: set[str],
) -> list[str]:
    """
    检测本次记录是否触发新成就。

    每次保存排便记录后调用，内部遍历所有可自动检测的成就条件。
    社交类（S 系列）和部分特殊成就（H02/W06）无法自动检测，跳过。

    Args:
        new_record:   刚保存的记录字典（含 id、start_time、duration 等字段）
        all_records:  所有历史记录列表（升序，已包含 new_record）
        unlocked_ids: 当前已解锁的成就 ID 集合（函数内部会原地更新）

    Returns:
        本次新解锁的成就 ID 列表（可能为空）
    """
    newly_unlocked: list[str] = []

    def try_unlock(achievement_id: str) -> None:
        """尝试解锁一个成就（已解锁则跳过）"""
        if achievement_id not in unlocked_ids:
            newly_unlocked.append(achievement_id)
            unlocked_ids.add(achievement_id)

    # ── 提取当前记录的常用字段 ────────────────────────────────
    duration: float = new_record["duration"]
    start_dt: datetime = datetime.strptime(new_record["start_time"], "%Y-%m-%d %H:%M:%S")
    note: str = new_record.get("note", "无")
    status: str = new_record.get("status", "正常")
    location: str = new_record.get("location", "")
    is_paid: int = new_record.get("is_paid", 0)

    # 今日日期前缀（YYYY-MM-DD）
    today_str: str = start_dt.strftime("%Y-%m-%d")
    # 所有有记录的日期集合（精确到天）
    all_dates: set[str] = {r["start_time"][:10] for r in all_records}
    # 今日记录列表
    today_records: list[dict] = [r for r in all_records if r["start_time"].startswith(today_str)]

    # ═══════════════════════════════════════════════════════════
    #  T 系列：时长成就
    # ═══════════════════════════════════════════════════════════

    # T01：≤30 秒
    if duration <= 30:
        try_unlock("T01")

    # T02：≤20 秒
    if duration <= 20:
        try_unlock("T02")

    # T03：刚好 5 / 10 / 15 分钟（±5 秒容差）
    for target_min in [5, 10, 15]:
        if abs(duration - target_min * 60) <= 5:
            try_unlock("T03")
            break

    # T04：≥30 分钟
    if duration >= 1800:
        try_unlock("T04")

    # T05：≥60 分钟
    if duration >= 3600:
        try_unlock("T05")

    # T06：≥120 分钟
    if duration >= 7200:
        try_unlock("T06")

    # T07：过去 7 天内，时长 ≤1 分钟的记录 ≥5 次
    week_ago: datetime = start_dt - timedelta(days=7)
    short_in_week: int = sum(
        1 for r in all_records
        if r["duration"] <= 60
        and datetime.strptime(r["start_time"], "%Y-%m-%d %H:%M:%S") >= week_ago
    )
    if short_in_week >= 5:
        try_unlock("T07")

    # ═══════════════════════════════════════════════════════════
    #  F 系列：频次成就
    # ═══════════════════════════════════════════════════════════

    today_count: int = len(today_records)

    # F01：单日 4 次（精确等于，仅在第 4 次时解锁提示）
    if today_count == 4:
        try_unlock("F01")

    # F02：单日 ≥5 次
    if today_count >= 5:
        try_unlock("F02")

    # F06：单日精准 3 次
    if today_count == 3:
        try_unlock("F06")

    # F03：前 3 天连续无记录（"回来"记录时触发）
    prev_3: list[str] = [
        (start_dt - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(1, 4)
    ]
    if all(d not in all_dates for d in prev_3):
        try_unlock("F03")

    # F04：前 5 天连续无记录
    prev_5: list[str] = [
        (start_dt - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(1, 6)
    ]
    if all(d not in all_dates for d in prev_5):
        try_unlock("F04")

    # F05：连续 7 天每天有记录
    consecutive_7: int = _count_consecutive_days_with_records(start_dt, all_dates, 7)
    if consecutive_7 >= 7:
        try_unlock("F05")

    # F07：连续 15 天每天有记录
    consecutive_15: int = _count_consecutive_days_with_records(start_dt, all_dates, 15)
    if consecutive_15 >= 15:
        try_unlock("F07")

    # ═══════════════════════════════════════════════════════════
    #  P 系列：地点成就
    # ═══════════════════════════════════════════════════════════

    unique_locations: set[str] = {r["location"] for r in all_records}

    # P01：累计 ≥5 个不同地点
    if len(unique_locations) >= 5:
        try_unlock("P01")

    # P02：累计 ≥50 个不同地点
    if len(unique_locations) >= 50:
        try_unlock("P02")

    # P04：连续 3 天在酒店/宾馆类地点排便
    hotel_kws = ["酒店", "宾馆", "旅馆", "民宿", "客栈", "旅店"]
    if any(k in location for k in hotel_kws):
        hotel_dates: list[str] = sorted({
            r["start_time"][:10]
            for r in all_records
            if any(k in r["location"] for k in hotel_kws)
        })
        if _has_consecutive_days(hotel_dates, 3):
            try_unlock("P04")

    # P05：在景区/5A 景区排便
    scenic_kws = ["5A景区", "景区", "故宫", "颐和园", "西湖", "黄山", "张家界", "九寨沟"]
    if any(k in location for k in scenic_kws):
        try_unlock("P05")

    # P06：高铁、飞机、大巴三种交通工具均排便过
    transport_map = {
        "高铁": ["高铁", "动车", "火车", "高速铁路"],
        "飞机": ["飞机", "机场", "航班"],
        "大巴": ["大巴", "客车", "长途车", "班车"],
    }
    has_transport = {t: False for t in transport_map}
    for r in all_records:
        loc = r["location"]
        for t_type, kws in transport_map.items():
            if any(k in loc for k in kws):
                has_transport[t_type] = True
    if all(has_transport.values()):
        try_unlock("P06")

    # P07：凌晨 2:00–5:00
    if 2 <= start_dt.hour < 5:
        try_unlock("P07")

    # P08：野外/户外
    outdoor_kws = ["野外", "户外", "山上", "公园", "草地", "荒野", "树林", "室外", "田野"]
    if any(k in location for k in outdoor_kws):
        try_unlock("P08")

    # P09：知名连锁店
    chain_kws = ["海底捞", "麦当劳", "肯德基", "星巴克", "必胜客", "全家", "罗森", "711", "7-11"]
    if any(k in location for k in chain_kws):
        try_unlock("P09")

    # ═══════════════════════════════════════════════════════════
    #  W 系列：上班成就（默认工作时间 9:00–18:00）
    # ═══════════════════════════════════════════════════════════

    hour: int = start_dt.hour
    minute: int = start_dt.minute

    # W01：9:00–10:00 之间开始排便
    if 9 <= hour < 10:
        try_unlock("W01")

    # W02：9:00–9:10 之间开始排便
    if hour == 9 and minute <= 10:
        try_unlock("W02")

    # W03：17:50–18:00 之间开始排便
    if hour == 17 and minute >= 50:
        try_unlock("W03")

    # W04：过去 7 天带薪总时长 ≥2 小时
    paid_week: float = sum(
        r["duration"]
        for r in all_records
        if r["is_paid"] == 1
        and datetime.strptime(r["start_time"], "%Y-%m-%d %H:%M:%S") >= week_ago
    )
    if paid_week >= 7200:
        try_unlock("W04")

    # W05：今日带薪总时长 ≥1 小时
    today_paid_duration: float = sum(
        r["duration"] for r in today_records if r["is_paid"] == 1
    )
    if today_paid_duration >= 3600:
        try_unlock("W05")

    # W07：近 7 条记录分布在 7 个不同的日期，且每条起始时间相差 ≤30 分钟
    if len(all_records) >= 7:
        recent_7 = sorted(all_records, key=lambda r: r["start_time"])[-7:]
        dates_in_recent = {r["start_time"][:10] for r in recent_7}
        if len(dates_in_recent) >= 7:
            ref_mins = (
                datetime.strptime(recent_7[-1]["start_time"], "%Y-%m-%d %H:%M:%S").hour * 60
                + datetime.strptime(recent_7[-1]["start_time"], "%Y-%m-%d %H:%M:%S").minute
            )
            if all(
                abs(
                    datetime.strptime(r["start_time"], "%Y-%m-%d %H:%M:%S").hour * 60
                    + datetime.strptime(r["start_time"], "%Y-%m-%d %H:%M:%S").minute
                    - ref_mins
                ) <= 30
                for r in recent_7
            ):
                try_unlock("W07")

    # W08：周末排便总时长 > 工作日排便总时长
    weekend_dur: float = sum(
        r["duration"]
        for r in all_records
        if datetime.strptime(r["start_time"], "%Y-%m-%d %H:%M:%S").weekday() >= 5
    )
    weekday_dur: float = sum(
        r["duration"]
        for r in all_records
        if datetime.strptime(r["start_time"], "%Y-%m-%d %H:%M:%S").weekday() < 5
    )
    if weekend_dur > weekday_dur > 0:
        try_unlock("W08")

    # W09：今天是工作日，下班后（≥18:00）且今日0次带薪记录
    if start_dt.weekday() < 5 and hour >= 18:
        today_paid_count: int = sum(1 for r in today_records if r["is_paid"] == 1)
        if today_paid_count == 0:
            try_unlock("W09")

    # ═══════════════════════════════════════════════════════════
    #  M 系列：行为成就
    # ═══════════════════════════════════════════════════════════

    # M01：单次 ≥20 分钟 + 刷手机
    if duration >= 1200 and "刷手机" in note:
        try_unlock("M01")

    # M02：单次 ≥15 分钟 + 思考人生
    if duration >= 900 and "思考人生" in note:
        try_unlock("M02")

    # M03：备注含"唱歌"累计 ≥5 次
    sing_count: int = sum(1 for r in all_records if "唱歌" in r.get("note", ""))
    if sing_count >= 5:
        try_unlock("M03")

    # M04：备注为"无手机"累计 ≥10 次
    no_phone_count: int = sum(
        1 for r in all_records if "无手机" in r.get("note", "")
    )
    if no_phone_count >= 10:
        try_unlock("M04")

    # M05：备注含"意外之喜"
    if "意外之喜" in note:
        try_unlock("M05")

    # M06：过去 7 天内，顺畅、正常、艰难三种状态均出现过
    week_statuses: set[str] = {
        r["status"]
        for r in all_records
        if datetime.strptime(r["start_time"], "%Y-%m-%d %H:%M:%S") >= week_ago
    }
    if {"顺畅", "正常", "艰难"}.issubset(week_statuses):
        try_unlock("M06")

    # M07：最近 3 条记录时长相差 ≤1 秒（肠道机械模式）
    if len(all_records) >= 3:
        last_3 = sorted(all_records, key=lambda r: r["start_time"])[-3:]
        if (
            abs(last_3[0]["duration"] - last_3[1]["duration"]) <= 1
            and abs(last_3[1]["duration"] - last_3[2]["duration"]) <= 1
        ):
            try_unlock("M07")

    # M08：备注为"无"（纯排便）累计 ≥3 次
    pure_count: int = sum(
        1 for r in all_records if r.get("note", "无") == "无"
    )
    if pure_count >= 3:
        try_unlock("M08")

    # M09：时长刚好为吉利秒数（±1 秒）
    lucky_seconds = [
        8 * 60 + 8,    # 8分8秒 = 488秒
        13 * 60 + 13,  # 13分13秒 = 793秒
        6 * 60 + 6,    # 6分6秒 = 366秒
        18 * 60 + 18,  # 18分18秒 = 1098秒
        88,            # 88秒
        888,           # 888秒（14分48秒）
        666,           # 666秒（11分6秒）
    ]
    for lucky_sec in lucky_seconds:
        if abs(duration - lucky_sec) <= 1:
            try_unlock("M09")
            break

    # ═══════════════════════════════════════════════════════════
    #  H 系列：隐藏彩蛋成就
    # ═══════════════════════════════════════════════════════════

    # H01：连续 3 次排便的「秒数部分」完全相同
    if len(all_records) >= 3:
        last_3 = sorted(all_records, key=lambda r: r["start_time"])[-3:]
        secs_parts = [int(r["duration"]) % 60 for r in last_3]
        if len(set(secs_parts)) == 1:
            try_unlock("H01")

    # H03：单次排便时长 ≤60 秒（可能是空蹲）
    if duration <= 60:
        try_unlock("H03")

    # H04：跨年夜（12月31日23时 或 1月1日0时30分内）
    if (
        (start_dt.month == 12 and start_dt.day == 31 and start_dt.hour >= 23)
        or (start_dt.month == 1 and start_dt.day == 1 and start_dt.hour == 0)
    ):
        try_unlock("H04")

    # H05：单次 ≤10 秒（老板来了！）
    if duration <= 10:
        try_unlock("H05")

    # H06：本月所有记录均非带薪
    month_prefix: str = start_dt.strftime("%Y-%m")
    month_records: list[dict] = [
        r for r in all_records if r["start_time"].startswith(month_prefix)
    ]
    if month_records and all(r["is_paid"] == 0 for r in month_records):
        try_unlock("H06")

    return newly_unlocked


# ─────────────────────────────────────────────────────────────
#  辅助函数
# ─────────────────────────────────────────────────────────────

def _count_consecutive_days_with_records(
    base_dt: datetime,
    all_dates: set[str],
    max_days: int,
) -> int:
    """
    从 base_dt 当天向前数，统计连续有排便记录的天数。

    Args:
        base_dt:   基准日期（通常是今天）
        all_dates: 所有有记录的日期集合
        max_days:  最多检查的天数上限

    Returns:
        连续有记录的天数（包括今天）
    """
    count = 0
    for i in range(max_days):
        day_str = (base_dt - timedelta(days=i)).strftime("%Y-%m-%d")
        if day_str in all_dates:
            count += 1
        else:
            break
    return count


def _has_consecutive_days(sorted_dates: list[str], n: int) -> bool:
    """
    检查已排序的日期列表中是否存在 n 天连续日期。

    Args:
        sorted_dates: 升序排列的日期字符串列表（YYYY-MM-DD）
        n:            目标连续天数

    Returns:
        True=存在，False=不存在
    """
    if len(sorted_dates) < n:
        return False
    for i in range(len(sorted_dates) - n + 1):
        base = datetime.strptime(sorted_dates[i], "%Y-%m-%d")
        consecutive = True
        for j in range(1, n):
            expected = (base + timedelta(days=j)).strftime("%Y-%m-%d")
            if sorted_dates[i + j] != expected:
                consecutive = False
                break
        if consecutive:
            return True
    return False


def get_all_achievements_with_status(unlocked_ids: set[str]) -> list[dict]:
    """
    返回完整成就列表，每条成就附带是否已解锁的字段。

    Args:
        unlocked_ids: 已解锁的成就 ID 集合

    Returns:
        成就字典列表（增加 unlocked 字段）
    """
    result = []
    for ach in ACHIEVEMENTS:
        item = dict(ach)
        item["unlocked"] = ach["id"] in unlocked_ids
        result.append(item)
    return result
