"""
AI StudyMate 的 DeepSeek API 服务。

作用：
1. 调用 DeepSeek Chat Completions API。
2. 提供普通问答和 JSON 学习计划生成。
3. 处理网络、超时、认证和模型输出格式错误。
"""

import json
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv
from pydantic import ValidationError

from schemas import LearningAdviceResponse, LearningPlanResponse


load_dotenv(Path(__file__).with_name(".env"))

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
DEEPSEEK_API_URL = os.getenv(
    "DEEPSEEK_API_URL",
    "https://api.deepseek.com/chat/completions",
)
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")
DEEPSEEK_TIMEOUT_SECONDS = int(os.getenv("DEEPSEEK_TIMEOUT_SECONDS", "60"))
DEEPSEEK_MAX_TOKENS = int(os.getenv("DEEPSEEK_MAX_TOKENS", "300"))


class AIServiceError(Exception):
    """AI 服务异常基类。"""


class AIConfigurationError(AIServiceError):
    """API Key 或配置缺失。"""


class AITimeoutError(AIServiceError):
    """请求 DeepSeek 超时。"""


class AIAuthenticationError(AIServiceError):
    """DeepSeek API Key 无效。"""


class AINetworkError(AIServiceError):
    """无法连接 DeepSeek。"""


class AIRateLimitError(AIServiceError):
    """DeepSeek 请求频率受限。"""


class AIResponseError(AIServiceError):
    """DeepSeek 返回的数据格式不符合预期。"""


class AIPlanFormatError(AIServiceError):
    """模型返回的 JSON 不符合学习计划结构。"""


class AIAdviceFormatError(AIServiceError):
    """模型返回的 JSON 不符合学习建议结构。"""


def _request_deepseek(
    messages: list[dict[str, str]],
    max_tokens: int,
    response_format: dict[str, str] | None = None,
) -> dict[str, str]:
    """发送一次 DeepSeek 请求，并提取 assistant 文本。"""
    if not DEEPSEEK_API_KEY:
        raise AIConfigurationError("后端尚未配置 DEEPSEEK_API_KEY")

    request_body: dict = {
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
        "thinking": {"type": "disabled"},
        "stream": False,
    }
    if response_format is not None:
        request_body["response_format"] = response_format

    try:
        response = requests.post(
            DEEPSEEK_API_URL,
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json=request_body,
            timeout=(5, DEEPSEEK_TIMEOUT_SECONDS),
        )
    except requests.Timeout as error:
        raise AITimeoutError("DeepSeek 请求超时") from error
    except requests.RequestException as error:
        raise AINetworkError("无法连接 DeepSeek") from error

    if response.status_code in (401, 403):
        raise AIAuthenticationError("DeepSeek API Key 无效或没有权限")
    if response.status_code == 429:
        raise AIRateLimitError("DeepSeek 请求过于频繁")
    if response.status_code >= 400:
        raise AIResponseError(f"DeepSeek 返回错误状态：{response.status_code}")

    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        model = data.get("model", DEEPSEEK_MODEL)
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise AIResponseError("DeepSeek 返回格式不正确") from error

    if not isinstance(content, str) or not content.strip():
        raise AIResponseError("DeepSeek 没有返回有效内容")

    return {
        "content": content.strip(),
        "model": str(model),
    }


