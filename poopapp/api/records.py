"""
poopapp.api.records - 排便记录相关路由
====================================
处理记录的增删查操作
"""

from fastapi import APIRouter, HTTPException

from poopapp.models.schemas import RecordCreate, RecordUpdate, RecordResponse, AchievementInfo
from poopapp.core import database as db
from poopapp.core import achievements as ach_module
from poopapp.utils.helpers import calc_is_paid, format_duration, parse_work_hours

router = APIRouter(prefix="/api/records", tags=["记录"])


@router.post(
    "",
    response_model=RecordResponse,
    summary="保存排便记录",
    description="""
保存一次排便记录，服务端自动：
1. 根据开始时间判断是否带薪（09:00–18:00 为带薪）
2. 插入数据库
3. 检测所有成就条件，返回本次新解锁的成就列表

> **注意**：`start_time` 和 `end_time` 由前端 JavaScript 在本地记录，`duration` 由前端计算后传入。
""",
)
async def save_record_api(record: RecordCreate) -> RecordResponse:
    """
    保存排便记录并触发成就检测。

    前端打卡流程：
    1. 点击「开始拉屎」→ JS 记录 `startTime = new Date()`
    2. 点击「结束拉屎」→ JS 记录 `endTime` 并计算 `duration`
    3. JS 调用本接口提交数据
    4. 前端根据返回的 `newly_unlocked` 展示成就弹窗
    """
    # ── 1. 判断是否带薪 ──────────────────────────────────────
    user = db.get_user()
    ws, we = parse_work_hours(user)
    is_paid = calc_is_paid(record.start_time, ws, we)

    # ── 3. 保存到数据库 ──────────────────────────────────────
    record_id = db.save_record(
        start_time=record.start_time,
        end_time=record.end_time,
        duration=round(record.duration, 1),
        is_paid=is_paid,
        location=record.location.strip() or "公司厕所",
        status=record.status,
        note=record.note,
        coordinate=record.coordinate.strip() or "未知地址",
        user_id=user["user_id"] if user else None,
    )

    # ── 4. 拉取全量记录（升序，用于成就检测） ────────────────
    all_records = db.get_all_records_asc()
    new_record = db.get_record_by_id(record_id)

    # ── 5. 获取已解锁成就集合 ────────────────────────────────
    unlocked_ids = db.get_unlocked_achievement_ids()

    # ── 6. 成就检测 ───────────────────────────────────────────
    newly_unlocked_ids = ach_module.check_achievements(
        new_record=new_record,
        all_records=all_records,
        unlocked_ids=unlocked_ids,  # 函数内部会原地更新此集合
    )

    # ── 7. 写入新解锁成就 ─────────────────────────────────────
    for ach_id in newly_unlocked_ids:
        db.unlock_achievement(ach_id)

    # ── 8. 组装成就详情返回（隐藏成就不在弹窗列表中）────────
    newly_unlocked_details: list[AchievementInfo] = []
    for ach_id in newly_unlocked_ids:
        ach_info = ach_module.ACHIEVEMENT_MAP.get(ach_id)
        if ach_info and not ach_info["hidden"]:  # 隐藏成就不弹窗
            newly_unlocked_details.append(
                AchievementInfo(
                    id=ach_info["id"],
                    name=ach_info["name"],
                    rarity=ach_info["rarity"],
                    category=ach_info["category"],
                    description=ach_info["description"],
                    condition=ach_info["condition"],
                    hidden=ach_info["hidden"],
                )
            )

    today_count = db.get_today_count()

    return RecordResponse(
        success=True,
        record_id=record_id,
        is_paid=is_paid,
        today_count=today_count,
        newly_unlocked=newly_unlocked_details,
    )


@router.get(
    "",
    summary="获取所有排便记录",
    description="返回全部排便记录（按时间倒序），含带薪标识、时长等字段。",
    response_description="排便记录列表",
)
async def get_records_api() -> dict:
    """返回所有排便记录（JSON 格式）"""
    records = db.get_all_records()
    for r in records:
        r["duration_str"] = format_duration(r["duration"])
    return {"total": len(records), "records": records}


