"""
main.py - 带薪拉屎助手 FastAPI 主程序入口
==========================================
模块化重构后的应用入口文件

本地访问  ： http://127.0.0.1:9527
局域网访问 ： http://<本机IP>:9527
API 文档   ： http://127.0.0.1:9527/docs  （Swagger UI）
ReDoc 文档 ： http://127.0.0.1:9527/redoc

启动命令：
    python main.py
"""

import socket
import uvicorn

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core import database as db
from app.api import pages, records, stats, achievements, users


# ─────────────────────────────────────────────────────────────
#  FastAPI 应用初始化
# ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="带薪拉屎助手 API",
    description="""
## 带薪拉屎助手 🚽💩

> 记录每一次"正当摸鱼"，解锁属于打工人的专属成就。

### 功能概览
| 模块       | 说明                                                     |
|------------|----------------------------------------------------------|
| 核心打卡   | 记录排便时间、地点、状态；自动判定是否带薪               |
| 历史记录   | 查询全部排便记录（按时间倒序）                           |
| 成就系统   | 50+ 种趣味成就，每次保存后自动解锁检测                   |
| 数据统计   | 今日次数、总次数、带薪时长等统计数据                     |
| 数据可视化 | 8 种图表展示排便数据趋势和分布                           |

### 带薪判定规则
排便开始时间在 **09:00–18:00** 之间，则标记为「带薪」，否则为「非带薪」。

### 数据存储
所有数据存储在本地 `poop.db`（SQLite），删除该文件即可清空数据，隐私安全有保障。
""",
    version="1.0.0",
    contact={
        "name": "带薪拉屎助手",
        "url": "http://127.0.0.1:9527",
    },
    openapi_tags=[
        {"name": "页面",   "description": "HTML 页面路由（浏览器访问）"},
        {"name": "记录",   "description": "排便记录的增删查"},
        {"name": "统计",   "description": "汇总统计数据接口"},
        {"name": "可视化", "description": "图表专用数据接口（日趋势 / 时段分布 / 带薪占比等）"},
        {"name": "成就",   "description": "成就系统接口"},
    ],
)

# ── 挂载静态文件：成就图标目录 ────────────────────────────────
app.mount("/img", StaticFiles(directory="img"), name="img")

# ── 应用启动时初始化数据库 ──────────────────────────────────
@app.on_event("startup")
async def startup_event() -> None:
    """应用启动时自动创建数据库表（若不存在）"""
    db.init_db()


# ─────────────────────────────────────────────────────────────
#  注册路由模块
# ─────────────────────────────────────────────────────────────

# 页面路由（HTML）
app.include_router(pages.router)

# API 路由（JSON）
app.include_router(records.router)
app.include_router(stats.router)
app.include_router(achievements.router)
app.include_router(users.router)


# ─────────────────────────────────────────────────────────────
#  工具函数：获取本机局域网 IP
# ─────────────────────────────────────────────────────────────

def _get_local_ip() -> str:
    """尝试获取本机局域网 IP 地址，失败时返回空字符串"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return ""


# ─────────────────────────────────────────────────────────────
#  程序入口
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    local_ip = _get_local_ip()
    print("=" * 55)
    print("  💩  带薪拉屎助手 已启动！")
    print("=" * 55)
    print(f"  本地访问  ： http://127.0.0.1:9527")
    if local_ip:
        print(f"  局域网访问 ： http://{local_ip}:9527")
    print(f"  API 文档   ： http://127.0.0.1:9527/docs")
    print("=" * 55)
    print("  按 Ctrl+C 停止服务")
    print()

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=9527,
        reload=False,    # 生产模式关闭热重载
        access_log=True,
    )
