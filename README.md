# AI StudyMate

AI StudyMate 是一个面向学习场景的 AI 全栈练习项目。用户可以注册登录、管理学习任务、完成任务打卡，并使用 DeepSeek 生成结构化学习计划和基于个人学习数据的建议。

项目采用前后端分离结构：

- 前端：原生 HTML、CSS、JavaScript
- 后端：FastAPI
- 数据库：SQL Server
- ORM：SQLAlchemy
- AI：DeepSeek Chat Completions API
- 身份验证：JWT

> 本项目是实习作品集项目，目标是把注册登录、任务管理、数据库持久化和 AI 接入串成一条可运行的完整链路。

## 核心功能

- 用户注册和登录
- Argon2 密码哈希
- JWT 登录认证
- 获取当前登录用户
- 学习任务新增、查询、修改和删除
- 按日期查询学习任务
- 任务完成打卡和取消完成
- Dashboard 今日任务统计
- DeepSeek AI 学习计划生成
- 校验 AI 返回的 JSON 和任务结构
- 将 AI 计划转换成数据库任务
- 防止重复保存同一批计划，支持二次确认
- 基于当前用户任务数据的 AI 学习建议
- 桌面端和手机端响应式页面

## 技术栈

| 层级 | 技术 |
|---|---|
| 前端 | HTML5、CSS3、原生 JavaScript、Fetch API |
| 后端 | Python 3.13、FastAPI、Uvicorn |
| 数据库 | SQL Server、SQLAlchemy 2.0、pyodbc |
| 认证 | PyJWT、Argon2 |
| AI | DeepSeek Chat Completions API、requests |
| 配置 | python-dotenv |

## 整体架构

```text
浏览器
  |
  | HTTP / JSON / JWT
  v
FastAPI
  |
  +--> SQLAlchemy --> pyodbc --> SQL Server
  |
  +--> requests --> DeepSeek API
```

## 项目目录

```text
AIStudyMate/
├── backend/
│   ├── .env.example
│   ├── .gitignore
│   ├── ai_service.py
│   ├── auth.py
│   ├── create_tables.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── requirements.txt
│   └── schemas.py
├── frontend/
│   ├── ai-advice.html
│   ├── ai-plan.html
│   ├── dashboard.html
│   ├── index.html
│   ├── register.html
│   ├── tasks.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── ai-advice.js
│       ├── ai-plan.js
│       ├── dashboard.js
│       ├── login.js
│       ├── register.js
│       └── tasks.js
├── docs/
│   ├── interview-prep.md
│   └── screenshots/
├── .gitignore
└── README.md
```

## 数据库设计

### Users

| 字段 | 类型 | 说明 |
|---|---|---|
| UserId | int | 主键，自增 |
| Username | varchar(50) | 用户名，唯一 |
| PasswordHash | varchar(255) | Argon2 密码哈希 |
| CreatedAt | datetime | 创建时间 |

### Tasks

| 字段 | 类型 | 说明 |
|---|---|---|
| TaskId | int | 主键，自增 |
| UserId | int | 外键，关联 Users.UserId |
| TaskName | varchar(100) | 任务名称 |
| Description | text | 任务说明 |
| TaskDate | date | 任务日期 |
| Status | varchar(20) | `pending` 或 `completed` |
| CreatedAt | datetime | 创建时间 |

关系：

```text
Users 1 ----- N Tasks
```

## 环境配置

### 1. 创建数据库

在 SSMS 或 `sqlcmd` 中执行：

```sql
IF DB_ID(N'AIStudyMateDB') IS NULL
    CREATE DATABASE AIStudyMateDB;
```

### 2. 配置 `.env`

复制 `backend/.env.example` 为 `backend/.env`，再填写本机配置。

项目使用 Windows 身份验证连接本机 SQL Server：

```text
DATABASE_URL=mssql+pyodbc://@127.0.0.1/AIStudyMateDB?driver=SQL+Server+Native+Client+11.0&trusted_connection=yes&TrustServerCertificate=yes
```

JWT 和 DeepSeek 配置：

```text
JWT_SECRET_KEY=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60

DEEPSEEK_API_KEY=replace-with-your-deepseek-api-key
DEEPSEEK_API_URL=https://api.deepseek.com/chat/completions
DEEPSEEK_MODEL=deepseek-flash
DEEPSEEK_TIMEOUT_SECONDS=60
DEEPSEEK_MAX_TOKENS=300
AI_ADVICE_COOLDOWN_SECONDS=15
```