@router.get(
    "/locations",
    summary="获取历史地点列表",
    description="返回历史排便地点，按使用频次倒序，供前端下拉提示使用。",
)
async def get_locations_api() -> dict:
    data = db.get_top_locations(20)
    return {"locations": data["labels"]}


@router.get(
    "/statuses",
    summary="获取历史排便状态列表",
    description="返回历史中用过的排便状态，按频次倒序。",
)
async def get_statuses_api() -> dict:
    records = db.get_all_records()
    from collections import Counter
    counter = Counter(r["status"] for r in records if r.get("status"))
    return {"statuses": [s for s, _ in counter.most_common(20)]}


@router.get(
    "/notes",
    summary="获取历史备注列表",
    description="返回历史中用过的备注，按频次倒序。",
)
async def get_notes_api() -> dict:
    records = db.get_all_records()
    from collections import Counter
    counter = Counter(r["note"] for r in records if r.get("note"))
    return {"notes": [n for n, _ in counter.most_common(20)]}


@router.get(
    "/today",
    summary="获取今日记录与统计",
    description="返回今日所有排便记录及今日次数、今日带薪时长等统计信息。",
)
async def get_today_api() -> dict:
    """返回今日排便记录列表及今日统计"""
    records = db.get_today_records()
    for r in records:
        r["duration_str"] = format_duration(r["duration"])
    today_paid_duration = sum(r["duration"] for r in records if r["is_paid"] == 1)
    return {
        "today_count":        len(records),
        "today_paid_count":   sum(1 for r in records if r["is_paid"] == 1),
        "today_paid_duration": today_paid_duration,
        "today_paid_duration_str": format_duration(today_paid_duration),
        "records": records,
    }


@router.delete(
    "/{record_id}",
    summary="删除指定排便记录",
    description="根据记录 ID 删除单条排便记录。删除后不会回收已解锁成就。",
)
async def delete_record_api(record_id: int) -> dict:
    """
    删除指定 ID 的排便记录。

    Args:
        record_id: 记录 ID

    Returns:
        {"success": True, "message": "删除成功"}

    Raises:
        HTTPException: 记录不存在时返回 404
    """
    record = db.get_record_by_id(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")

    db.delete_record(record_id)
    return {"success": True, "message": "删除成功"}


@router.put(
    "/{record_id}",
    summary="更新指定排便记录",
    description="根据记录 ID 更新单条排便记录的字段。仅更新传入的非空字段，start_time 变更时自动重算 is_paid，时间变更时自动重算 duration。",
)
async def update_record_api(record_id: int, update: RecordUpdate) -> dict:
    record = db.get_record_by_id(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")

    data = {k: v for k, v in update.dict(exclude_unset=True).items() if v is not None}
    if not data:
        return {"success": True, "message": "无变更"}

    # 如果改了开始时间且未手动指定 is_paid，则自动重算
    if "start_time" in data and "is_paid" not in data:
        user = db.get_user()
        ws, we = parse_work_hours(user)
        data["is_paid"] = calc_is_paid(data["start_time"], ws, we)

    # 如果改了时间，重算 duration
    if "start_time" in data or "end_time" in data:
        from datetime import datetime
        st_str = data.get("start_time", record["start_time"])
        et_str = data.get("end_time", record["end_time"])
        st = datetime.strptime(st_str, "%Y-%m-%d %H:%M:%S")
        et = datetime.strptime(et_str, "%Y-%m-%d %H:%M:%S")
        data["duration"] = round((et - st).total_seconds(), 1)

    ok = db.update_record(record_id, **data)
    if not ok:
        raise HTTPException(status_code=500, detail="更新失败")

    updated = db.get_record_by_id(record_id)
    return {"success": True, "message": "更新成功", "record": updated}
