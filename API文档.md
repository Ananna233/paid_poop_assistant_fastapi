# 带薪拉屎助手 - API 接口文档

## 基础信息

- **Base URL**: `http://127.0.0.1:9527`
- **API 版本**: v1.0.0
- **数据格式**: JSON
- **字符编码**: UTF-8

## 接口概览

| 接口名称 | 方法 | 路径 | 说明 |
|---------|------|------|------|
| 保存排便记录 | POST | `/api/records` | 创建新的排便记录，自动判定带薪，触发成就检测 |
| 获取所有记录 | GET | `/api/records` | 获取所有排便记录（倒序） |
| 删除记录 | DELETE | `/api/records/{record_id}` | 删除指定 ID 的记录 |
| 获取统计数据 | GET | `/api/stats` | 获取全局统计数据 |
| 获取成就列表 | GET | `/api/achievements` | 获取所有成就及解锁状态 |
| 首页 | GET | `/` | 渲染核心打卡页面 |
| 历史记录页 | GET | `/history` | 渲染历史记录页面 |
| 成就页面 | GET | `/achievements` | 渲染成就列表页面 |

---

## 1. 保存排便记录

创建一条新的排便记录，系统会自动判定是否带薪（基于开始时间 9:00-18:00），并触发成就解锁检测。

### 请求

**POST** `/api/records`

**Content-Type**: `application/json`

**请求体参数**：

| 参数名 | 类型 | 必填 | 说明 | 示例 |
|--------|------|------|------|------|
| start_time | string | 是 | 排便开始时间，格式：YYYY-MM-DD HH:MM:SS | "2025-04-13 09:30:00" |
| end_time | string | 是 | 排便结束时间，格式：YYYY-MM-DD HH:MM:SS | "2025-04-13 09:45:00" |
| duration | number | 是 | 排便时长（秒），必须 > 0 | 900.0 |
| location | string | 否 | 排便地点，默认"公司厕所" | "公司厕所" |
| status | string | 否 | 排便状态：顺畅/正常/艰难，默认"正常" | "正常" |
| note | string | 否 | 备注：无/刷手机/思考人生/无手机/唱歌/意外之喜，默认"无" | "刷手机" |

**请求示例**：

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

### 响应

**成功响应** (200 OK)：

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

**响应字段说明**：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| success | boolean | 是否成功 |
| record_id | integer | 新记录的数据库 ID |
| is_paid | integer | 是否带薪（1=带薪，0=非带薪） |
| today_count | integer | 今日累计次数（含本次） |
| newly_unlocked | array | 本次新解锁的成就列表（不含隐藏成就） |

**错误响应** (422 Unprocessable Entity)：

```json
{
  "detail": [
    {
      "loc": ["body", "duration"],
      "msg": "ensure this value is greater than 0",
      "type": "value_error.number.not_gt"
    }
  ]
}
```

---

## 2. 获取所有记录

获取所有排便记录，按开始时间倒序排列（最新的在前）。

### 请求

**GET** `/api/records`

无需参数。

### 响应

**成功响应** (200 OK)：

