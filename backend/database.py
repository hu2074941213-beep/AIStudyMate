"""
AI StudyMate 数据库连接文件。

作用：
1. 从 .env 读取数据库连接地址。
2. 创建 SQLAlchemy 数据库引擎。
3. 提供数据库连接检查函数。
"""

import os
from collections.abc import Generator
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


# 指定 .env 文件的位置，避免受启动命令所在目录影响。
ENV_FILE = Path(__file__).with_name(".env")
load_dotenv(ENV_FILE)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("没有找到 DATABASE_URL，请检查 backend/.env 文件")


# create_engine 负责管理数据库连接。
# pool_pre_ping=True 会在使用连接前先检查连接是否仍然有效。
engine: Engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# 每个请求使用独立的数据库会话，结束后自动关闭。
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """为 FastAPI 接口提供数据库会话。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> dict[str, str]:
    """执行一条只读查询，确认数据库可以正常连接。"""
    with engine.connect() as connection:
        result = connection.execute(
            text(
                """
                SELECT
                    @@SERVERNAME AS server_name,
                    DB_NAME() AS database_name
                """
            )
        ).mappings().one()

    return {
        "server": result["server_name"],
        "database": result["database_name"],
    }
