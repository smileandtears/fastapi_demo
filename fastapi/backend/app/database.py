import psycopg2

from .config import DB_CONFIG

# 建表 SQL（与 schema.sql 保持一致）
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(64) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def get_conn() -> psycopg2.extensions.connection:
    """获取数据库连接"""
    return psycopg2.connect(**DB_CONFIG)


def init_db() -> None:
    """启动时自动建表（前提是数据库已存在）"""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(CREATE_TABLE_SQL)
        conn.commit()
