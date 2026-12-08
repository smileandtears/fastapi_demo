from contextlib import asynccontextmanager
from hashlib import sha256

import psycopg2
from fastapi import FastAPI, Path, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")

# PostgreSQL 数据库连接配置
DB_CONFIG = {
    "host": "192.168.239.128",
    "port": 5432,
    "dbname": "postgres",
    "user": "postgres",
    "password": "123456",
}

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


def hash_password(password: str) -> str:
    """对密码做 SHA-256 哈希，避免明文存储"""
    return sha256(password.encode("utf-8")).hexdigest()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时自动建表（前提是数据库已存在）
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(CREATE_TABLE_SQL)
            conn.commit()
    except psycopg2.Error as e:
        print(f"[警告] 初始化数据库失败: {e}")
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.post("/login", response_class=HTMLResponse)
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    hashed = hash_password(password)
    try:
        with get_conn() as conn, conn.cursor() as cur:
            # 查询用户是否已存在
            cur.execute(
                "SELECT id, password FROM users WHERE username = %s", (username,)
            )
            row = cur.fetchone()

            if row is None:
                # 用户不存在则自动注册并登录
                cur.execute(
                    "INSERT INTO users (username, password) VALUES (%s, %s)",
                    (username, hashed),
                )
                conn.commit()
                return templates.TemplateResponse(
                    request,
                    "result.html",
                    {"success": True, "message": f"注册成功，欢迎你，{username}！"},
                )

            if row[1] == hashed:
                return templates.TemplateResponse(
                    request,
                    "result.html",
                    {"success": True, "message": f"登录成功，欢迎回来，{username}！"},
                )
            return templates.TemplateResponse(
                request,
                "result.html",
                {"success": False, "message": "密码错误，请重新输入。"},
            )
    except psycopg2.Error as e:
        return templates.TemplateResponse(
            request,
            "result.html",
            {"success": False, "message": f"数据库操作失败：{e}"},
        )


@app.get("/items/{item_id}")
async def read_item(item_id: int=Path(...,gt=0,lt=100), q: str = 'test',description="这是一个查询参数,取值范围为0-100"):
    return {"item_id": item_id, "answer": f"这是第{item_id}个请求","q": q}

@app.get("/items/item_list")
async def get_item_list(skip: int, limit: int = 10):
    return {"skip": skip, "limit": limit}