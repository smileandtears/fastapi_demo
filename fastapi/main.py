import hmac
from contextlib import asynccontextmanager
from hashlib import sha256

import psycopg2
from fastapi import FastAPI, Path, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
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


# 会话签名密钥：用于对 Cookie 做 HMAC 签名，防止伪造（生产环境请改为环境变量）
SECRET_KEY = b"please-change-me-to-a-random-secret"
SESSION_COOKIE = "session"


def sign_cookie(username: str) -> str:
    """生成签名后的会话值：用户名.签名"""
    sig = hmac.new(SECRET_KEY, username.encode("utf-8"), sha256).hexdigest()
    return f"{username}.{sig}"


def verify_cookie(value: str) -> str | None:
    """校验会话签名，通过则返回用户名，否则返回 None"""
    try:
        username, sig = value.rsplit(".", 1)
    except ValueError:
        return None
    expected = hmac.new(SECRET_KEY, username.encode("utf-8"), sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return None
    return username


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
                resp = RedirectResponse(url="/home", status_code=303)
                resp.set_cookie(SESSION_COOKIE, sign_cookie(username), httponly=True)
                return resp

            if row[1] == hashed:
                resp = RedirectResponse(url="/home", status_code=303)
                resp.set_cookie(SESSION_COOKIE, sign_cookie(username), httponly=True)
                return resp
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


@app.get("/home", response_class=HTMLResponse)
async def home(request: Request):
    """登录后的个人主页"""
    username = verify_cookie(request.cookies.get(SESSION_COOKIE, ""))
    if username is None:
        return RedirectResponse(url="/", status_code=303)

    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, created_at FROM users WHERE username = %s",
                (username,),
            )
            row = cur.fetchone()
    except psycopg2.Error as e:
        return templates.TemplateResponse(
            request,
            "result.html",
            {"success": False, "message": f"数据库操作失败：{e}"},
        )

    if row is None:
        return RedirectResponse(url="/", status_code=303)

    user = {"id": row[0], "username": row[1], "created_at": row[2]}
    return templates.TemplateResponse(
        request,
        "home.html",
        {"request": request, "user": user},
    )


@app.post("/logout")
async def logout():
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie(SESSION_COOKIE)
    return resp


@app.get("/items/{item_id}")
async def read_item(item_id: int=Path(...,gt=0,lt=100), q: str = 'test',description="这是一个查询参数,取值范围为0-100"):
    return {"item_id": item_id, "answer": f"这是第{item_id}个请求","q": q}

@app.get("/items/item_list")
async def get_item_list(skip: int, limit: int = 10):
    return {"skip": skip, "limit": limit}

# 主页：挂载 page 文件夹（含 index.html 和 style.css）
app.mount("/page", StaticFiles(directory="templates/page", html=True), name="page")