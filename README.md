# 💩 带薪拉屎助手

一款基于 FastAPI + SQLite 开发的轻量级工具类应用，记录排便行为、自动判定是否带薪、解锁趣味成就。

## 📋 功能特性

- **核心打卡** - 记录排便时间、地点、状态，自动判定是否带薪（9:00-18:00）
- **历史记录** - 查看所有排便记录，支持删除操作
- **成就系统** - 50+ 种趣味成就，自动解锁检测
- **数据统计** - 今日次数、总次数、带薪时长等统计数据
- **多端访问** - 支持电脑、手机浏览器访问

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动服务

```bash
python main.py
```

启动成功后会显示：

```
🚀 服务已启动！
📱 本地访问：http://127.0.0.1:9527
📱 局域网访问：http://192.168.x.x:9527
📚 API 文档：http://127.0.0.1:9527/docs
```

### 3. 访问应用

- **电脑访问**：浏览器打开 http://127.0.0.1:9527
- **手机访问**：确保手机与电脑在同一 WiFi，浏览器打开局域网地址

## 📁 项目结构

```
paid_poop_assistant_fastapi/
├── main.py              # FastAPI 主程序
├── database.py          # 数据库操作模块
├── achievements.py      # 成就系统模块
├── requirements.txt     # Python 依赖
├── poop.db             # SQLite 数据库（运行后自动生成）
├── templates/          # HTML 模板
│   ├── index.html      # 首页（核心打卡）
│   ├── history.html    # 历史记录页面
│   └── achievements.html # 成就列表页面
└── img/                # 成就图标（可选）
```

## 🔌 API 接口文档

### 1. 保存排便记录

**POST** `/api/records`

```json
{
  "start_time": "2025-04-13 09:30:00",
  "end_time": "2025-04-13 09:45:00",
  "duration": 900.0,
  "location": "公司厕所",
  "status": "正常",
  "note": "刷手机"
}
```

**响应**：

```json
{
  "success": true,
  "record_id": 1,
  "is_paid": 1,
  "today_count": 1,
  "newly_unlocked": [
    {
      "id": "T01",
      "name": "飞一样的感觉",
      "rarity": "普通",
      "category": "时长",
      "description": "快到仿佛没发生过",
      "condition": "单次排便时长 ≤ 30 秒",
      "hidden": false
    }
  ]
}
```

### 2. 获取所有记录

**GET** `/api/records`

**响应**：

```json
[
  {
    "id": 1,
    "start_time": "2025-04-13 09:30:00",
    "end_time": "2025-04-13 09:45:00",
    "duration": 900.0,
    "is_paid": 1,
    "location": "公司厕所",
    "status": "正常",
    "note": "刷手机"
  }
]
```

### 3. 删除记录

**DELETE** `/api/records/{record_id}`

**响应**：

```json
{
  "success": true,
  "message": "记录已删除"
}
```

### 4. 获取统计数据

**GET** `/api/stats`

**响应**：

```json
{
  "total_count": 10,
  "paid_count": 7,
  "paid_duration": 3600.0,
  "avg_duration": 450.0,
  "max_duration": 1800.0,
  "today_count": 2,
  "today_paid_duration": 900.0
}
```

### 5. 获取成就列表

**GET** `/api/achievements`

**响应**：

```json
{
  "all_achievements": [...],
  "unlocked_ids": ["T01", "F01"],
  "unlocked_count": 2,
  "total_count": 50,
  "progress_percent": 4.0
}
```

## 🏆 成就系统

成就分为以下几类：

- **T 系列** - 时长成就（单次排便时长相关）
- **F 系列** - 频次成就（排便次数、连续性相关）
- **P 系列** - 地点成就（排便地点相关）
- **W 系列** - 上班成就（工作时间相关）
- **M 系列** - 行为成就（备注/状态相关）
- **H 系列** - 隐藏彩蛋成就

稀有度等级：普通 < 稀有 < 史诗 < 传说 < 彩蛋

## 📱 打包为安卓 APP

1. 访问在线打包工具：https://webintoapp.com
2. 填写应用信息：
   - App Name：带薪拉屎助手
   - App URL：http://192.168.x.x:9527（你的局域网地址）
   - Package Name：com.paidpoop.assistant
3. 上传图标（512x512 规格）
4. 点击 "Generate APK" 生成安装包
5. 下载 APK 并安装到手机

**注意**：APP 需要电脑端服务运行，且手机与电脑在同一网络。

## 🔧 常见问题

### Q: 手机无法访问局域网地址？

A: 
1. 确认电脑和手机在同一 WiFi
2. 检查电脑防火墙是否关闭
3. 确认 9527 端口未被占用

### Q: 如何修改带薪时间判定规则？

A: 编辑 [main.py:149-157](main.py#L149-L157) 中的 `_calc_is_paid()` 函数：

```python
def _calc_is_paid(start_time_str: str) -> int:
    dt = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
    # 修改这里的时间范围（默认 9:00-18:00）
    return 1 if 9 <= dt.hour < 18 else 0
```

### Q: 如何清空所有数据？

A: 删除 `poop.db` 文件，重启服务即可。

### Q: 如何添加新成就？

A: 编辑 [achievements.py](废弃文件/achievements.py)：

1. 在 `ACHIEVEMENTS` 列表中添加成就定义
2. 在 `check_achievements()` 函数中添加解锁逻辑

## 📝 技术栈

- **后端框架**：FastAPI
- **数据库**：SQLite3
- **模板引擎**：Jinja2
- **运行环境**：Python 3.8+
- **Web 服务器**：Uvicorn

## 📄 许可证

本项目仅供学习交流使用。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**祝你带薪拉屎愉快！** 💩✨
