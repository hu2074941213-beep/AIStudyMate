"""
AI StudyMate 后端入口文件。

作用：
1. 创建 FastAPI 应用实例。
2. 提供健康检查、数据库检查、用户认证和 Dashboard 接口。
"""

import math
import os
import time
from datetime import date, datetime, timedelta
from threading import Lock
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ai_service import (
    AIAuthenticationError,
    AIAdviceFormatError,
    AIConfigurationError,
    AINetworkError,
    AIPlanFormatError,
    AIRateLimitError,
    AIResponseError,
    AITimeoutError,
    ask_deepseek,
    generate_learning_advice,
    generate_study_plan,
)
from auth import create_access_token, get_current_user, hash_password, verify_password
from database import check_database_connection, get_db
from models import Task, User
from schemas import (
    DashboardStatsResponse,
    DashboardSummaryResponse,
    AITestRequest,
    AITestResponse,
    LoginRequest,
    LoginResponse,
    LearningAdviceRequest,
    LearningAdviceResponse,
    LearningPlanRequest,
    LearningPlanResponse,
    RegisterRequest,
    RegisterResponse,
    SaveLearningPlanRequest,
    SaveLearningPlanResponse,
    TaskCreateRequest,
    TaskResponse,
    TaskStatusUpdateRequest,
    TaskUpdateRequest,
    UserResponse,
)


# 创建 FastAPI 应用，title、description 和 version 会显示在 Swagger 文档中。
app = FastAPI(
    title="AI StudyMate API",
    description="AI StudyMate 智能学习计划助手的后端接口。",
    version="0.1.0",
)

# 开发阶段允许 Day 4 的静态前端服务器访问后端。
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

ADVICE_COOLDOWN_SECONDS = int(os.getenv("AI_ADVICE_COOLDOWN_SECONDS", "15"))
advice_last_request: dict[int, float] = {}
advice_cooldown_lock = Lock()


@app.get("/", summary="项目启动检查")
def read_root() -> dict[str, str]:
    """访问根路径时，返回后端已经启动成功的信息。"""
    return {"message": "AI StudyMate 后端启动成功"}


@app.get("/api/hello", summary="接口测试")
def say_hello() -> dict[str, str]:
    """返回一个简单的 JSON，用来确认 API 路由工作正常。"""
    return {
        "message": "Hello from AI StudyMate API",
        "status": "ok",
    }


@app.get("/api/db-test", summary="数据库连接测试")
def test_database() -> dict[str, str]:
    """连接 SQL Server 并返回当前服务器和数据库名称。"""
    try:
        database_info = check_database_connection()
    except Exception as error:
        # 不向前端返回底层驱动和连接细节。
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="数据库连接失败，请检查 SQL Server 服务和后端配置",
        ) from error

    return {
        "status": "ok",
        "message": "数据库连接成功",
        "server": database_info["server"],
        "database": database_info["database"],
    }


@app.post(
    "/api/auth/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
def register_user(
    request: RegisterRequest,
    db: Session = Depends(get_db),
) -> RegisterResponse:
    """检查用户名，哈希密码，然后把新用户写入数据库。"""
    existing_user = db.scalar(
        select(User).where(User.Username == request.username)
    )
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    new_user = User(
        Username=request.username,
        PasswordHash=hash_password(request.password),
    )
    db.add(new_user)

    try:
        db.commit()
    except IntegrityError as error:
        # 数据库唯一约束可以防止并发注册产生重复用户名。
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        ) from error

    db.refresh(new_user)
    return RegisterResponse(message="注册成功", user=new_user)


