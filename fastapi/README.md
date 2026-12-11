# FastAPI + Vite 示例项目

前后端分离的登录示例：后端使用 **FastAPI**，前端使用 **React + Vite** 构建。

## 目录结构

```
fastapi/
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── main.py          # 应用入口，挂载前端构建产物
│   │   ├── config.py        # 数据库 / 密钥配置（支持环境变量）
│   │   ├── database.py      # 数据库连接与自动建表
│   │   ├── security.py      # 密码哈希、会话签名
│   │   └── routers/
│   │       ├── auth.py      # 登录 / 退出（/api/auth/*）
│   │       ├── users.py     # 当前用户信息（/api/me）
│   │       └── demo.py      # 示例接口
│   ├── requirements.txt
│   └── schema.sql           # 建表 SQL
└── frontend/                # React + Vite 前端
    ├── index.html           # SPA 入口
    ├── vite.config.js       # React 插件 + /api 开发代理
    ├── package.json
    ├── src/                 # React 源码
    │   ├── main.jsx         # 应用入口
    │   ├── App.jsx          # 路由（/、/register、/home）
    │   ├── api.js           # 接口封装
    │   ├── pages/           # 登录 / 注册 / 主页组件
    │   └── styles/          # 全局与各页面样式
    └── public/              # 原样拷贝到 dist 的静态资源
        └── page/            # 个人主页（/page/）
```

## 快速开始

### 1. 构建前端

```bash
cd frontend
npm install
npm run build          # 生成 frontend/dist
```

### 2. 安装后端依赖并启动

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

> 也可以从项目根目录启动：`uvicorn backend.app.main:app --reload`

### 3. 访问

- 登录页：http://127.0.0.1:8000/
- 注册页：http://127.0.0.1:8000/register
- 登录后主页：http://127.0.0.1:8000/home
- 个人主页（静态）：http://127.0.0.1:8000/page/
- 接口文档：http://127.0.0.1:8000/docs

## 开发模式

前端开发时可单独启动 Vite 开发服务器（已配置把 `/api` 代理到 `http://127.0.0.1:8000`）：

```bash
cd frontend
npm run dev           # http://localhost:5173
```

## API 说明

- `POST /api/auth/register`：注册新用户，用户名重复时返回错误。
- `POST /api/auth/login`：登录，成功写入会话 Cookie。
- `POST /api/auth/logout`：退出，清除会话 Cookie。
- `GET /api/me`：返回当前登录用户信息，未登录返回 401。
- `GET /api/articles`：文章列表。
- `POST /api/articles`：发布文章（title、content）。
- `GET /api/articles/{id}`：文章详情。
- `DELETE /api/articles/{id}`：删除文章。

## 配置说明

- 数据库默认连接 `192.168.239.128:5432`，可通过环境变量 `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD` 覆盖。
- 会话签名密钥通过 `SECRET_KEY` 环境变量配置（生产环境请务必修改）。
- 会话有效期通过 `SESSION_MAX_AGE` 环境变量配置（单位秒，默认 7 天）。
- MongoDB 默认连接 `192.168.239.128:27017`（库 `fastapi_demo`），可通过 `MONGO_HOST` / `MONGO_PORT` / `MONGO_USER` / `MONGO_PASSWORD` / `MONGO_DB` 覆盖。
