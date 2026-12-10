import psycopg2
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from psycopg2 import errors
from pydantic import BaseModel

from ..config import SESSION_COOKIE, SESSION_MAX_AGE
from ..database import get_conn
from ..security import hash_password, sign_cookie

router = APIRouter(prefix="/api/auth", tags=["auth"])


class Credentials(BaseModel):
    username: str
    password: str


@router.post("/register")
async def register(payload: Credentials):
    username = payload.username.strip()
    password = payload.password

    if not username or not password:
        return JSONResponse({"success": False, "message": "用户名和密码不能为空。"})

    hashed = hash_password(password)
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE username = %s", (username,))
            if cur.fetchone() is not None:
                return JSONResponse({"success": False, "message": "用户名已存在，请更换。"})

            cur.execute(
                "INSERT INTO users (username, password) VALUES (%s, %s)",
                (username, hashed),
            )
            conn.commit()
            return JSONResponse({"success": True, "message": "注册成功，请登录。"})
    except errors.UniqueViolation:
        return JSONResponse({"success": False, "message": "用户名已存在，请更换。"})
    except psycopg2.Error as e:
        return JSONResponse(
            {"success": False, "message": f"数据库操作失败：{e}"},
            status_code=500,
        )


@router.post("/login")
async def login(payload: Credentials):
    username = payload.username.strip()
    password = payload.password

    if not username or not password:
        return JSONResponse({"success": False, "message": "用户名和密码不能为空。"})

    hashed = hash_password(password)
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, password FROM users WHERE username = %s", (username,)
            )
            row = cur.fetchone()

            if row is None:
                return JSONResponse({"success": False, "message": "用户不存在，请先注册。"})

            if row[1] == hashed:
                resp = JSONResponse({"success": True})
                resp.set_cookie(
                    SESSION_COOKIE,
                    sign_cookie(username, SESSION_MAX_AGE),
                    httponly=True,
                    max_age=SESSION_MAX_AGE,
                )
                return resp

            return JSONResponse({"success": False, "message": "密码错误，请重新输入。"})
    except psycopg2.Error as e:
        return JSONResponse(
            {"success": False, "message": f"数据库操作失败：{e}"},
            status_code=500,
        )


@router.post("/logout")
async def logout():
    resp = JSONResponse({"success": True})
    resp.delete_cookie(SESSION_COOKIE)
    return resp
