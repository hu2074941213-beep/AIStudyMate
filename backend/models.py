"""
AI StudyMate 数据库模型文件。

作用：
1. 定义 Users 用户表。
2. 定义 Tasks 学习任务表。
3. 建立用户和任务之间的一对多关系。
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """所有数据库模型都继承这个基类。"""


class User(Base):
    """用户表。"""

    __tablename__ = "Users"

    UserId: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    Username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    PasswordHash: Mapped[str] = mapped_column(String(255), nullable=False)
    CreatedAt: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        nullable=False,
    )

    # 一个用户可以拥有多个学习任务。
    tasks: Mapped[list[Task]] = relationship(back_populates="user")


class Task(Base):
    """学习任务表。"""

    __tablename__ = "Tasks"

    TaskId: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # UserId 是外键，指向 Users.UserId。
    UserId: Mapped[int] = mapped_column(
        ForeignKey("Users.UserId"),
        nullable=False,
    )

    TaskName: Mapped[str] = mapped_column(String(100), nullable=False)
    Description: Mapped[str | None] = mapped_column(Text, nullable=True)
    TaskDate: Mapped[date] = mapped_column(Date, nullable=False)
    Status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )
    CreatedAt: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        nullable=False,
    )

    # 每个任务只属于一个用户。
    user: Mapped[User] = relationship(back_populates="tasks")
