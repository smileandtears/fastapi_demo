from pymongo import MongoClient

from .config import MONGO_DB, MONGO_URI

_client: MongoClient | None = None


def get_db():
    """返回 MongoDB 数据库对象（懒加载、复用连接）"""
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000, tz_aware=True)
    return _client[MONGO_DB]
