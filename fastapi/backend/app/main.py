from contextlib import asynccontextmanager
from pathlib import Path

import psycopg2
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .database import init_db
from .routers import articles, auth, demo, users

# Vite 构建产物目录（frontend/dist）
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时自动建表（前提是数据库已存在）
    try:
        init_db()
    except psycopg2.Error as e:
        print(f"[警告] 初始化数据库失败: {e}")
    yield


app = FastAPI(title="FastAPI Demo", lifespan=lifespan)

# ---- API 路由 ----
app.include_router(articles.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(demo.router)

# ---- 前端静态资源（Vite 构建产物）----
if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

# 个人主页静态页面（frontend/public/page）
if (FRONTEND_DIST / "page").exists():
    app.mount("/page", StaticFiles(directory=FRONTEND_DIST / "page", html=True), name="page")


def _serve_frontend(filename: str):
    file = FRONTEND_DIST / filename
    if not file.exists():
        return JSONResponse(
            {"detail": "前端尚未构建，请先执行：cd frontend && npm install && npm run build"},
            status_code=503,
        )
    return FileResponse(file)


@app.get("/", include_in_schema=False)
async def index():
    return _serve_frontend("index.html")


@app.get("/home", include_in_schema=False)
async def home():
    return _serve_frontend("index.html")


@app.get("/register", include_in_schema=False)
async def register():
    return _serve_frontend("index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