@app.post(
    "/api/auth/login",
    response_model=LoginResponse,
    summary="用户登录",
)
def login_user(
    request: LoginRequest,
    db: Session = Depends(get_db),
) -> LoginResponse:
    """验证用户名和密码，成功后签发 JWT。"""
    user = db.scalar(select(User).where(User.Username == request.username))

    if user is None or not verify_password(request.password, user.PasswordHash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    access_token = create_access_token(user)
    return LoginResponse(
        message="登录成功",
        access_token=access_token,
        token_type="bearer",
        user=user,
    )


@app.get(
    "/api/auth/me",
    response_model=UserResponse,
    summary="获取当前登录用户",
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """验证 JWT 后返回当前登录用户的公开信息。"""
    return current_user


@app.get(
    "/api/dashboard/summary",
    response_model=DashboardSummaryResponse,
    summary="获取 Dashboard 汇总数据",
)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """读取当前用户今天的任务，并计算完成情况。"""
    today = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    tasks = db.scalars(
        select(Task)
        .where(
            Task.UserId == current_user.UserId,
            Task.TaskDate == today,
        )
        .order_by(Task.CreatedAt)
    ).all()

    completed = sum(1 for task in tasks if task.Status.lower() == "completed")
    total = len(tasks)

    return DashboardSummaryResponse(
        date=today,
        stats=DashboardStatsResponse(
            total=total,
            completed=completed,
            pending=total - completed,
        ),
        tasks=tasks,
    )


@app.get(
    "/api/tasks",
    response_model=list[TaskResponse],
    summary="获取当前用户的学习任务",
)
def get_tasks(
    task_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Task]:
    """只查询当前登录用户自己的任务。"""
    query = select(Task).where(Task.UserId == current_user.UserId)

    if task_date is not None:
        query = query.where(Task.TaskDate == task_date)

    return list(
        db.scalars(
            query.order_by(Task.TaskDate, Task.CreatedAt)
        ).all()
    )


@app.post(
    "/api/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建学习任务",
)
def create_task(
    request: TaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Task:
    """把新任务写入数据库，并自动关联当前用户。"""
    task = Task(
        UserId=current_user.UserId,
        TaskName=request.TaskName,
        Description=request.Description,
        TaskDate=request.TaskDate,
        Status=request.Status,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.put(
    "/api/tasks/{task_id}",
    response_model=TaskResponse,
    summary="修改学习任务",
)
def update_task(
    task_id: int,
    request: TaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Task:
    """只允许修改属于当前用户的任务。"""
    task = db.scalar(
        select(Task).where(
            Task.TaskId == task_id,
            Task.UserId == current_user.UserId,
        )
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在",
        )

    task.TaskName = request.TaskName
    task.Description = request.Description
    task.TaskDate = request.TaskDate
    task.Status = request.Status
    db.commit()
    db.refresh(task)
    return task


@app.patch(
    "/api/tasks/{task_id}/status",
    response_model=TaskResponse,
    summary="标记任务完成或取消完成",
)
def update_task_status(
    task_id: int,
    request: TaskStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Task:
    """只更新任务状态，并验证任务属于当前用户。"""
    task = db.scalar(
        select(Task).where(
            Task.TaskId == task_id,
            Task.UserId == current_user.UserId,
        )
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在",
        )

    task.Status = request.Status
    db.commit()
    db.refresh(task)
    return task


@app.delete(
    "/api/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除学习任务",
)
def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """只允许删除属于当前用户的任务。"""
    task = db.scalar(
        select(Task).where(
            Task.TaskId == task_id,
            Task.UserId == current_user.UserId,
        )
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在",
        )

    db.delete(task)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/api/ai/test",
    response_model=AITestResponse,
    summary="DeepSeek API 测试",
)
def test_ai_service(
    request: AITestRequest,
    current_user: User = Depends(get_current_user),
) -> AITestResponse:
    """接收一个问题，调用 DeepSeek 并返回模型回答。"""
    try:
        result = ask_deepseek(request.Prompt)
    except AIConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except AIAuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error
    except AITimeoutError as error:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(error),
        ) from error
    except AIRateLimitError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(error),
        ) from error
    except (AINetworkError, AIResponseError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error

    return AITestResponse(
        Prompt=request.Prompt,
        Answer=result["answer"],
        Model=result["model"],
    )


@app.post(
    "/api/ai/plan",
    response_model=LearningPlanResponse,
    summary="生成 AI 学习计划",
)
def create_ai_learning_plan(
    request: LearningPlanRequest,
    current_user: User = Depends(get_current_user),
) -> LearningPlanResponse:
    """根据用户输入调用 DeepSeek 生成学习计划，不写入数据库。"""
    try:
        return generate_study_plan(
            goal=request.goal,
            current_level=request.current_level,
            days=request.days,
            daily_minutes=request.daily_minutes,
        )
    except AIConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except AIAuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error
    except AITimeoutError as error:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(error),
        ) from error
    except AIRateLimitError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(error),
        ) from error
    except (AINetworkError, AIResponseError, AIPlanFormatError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error


@app.post(
    "/api/ai/plan/save",
    response_model=SaveLearningPlanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="保存 AI 学习计划到任务表",
)
def save_ai_learning_plan(
    request: SaveLearningPlanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SaveLearningPlanResponse:
    """把计划中的每日任务转换为当前用户的 Tasks 记录。"""
    duplicate_dates: list[str] = []
    new_tasks: list[Task] = []

    for plan_task in request.tasks:
        task_date = request.start_date + timedelta(days=plan_task.day - 1)
        existing_task_id = db.scalar(
            select(Task.TaskId).where(
                Task.UserId == current_user.UserId,
                Task.TaskDate == task_date,
                Task.TaskName == plan_task.task_name,
            )
        )
        if existing_task_id is not None:
            duplicate_dates.append(task_date.isoformat())

        new_tasks.append(
            Task(
                UserId=current_user.UserId,
                TaskName=plan_task.task_name,
                Description=plan_task.description,
                TaskDate=task_date,
                Status="pending",
            )
        )

    if duplicate_dates and not request.allow_duplicates:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "检测到相同日期和名称的任务："
                + "、".join(duplicate_dates)
                + "。请确认后再保存。"
            ),
        )

    db.add_all(new_tasks)
    try:
        db.commit()
    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="学习计划保存失败，请稍后重试",
        ) from error

    for task in new_tasks:
        db.refresh(task)

    end_date = request.start_date + timedelta(days=len(request.tasks) - 1)
    return SaveLearningPlanResponse(
        message=f"学习计划保存成功，共创建 {len(new_tasks)} 个任务",
        saved_count=len(new_tasks),
        start_date=request.start_date,
        end_date=end_date,
        tasks=new_tasks,
    )


@app.post(
    "/api/ai/advice",
    response_model=LearningAdviceResponse,
    summary="生成 AI 学习建议",
)
def create_ai_learning_advice(
    request: LearningAdviceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningAdviceResponse:
    """只读取当前用户的学习数据，并调用 DeepSeek 生成建议。"""
    now = time.monotonic()
    with advice_cooldown_lock:
        last_request = advice_last_request.get(current_user.UserId)
        if (
            last_request is not None
            and now - last_request < ADVICE_COOLDOWN_SECONDS
        ):
            remaining = max(
                1,
                math.ceil(ADVICE_COOLDOWN_SECONDS - (now - last_request)),
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"请求过于频繁，请等待 {remaining} 秒后再试",
            )
        advice_last_request[current_user.UserId] = now

    completed_count = db.scalar(
        select(func.count())
        .select_from(Task)
        .where(
            Task.UserId == current_user.UserId,
            Task.Status == "completed",
        )
    ) or 0
    pending_count = db.scalar(
        select(func.count())
        .select_from(Task)
        .where(
            Task.UserId == current_user.UserId,
            Task.Status == "pending",
        )
    ) or 0
    recent_tasks = db.scalars(
        select(Task)
        .where(Task.UserId == current_user.UserId)
        .order_by(Task.CreatedAt.desc())
        .limit(10)
    ).all()

    recent_task_data = [
        {
            "TaskDate": task.TaskDate.isoformat(),
            "TaskName": task.TaskName,
            "Status": task.Status,
        }
        for task in recent_tasks
    ]

    try:
        return generate_learning_advice(
            learning_situation=request.learning_situation,
            completed_count=completed_count,
            pending_count=pending_count,
            recent_tasks=recent_task_data,
            learning_goal="未设置",
        )
    except AIConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except AIAuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error
    except AITimeoutError as error:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(error),
        ) from error
    except AIRateLimitError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(error),
        ) from error
    except (
        AINetworkError,
        AIResponseError,
        AIAdviceFormatError,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error