def ask_deepseek(prompt: str) -> dict[str, str]:
    """向 DeepSeek 发送一个简单问题，并返回回答内容。"""
    result = _request_deepseek(
        messages=[
            {
                "role": "system",
                "content": "你是 AI StudyMate 的学习助手。请用简洁、准确的中文回答。",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        max_tokens=DEEPSEEK_MAX_TOKENS,
    )
    return {
        "answer": result["content"],
        "model": result["model"],
    }


def parse_learning_plan_response(
    content: str,
    days: int,
    daily_minutes: int,
    goal: str,
) -> LearningPlanResponse:
    """解析并校验模型返回的学习计划 JSON。"""
    cleaned = content.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        raw_data = json.loads(cleaned)
    except json.JSONDecodeError as error:
        raise AIPlanFormatError("模型没有返回合法 JSON") from error

    if not isinstance(raw_data, dict):
        raise AIPlanFormatError("模型返回的 JSON 不是对象")

    # 学习目标以用户输入为准，避免模型自行改写目标。
    raw_data["goal"] = goal

    try:
        plan = LearningPlanResponse.model_validate(raw_data)
    except ValidationError as error:
        raise AIPlanFormatError("模型返回的学习计划字段不符合要求") from error

    if len(plan.tasks) != days:
        raise AIPlanFormatError(f"学习计划应该包含 {days} 天的任务")

    if any(task.estimated_minutes > daily_minutes for task in plan.tasks):
        raise AIPlanFormatError("部分任务的预计时间超过每日可用时间")

    return plan


def generate_study_plan(
    goal: str,
    current_level: str,
    days: int,
    daily_minutes: int,
) -> LearningPlanResponse:
    """调用 DeepSeek 生成并校验学习计划。"""
    system_prompt = """
你是一名严谨的学习规划师。你必须只返回一个合法 JSON 对象，不要返回 Markdown、
代码块、解释文字或 JSON 之外的任何内容。
""".strip()

    user_prompt = f"""
请根据下面的信息制定学习计划：

- 学习目标：{goal}
- 当前基础水平：{current_level}
- 计划学习天数：{days} 天
- 每天可学习时间：{daily_minutes} 分钟

必须返回以下 JSON 结构：
{{
  "plan_title": "学习计划标题",
  "goal": "学习目标",
  "tasks": [
    {{
      "day": 1,
      "task_name": "任务名称",
      "description": "任务描述",
      "estimated_minutes": 60
    }}
  ]
}}

约束：
1. tasks 必须正好包含 {days} 项。
2. day 必须从 1 开始连续递增，不能重复或缺失。
3. task_name 必须简洁明确，不超过 100 个字符。
4. description 必须具体可执行，不超过 500 个字符。
5. estimated_minutes 必须不少于 15，且不能超过 {daily_minutes}。
6. 所有内容使用中文。
""".strip()

    result = _request_deepseek(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=min(4096, max(1200, days * 180)),
        response_format={"type": "json_object"},
    )

    return parse_learning_plan_response(
        content=result["content"],
        days=days,
        daily_minutes=daily_minutes,
        goal=goal,
    )


def parse_learning_advice_response(content: str) -> LearningAdviceResponse:
    """解析并校验模型返回的学习建议 JSON。"""
    cleaned = content.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        raw_data = json.loads(cleaned)
    except json.JSONDecodeError as error:
        raise AIAdviceFormatError("模型没有返回合法 JSON") from error

    if not isinstance(raw_data, dict):
        raise AIAdviceFormatError("模型返回的 JSON 不是对象")

    try:
        return LearningAdviceResponse.model_validate(raw_data)
    except ValidationError as error:
        raise AIAdviceFormatError("模型返回的学习建议字段不符合要求") from error


def generate_learning_advice(
    learning_situation: str,
    completed_count: int,
    pending_count: int,
    recent_tasks: list[dict[str, str]],
    learning_goal: str,
) -> LearningAdviceResponse:
    """根据当前用户的学习数据生成结构化建议。"""
    recent_task_text = "\n".join(
        (
            f"- {task['TaskDate']} | {task['TaskName']} | "
            f"{'已完成' if task['Status'] == 'completed' else '未完成'}"
        )
        for task in recent_tasks
    ) or "- 暂无学习任务"

    system_prompt = """
你是一名谨慎、务实的学习教练。你必须只返回一个合法 JSON 对象，不要返回
Markdown、代码块或 JSON 之外的内容。不要进行人格评价、心理诊断或医疗建议。
""".strip()

    user_prompt = f"""
请根据以下学习数据生成建议：

- 学习目标：{learning_goal}
- 已完成任务数：{completed_count}
- 未完成任务数：{pending_count}
- 最近学习任务：
{recent_task_text}
- 用户补充的学习情况和困难：{learning_situation}

必须返回以下 JSON 结构：
{{
  "summary": "当前学习情况总结",
  "problems": ["可能存在的问题"],
  "suggestions": ["建议一", "建议二", "建议三"],
  "encouragement": "积极、适度的鼓励"
}}

约束：
1. problems 包含 1 到 4 条。
2. suggestions 必须正好包含 3 条，并且要具体可执行。
3. 每条内容不超过 300 个字符。
4. 所有内容使用中文，不编造未提供的数据。
""".strip()

    result = _request_deepseek(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=1000,
        response_format={"type": "json_object"},
    )
    return parse_learning_advice_response(result["content"])
