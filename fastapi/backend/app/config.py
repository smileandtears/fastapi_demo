import os

# PostgreSQL 数据库连接配置（可通过环境变量覆盖）
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "192.168.239.128"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "postgres"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "123456"),
}

# 会话签名密钥：用于对 Cookie 做 HMAC 签名，防止伪造（生产环境请改为环境变量）
SECRET_KEY = os.getenv("SECRET_KEY", "please-change-me-to-a-random-secret").encode("utf-8")
SESSION_COOKIE = "session"

# 会话有效期（秒），默认 7 天
SESSION_MAX_AGE = int(os.getenv("SESSION_MAX_AGE", "604800"))

# MongoDB 配置（可通过环境变量覆盖）
MONGO_HOST = os.getenv("MONGO_HOST", "192.168.239.128")
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
MONGO_USER = os.getenv("MONGO_USER", "admin")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD", "123456")
MONGO_DB = os.getenv("MONGO_DB", "fastapi_demo")
MONGO_URI = f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
