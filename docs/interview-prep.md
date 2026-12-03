# AI StudyMate 面试准备

## 1. 项目整体架构

AI StudyMate 是一个前后端分离的 AI 学习管理系统。

```text
原生 HTML/CSS/JavaScript
        |
        | Fetch API + JWT
        v
FastAPI
        |
        +--> SQLAlchemy --> SQL Server
        |
        +--> DeepSeek API
```

后端入口在 `backend/main.py`，数据库连接在 `database.py`，JWT 和密码哈希在 `auth.py`，数据库模型在 `models.py`，API 数据结构在 `schemas.py`，DeepSeek 调用在 `ai_service.py`。

## 2. 前端、后端和数据库如何交互

例如任务完成的完整流程：

```text
用户点击“标记完成”
→ tasks.js 使用 Fetch 发送 PATCH 请求
→ 请求头携带 Authorization: Bearer <JWT>
→ FastAPI 通过 get_current_user 验证 JWT
→ SQLAlchemy 按 TaskId 和 UserId 查询任务
→ 修改 Status 并 commit
→ 返回更新后的任务 JSON
→ 前端重新加载任务列表
```

前端不直接连接 SQL Server。数据库权限、业务校验和用户归属检查全部由后端处理。

## 3. DeepSeek API 如何接入

接入文件：`backend/ai_service.py`

调用地址：

```text
https://api.deepseek.com/chat/completions
```

请求包含：

- `model`
- `messages`
- `max_tokens`
- `temperature`
- `thinking`
- `response_format`

API Key 从后端 `.env` 读取，前端只调用自己的 FastAPI。

AI 计划和建议都要求 JSON 输出，并使用 Pydantic 做二次校验。不能因为模型声明返回 JSON 就直接信任。

## 4. JWT 身份验证实现

登录成功后，`auth.py` 生成 JWT：

```python
payload = {
    "sub": str(user.UserId),
    "username": user.Username,
    "iat": now,
    "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
}
```

验证流程：

1. `HTTPBearer` 读取 `Authorization`。
2. PyJWT 使用后端密钥验证签名。
3. 检查 `exp` 是否过期。
4. 从 `sub` 中取出用户 ID。
5. 查询数据库确认用户存在。
6. 返回当前用户对象。

前端将 JWT 存在 `localStorage`，每次请求通过 Bearer Token 发送。这是学习项目中常见做法，正式生产可考虑 HttpOnly Cookie。

## 5. SQLAlchemy 如何操作 SQL Server

连接字符串示例：

```text
mssql+pyodbc://@127.0.0.1/AIStudyMateDB?driver=SQL+Server+Native+Client+11.0&trusted_connection=yes&TrustServerCertificate=yes
```

主要组件：

- `create_engine()`：创建数据库引擎。
- `SessionLocal`：为每次请求创建独立会话。
- `get_db()`：FastAPI 依赖，请求结束后关闭会话。
- `select()`：构建查询。
- `db.add()`、`db.commit()`、`db.refresh()`：写入和刷新对象。
- `db.delete()`：删除任务。

用户隔离的关键条件：

```python
Task.UserId == current_user.UserId
```

## 6. AI 数据如何变成数据库任务

AI 返回的 JSON 不是数据库表。

保存计划时，后端将：

```text
task_name        → TaskName
description      → Description
day + start_date → TaskDate
当前 JWT 用户 ID  → UserId
固定 pending      → Status
```

日期计算公式：

```python
task_date = start_date + timedelta(days=day - 1)
```

保存使用事务，避免一批任务只写入一部分。重复保存前会检查同一用户、同日期、同名称任务，默认返回 `409`。

## 7. 开发中遇到的问题

### Windows 身份验证

SQL Server 使用 Windows 身份验证。某些隔离运行环境不是当前 Windows 用户，因此无法获得 SQL Server 凭证。解决方式是在当前 Windows 用户下启动后端。

### 前端 Fetch 跨域

直接双击 HTML 使用 `file://` 时，浏览器来源是 `null`，请求 `127.0.0.1:8000` 会被 CORS 拦截。项目改为通过 `http://127.0.0.1:5500` 提供前端页面。

### AI 返回不可信

模型可能返回非法 JSON、错误字段、非连续天数或超出每日时间的任务。后端使用 JSON 解析、Pydantic 和业务校验拒绝不合格结果。

### SQL Server 文件错误

开发过程中遇到过 SQL Server `823` 文件读取错误。通过备份恢复数据库、重建表并运行 `DBCC CHECKDB` 后恢复。

## 8. 适合初学者的项目介绍稿

“AI StudyMate 是一个学习任务管理项目。用户注册登录后，可以创建学习任务、标记完成和查看 Dashboard。前端使用原生 HTML、CSS 和 JavaScript，后端使用 FastAPI，数据通过 SQLAlchemy 保存到 SQL Server。登录使用 Argon2 密码哈希和 JWT。项目还接入了 DeepSeek：系统可以把学习目标转换成结构化每日任务，也可以根据当前用户的任务完成情况和学习困难生成建议。AI 返回的 JSON 会经过 Pydantic 和业务规则校验，不能直接信任模型输出。”

## 9. 可以重点展示的工程点

- 密码没有明文存储。
- JWT 有签名和有效期检查。
- 每个任务查询都带当前用户 ID。
- AI 返回内容有 JSON、字段和业务规则校验。
- AI Key 只保存在后端。
- Dashboard 统计来自真实数据库。
- AI 计划保存使用事务和重复检测。
- 桌面与手机页面都实际检查过。
- 测试覆盖注册、登录、CRUD、AI、数据库和用户隔离。