不要提交真实 `.env`。项目根目录和 `backend/.gitignore` 都会忽略 `.env`。

## 启动项目

### 后端

```powershell
cd F:\chatgpt\proincodex\AIStudyMate\backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe create_tables.py
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

后端地址：

```text
http://127.0.0.1:8000
http://127.0.0.1:8000/docs
```

### 前端

```powershell
cd F:\chatgpt\proincodex\AIStudyMate\frontend
python -m http.server 5500
```

前端地址：

```text
http://127.0.0.1:5500/index.html
```

不要直接用 `file://` 打开前端页面。前端需要通过 HTTP 服务器运行，否则浏览器会阻止对 `127.0.0.1:8000` 的跨域请求。

## API 接口

| 方法 | 路径 | 说明 | 是否 JWT |
|---|---|---|---|
| GET | `/` | 后端启动检查 | 否 |
| GET | `/api/db-test` | 数据库连接检查 | 否 |
| POST | `/api/auth/register` | 用户注册 | 否 |
| POST | `/api/auth/login` | 用户登录 | 否 |
| GET | `/api/auth/me` | 当前用户信息 | 是 |
| GET | `/api/dashboard/summary` | Dashboard 今日任务统计 | 是 |
| GET | `/api/tasks` | 查询任务，可用 `task_date` 筛选 | 是 |
| POST | `/api/tasks` | 创建任务 | 是 |
| PUT | `/api/tasks/{task_id}` | 修改任务 | 是 |
| PATCH | `/api/tasks/{task_id}/status` | 标记完成或取消完成 | 是 |
| DELETE | `/api/tasks/{task_id}` | 删除任务 | 是 |
| POST | `/api/ai/test` | DeepSeek 简单问答测试 | 是 |
| POST | `/api/ai/plan` | 生成结构化学习计划 | 是 |
| POST | `/api/ai/plan/save` | 保存学习计划为任务 | 是 |
| POST | `/api/ai/advice` | 根据当前用户学习数据生成建议 | 是 |

受保护接口使用：

```http
Authorization: Bearer <JWT>
```

## DeepSeek AI 接入

后端 `ai_service.py` 负责调用：

```text
POST https://api.deepseek.com/chat/completions
```

AI 计划和建议使用 `response_format={"type": "json_object"}` 要求模型返回 JSON，但仍会通过 Pydantic 检查字段、长度、数量、连续天数和时间限制。

API Key 只保存在后端 `.env`，前端永远不会直接访问 DeepSeek。

## 页面截图

### 登录页

![登录页](docs/screenshots/login.png)

### Dashboard

![Dashboard](docs/screenshots/dashboard.png)

### 学习任务

![学习任务](docs/screenshots/tasks.png)

### AI 学习计划

![AI 学习计划](docs/screenshots/ai-plan.png)

### AI 学习建议

![AI 学习建议](docs/screenshots/ai-advice.png)

### 手机端 Dashboard

![手机端 Dashboard](docs/screenshots/dashboard-mobile.png)

截图目录：`docs/screenshots/`

## 测试情况

项目已完成以下真实测试：

- 注册成功和重复用户名
- 登录成功和错误密码
- 无 JWT、无效 JWT 和过期 JWT
- 任务新增、查询、修改、删除
- 任务完成和取消完成
- 按日期查询任务
- Dashboard 统计
- AI 学习计划真实调用
- AI 计划保存和重复保存拦截
- AI 学习建议真实调用和建议冷却
- SQL Server 直接数据查询
- 用户任务数据隔离
- 六个前端页面桌面和手机布局冒烟测试
- 数据库一致性检查
- 前端和后端源码密钥泄露扫描

## 已知限制

- JWT 目前保存在 `localStorage`，正式生产建议改为 HttpOnly Cookie。
- AI 建议冷却保存在进程内存，重启后重置，不适合多进程部署。
- AI 测试和 AI 计划接口尚未统一增加用户级请求冷却。
- 当前使用 `create_all()` 建表，后续迭代建议接入 Alembic。
- 尚未实现密码重置、任务分页、独立学习计划表和管理员功能。

## GitHub 上传

如果还没有 GitHub 仓库，先在 GitHub 创建空仓库，然后执行：

```powershell
cd F:\chatgpt\proincodex\AIStudyMate
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git branch -M main
git push -u origin main
```

推送前确认：

```powershell
git status
```

不要把 `.env`、API Key、SQL Server 数据文件或虚拟环境提交到 GitHub。