```json
[
  {
    "id": 2,
    "start_time": "2025-04-13 14:20:00",
    "end_time": "2025-04-13 14:35:00",
    "duration": 900.0,
    "is_paid": 1,
    "location": "公司厕所",
    "status": "顺畅",
    "note": "思考人生"
  },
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

**响应字段说明**：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | integer | 记录唯一 ID |
| start_time | string | 开始时间 |
| end_time | string | 结束时间 |
| duration | number | 时长（秒） |
| is_paid | integer | 是否带薪（1=带薪，0=非带薪） |
| location | string | 地点 |
| status | string | 状态 |
| note | string | 备注 |

---

## 3. 删除记录

删除指定 ID 的排便记录。

### 请求

**DELETE** `/api/records/{record_id}`

**路径参数**：

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| record_id | integer | 是 | 记录的数据库 ID |

**示例**：`DELETE /api/records/1`

### 响应

**成功响应** (200 OK)：

```json
{
  "success": true,
  "message": "记录已删除"
}
```

**错误响应** (404 Not Found)：

```json
{
  "detail": "记录不存在"
}
```

---

## 4. 获取统计数据

获取全局统计数据，包括总次数、带薪次数、时长等。

### 请求

**GET** `/api/stats`

无需参数。

### 响应

**成功响应** (200 OK)：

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

**响应字段说明**：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| total_count | integer | 总排便次数 |
| paid_count | integer | 带薪次数 |
| paid_duration | number | 带薪总时长（秒） |
| avg_duration | number | 平均单次时长（秒） |
| max_duration | number | 历史最长单次时长（秒） |
| today_count | integer | 今日次数 |
| today_paid_duration | number | 今日带薪时长（秒） |

---

## 5. 获取成就列表

获取所有成就定义及当前解锁状态。

### 请求

**GET** `/api/achievements`

无需参数。

### 响应

**成功响应** (200 OK)：

```json
{
  "all_achievements": [
    {
      "id": "T01",
      "name": "飞一样的感觉",
      "rarity": "普通",
      "category": "时长",
      "description": "快到仿佛没发生过",
      "condition": "单次排便时长 ≤ 30 秒",
      "hidden": false
    },
    {
      "id": "T02",
      "name": "闪电出舱",
      "rarity": "稀有",
      "category": "时长",
      "description": "速度型肠道选手",
      "condition": "单次排便时长 ≤ 20 秒",
      "hidden": false
    }
  ],
  "unlocked_ids": ["T01"],
  "unlocked_count": 1,
  "total_count": 50,
  "progress_percent": 2.0
}
```

**响应字段说明**：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| all_achievements | array | 所有成就定义列表 |
| unlocked_ids | array | 已解锁的成就 ID 列表 |
| unlocked_count | integer | 已解锁成就数量 |
| total_count | integer | 总成就数量 |
| progress_percent | number | 解锁进度百分比 |

**成就对象字段**：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | string | 成就唯一 ID（如 T01、F01） |
| name | string | 成就名称 |
| rarity | string | 稀有度：普通/稀有/史诗/传说/彩蛋 |
| category | string | 分类：时长/频次/地点/上班/行为/隐藏 |
| description | string | 成就描述 |
| condition | string | 解锁条件说明 |
| hidden | boolean | 是否为隐藏彩蛋成就 |

---

## 6. 页面路由

### 6.1 首页（核心打卡页面）

**GET** `/`

返回 HTML 页面，包含计时器、表单、今日统计等功能。

### 6.2 历史记录页面

**GET** `/history`

返回 HTML 页面，展示所有排便记录及统计数据。

### 6.3 成就列表页面

**GET** `/achievements`

返回 HTML 页面，展示所有成就及解锁进度。

---

## 错误码说明

| HTTP 状态码 | 说明 |
|------------|------|
| 200 | 请求成功 |
| 404 | 资源不存在 |
| 422 | 请求参数验证失败 |
| 500 | 服务器内部错误 |

---

## 带薪判定规则

系统根据排便**开始时间**自动判定是否带薪：

- **带薪**：开始时间在 09:00（含）~ 18:00（不含）之间
- **非带薪**：其他时间段

可在 `main.py` 的 `_calc_is_paid()` 函数中修改判定规则。

---

## 成就系统说明

### 成就分类

- **T 系列**：时长成就（单次排便时长相关）
- **F 系列**：频次成就（排便次数、连续性相关）
- **P 系列**：地点成就（排便地点相关）
- **W 系列**：上班成就（工作时间相关）
- **M 系列**：行为成就（备注/状态相关）
- **H 系列**：隐藏彩蛋成就（解锁后不弹窗提示）

### 稀有度等级

普通 < 稀有 < 史诗 < 传说 < 彩蛋

### 解锁机制

每次保存排便记录后，系统会自动检测所有成就的解锁条件，若满足则：

1. 将成就 ID 写入 `unlocked_achievements` 表
2. 返回新解锁的成就列表（不含 `hidden=True` 的彩蛋成就）
3. 前端弹窗展示新解锁的成就

---

## 数据库结构

### records 表（排便记录）

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INTEGER | 主键，自增 |
| start_time | TEXT | 开始时间 |
| end_time | TEXT | 结束时间 |
| duration | REAL | 时长（秒） |
| is_paid | INTEGER | 是否带薪（1/0） |
| location | TEXT | 地点 |
| status | TEXT | 状态 |
| note | TEXT | 备注 |

### unlocked_achievements 表（已解锁成就）

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INTEGER | 主键，自增 |
| achievement_id | TEXT | 成就 ID（唯一） |
| unlock_time | TEXT | 解锁时间 |

---

## 在线 API 文档

启动服务后，可访问以下地址查看交互式 API 文档：

- **Swagger UI**：http://127.0.0.1:9527/docs
- **ReDoc**：http://127.0.0.1:9527/redoc

---

## 示例：使用 curl 调用 API

### 保存记录

```bash
curl -X POST "http://127.0.0.1:9527/api/records" \
  -H "Content-Type: application/json" \
  -d '{
    "start_time": "2025-04-13 09:30:00",
    "end_time": "2025-04-13 09:45:00",
    "duration": 900.0,
    "location": "公司厕所",
    "status": "正常",
    "note": "刷手机"
  }'
```

### 获取所有记录

```bash
curl -X GET "http://127.0.0.1:9527/api/records"
```

### 删除记录

```bash
curl -X DELETE "http://127.0.0.1:9527/api/records/1"
```

### 获取统计数据

```bash
curl -X GET "http://127.0.0.1:9527/api/stats"
```

### 获取成就列表

```bash
curl -X GET "http://127.0.0.1:9527/api/achievements"
```

---

**文档版本**：v1.0.0  
**最后更新**：2026-04-13
