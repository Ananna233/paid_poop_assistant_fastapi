"""
poopapp.api.users - 用户管理 API 路由
"""

from fastapi import APIRouter, HTTPException

from poopapp.models.schemas import UserSetup, NicknameUpdate, UserResponse
from poopapp.core import database as db

router = APIRouter(prefix="/api/user", tags=["用户"])


@router.get(
    "",
    response_model=UserResponse,
    summary="获取当前用户信息",
    description="返回当前用户的昵称和唯一 ID。首次使用时返回 404，前端据此弹出昵称设置弹窗。",
)
async def get_user_api() -> UserResponse:
    user = db.get_user()
    if not user:
        raise HTTPException(status_code=404, detail="未找到用户配置，请先完成首次设置")
    return UserResponse(**user)


@router.post(
    "/setup",
    response_model=UserResponse,
    summary="首次设置用户（昵称）",
    description="首次启动时调用，生成唯一 ID 并绑定昵称。昵称为空则随机生成。",
)
async def setup_user_api(body: UserSetup) -> UserResponse:
    if db.has_user():
        raise HTTPException(status_code=400, detail="用户已存在，请勿重复设置")
    user = db.create_user(body.nickname)
    return UserResponse(**user)


@router.put(
    "/nickname",
    response_model=UserResponse,
    summary="修改用户昵称",
    description="更新当前用户昵称，昵称不能为纯空格。",
)
async def update_nickname_api(body: NicknameUpdate) -> UserResponse:
    user = db.get_user()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在，请先完成首次设置")
    if not body.nickname.strip():
        raise HTTPException(status_code=422, detail="请输入有效昵称")
    db.update_nickname(user["user_id"], body.nickname)
    updated = db.get_user()
    return UserResponse(**updated)
