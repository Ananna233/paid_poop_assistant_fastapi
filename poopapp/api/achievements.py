"""
poopapp.api.achievements - 成就系统相关路由
======================================
处理成就查询和解锁状态
"""

from fastapi import APIRouter

from poopapp.core import database as db
from poopapp.core import achievements as ach_module

router = APIRouter(prefix="/api/achievements", tags=["成就"])


@router.get(
    "",
    summary="获取所有成就及解锁状态",
    description="返回全部 50+ 种成就定义，每条附带是否已解锁（unlocked 字段）。",
)
async def get_achievements_api() -> dict:
    """
    返回所有成就及其解锁状态。

    对于隐藏成就（hidden=True），若未解锁则名称和描述替换为 "???" 以保持惊喜感。
    """
    unlocked_ids = db.get_unlocked_achievement_ids()
    all_achievements = ach_module.get_all_achievements_with_status(unlocked_ids)

    # 隐藏成就未解锁时，对外隐藏真实信息
    for a in all_achievements:
        if a["hidden"] and not a["unlocked"]:
            a["name"]        = "???"
            a["description"] = "隐藏成就，解锁后揭晓"
            a["condition"]   = "???"

    unlocked_count = sum(1 for a in all_achievements if a["unlocked"])
    return {
        "total":           len(all_achievements),
        "unlocked_count":  unlocked_count,
        "achievements":    all_achievements,
    }
