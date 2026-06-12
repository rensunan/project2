"""
数据库层 - SQLAlchemy ORM
切换数据库只需改 DATABASE_URL：
  SQLite:      sqlite:///seckill.db
  PostgreSQL:  postgresql://postgres:123456@localhost:5432/seckill
"""
import os
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base

# ============================================================
# 一行切换数据库
# ============================================================
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:123456@localhost:5432/seckill"
)

engine = create_engine(DATABASE_URL, echo=False, pool_size=20, max_overflow=40)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

# ============================================================
# ORM 模型
# ============================================================
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(String(128), nullable=False, index=True)
    product_name = Column(String(64), default="秒杀商品")
    created_at = Column(DateTime)


def init_db():
    """建表（幂等）"""
    Base.metadata.create_all(engine)


def get_db():
    """获取数据库会话（调用方负责关闭）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---- 便捷函数 ----
def save_order(order_id: str, user_id: str) -> bool:
    """保存订单，返回是否成功"""
    db = SessionLocal()
    try:
        from datetime import datetime
        order = Order(
            order_id=order_id,
            user_id=user_id,
            created_at=datetime.now(),
        )
        db.add(order)
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()


def get_order_count() -> int:
    """查询订单总数"""
    db = SessionLocal()
    try:
        from sqlalchemy import func
        count = db.query(func.count(Order.id)).scalar()
        return count or 0
    finally:
        db.close()
