"""
AI StudyMate 建表脚本。

作用：
1. 根据 models.py 中的模型创建数据库表。
2. create_all 只创建不存在的表，不会删除已有表或数据。
"""

from database import engine
from models import Base


def create_tables() -> None:
    """在 AIStudyMateDB 中创建所有尚未存在的表。"""
    Base.metadata.create_all(bind=engine)
    print("数据库表创建完成，或者已经存在。")


if __name__ == "__main__":
    create_tables()
