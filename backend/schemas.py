"""
AI StudyMate 请求和响应数据模型。

作用：
1. 校验注册和登录参数。
2. 控制 API 返回的数据结构。
3. 避免把 PasswordHash 返回给前端。
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


USERNAME_PATTERN = r"^[A-Za-z0-9_]+$"
TaskStatus = Literal["pending", "completed"]


class RegisterRequest(BaseModel):
    """注册接口收到的 JSON 数据。"""

    username: str = Field(min_length=3, max_length=20, pattern=USERNAME_PATTERN)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    """登录接口收到的 JSON 数据。"""

    username: str = Field(min_length=3, max_length=20, pattern=USERNAME_PATTERN)
    password: str = Field(min_length=6, max_length=128)


class UserResponse(BaseModel):
    """可以安全返回给前端的用户信息。"""

    UserId: int
    Username: str
    CreatedAt: datetime

    model_config = ConfigDict(from_attributes=True)


class RegisterResponse(BaseModel):
    """注册成功后的响应。"""

    message: str
    user: UserResponse


class LoginResponse(BaseModel):
    """登录成功后的响应，包含 JWT。"""

    message: str
    access_token: str
    token_type: str
    user: UserResponse


class DashboardTaskResponse(BaseModel):
    """Dashboard 中显示的学习任务。"""

    TaskId: int
    TaskName: str
    Description: str | None
    TaskDate: date
    Status: str
    CreatedAt: datetime

    model_config = ConfigDict(from_attributes=True)


class DashboardStatsResponse(BaseModel):
    """今日任务统计。"""

    total: int
    completed: int
    pending: int


class DashboardSummaryResponse(BaseModel):
    """Dashboard 汇总数据。"""

    date: date
    stats: DashboardStatsResponse
    tasks: list[DashboardTaskResponse]


class TaskCreateRequest(BaseModel):
    """创建学习任务时收到的数据。"""

    TaskName: str = Field(min_length=1, max_length=100)
    Description: str | None = Field(default=None, max_length=2000)
    TaskDate: date
    Status: TaskStatus = "pending"

    @field_validator("TaskName")
    @classmethod
    def validate_task_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("任务名称不能为空")
        return value


class TaskUpdateRequest(TaskCreateRequest):
    """修改学习任务时收到的完整数据。"""


class TaskResponse(BaseModel):
    """任务接口返回的数据。"""

    TaskId: int
    UserId: int
    TaskName: str
    Description: str | None
    TaskDate: date
    Status: TaskStatus
    CreatedAt: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskStatusUpdateRequest(BaseModel):
    """完成任务或取消完成时提交的数据。"""

    Status: TaskStatus


class AITestRequest(BaseModel):
    """AI 测试接口收到的问题。"""

    Prompt: str = Field(min_length=1, max_length=2000)

    @field_validator("Prompt")
    @classmethod
    def validate_prompt(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Prompt 不能为空")
        return value


class AITestResponse(BaseModel):
    """AI 测试接口返回的数据。"""

    Prompt: str
    Answer: str
    Model: str


class LearningPlanRequest(BaseModel):
    """生成学习计划时收到的用户输入。"""

    goal: str = Field(min_length=2, max_length=500)
    current_level: str = Field(min_length=1, max_length=200)
    days: int = Field(ge=1, le=30)
    daily_minutes: int = Field(ge=15, le=720)

    @field_validator("goal", "current_level")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("内容不能为空")
        return value


class LearningPlanTask(BaseModel):
    """AI 返回的单日学习任务。"""

    day: int = Field(ge=1, le=30)
    task_name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=500)
    estimated_minutes: int = Field(ge=15, le=720)

    @field_validator("task_name", "description")
    @classmethod
    def validate_task_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("任务内容不能为空")
        return value


class LearningPlanResponse(BaseModel):
    """经过后端校验后的学习计划。"""

    plan_title: str = Field(min_length=1, max_length=100)
    goal: str = Field(min_length=1, max_length=500)
    tasks: list[LearningPlanTask] = Field(min_length=1, max_length=30)

    @field_validator("plan_title", "goal")
    @classmethod
    def validate_plan_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("学习计划内容不能为空")
        return value

    @model_validator(mode="after")
    def validate_days(self) -> "LearningPlanResponse":
        actual_days = [task.day for task in self.tasks]
        expected_days = list(range(1, len(self.tasks) + 1))
        if actual_days != expected_days:
            raise ValueError("任务天数必须从 1 开始连续排列")
        return self


class SaveLearningPlanRequest(LearningPlanResponse):
    """保存 AI 学习计划时收到的数据。"""

    start_date: date
    allow_duplicates: bool = False


class SaveLearningPlanResponse(BaseModel):
    """保存学习计划后的响应。"""

    message: str
    saved_count: int
    start_date: date
    end_date: date
    tasks: list[TaskResponse]


class LearningAdviceRequest(BaseModel):
    """生成学习建议时收到的用户学习情况。"""

    learning_situation: str = Field(min_length=5, max_length=2000)

    @field_validator("learning_situation")
    @classmethod
    def validate_situation(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("学习情况不能为空")
        return value


class LearningAdviceResponse(BaseModel):
    """经过校验的 AI 学习建议。"""

    summary: str = Field(min_length=1, max_length=500)
    problems: list[str] = Field(min_length=1, max_length=4)
    suggestions: list[str] = Field(min_length=3, max_length=3)
    encouragement: str = Field(min_length=1, max_length=300)

    @field_validator("summary", "encouragement")
    @classmethod
    def validate_long_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("文本不能为空")
        return value

    @field_validator("problems", "suggestions")
    @classmethod
    def validate_text_list(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            value = value.strip()
            if not value:
                raise ValueError("列表内容不能为空")
            if len(value) > 300:
                raise ValueError("单条建议不能超过 300 个字符")
            cleaned.append(value)
        return cleaned
