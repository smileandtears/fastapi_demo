import psycopg2
from fastapi import APIRouter, HTTPException, Request

from ..config import SESSION_COOKIE
from ..database import get_conn
from ..security import verify_cookie

router = APIRouter(tags=["users"])


@router.get("/api/me")
async def me(request: Request):
    """返回当前登录用户信息，未登录返回 401"""
    username = verify_cookie(request.cookies.get(SESSION_COOKIE))
    if username is None:
        raise HTTPException(status_code=401, detail="未登录")

    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, created_at FROM users WHERE username = %s",
                (username,),
            )
            row = cur.fetchone()
    except psycopg2.Error:
        raise HTTPException(status_code=500, detail="数据库操作失败")

    if row is None:
        raise HTTPException(status_code=401, detail="未登录")

    return {"id": row[0], "username": row[1], "created_at": row[2]}
