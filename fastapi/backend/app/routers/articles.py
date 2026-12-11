import os
import re
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel
from pymongo.errors import PyMongoError

from ..mongodb import get_db

router = APIRouter(prefix="/api/articles", tags=["articles"])


class ArticleCreate(BaseModel):
    title: str
    content: str


def _serialize(article: dict) -> dict:
    return {
        "id": str(article["_id"]),
        "title": article["title"],
        "content": article["content"],
        "created_at": article["created_at"].isoformat(),
    }


def _summarize(content: str, limit: int = 160) -> str:
    """把正文压成一段干净摘要：去掉常见 Markdown 标记后截断"""
    text = re.sub(r"`[^`]*`", " ", content)                        # 行内代码
    text = re.sub(r"\*\*([^*]*)\*\*", r"\1", text)                 # 粗体
    text = re.sub(r"^\s*#{1,6}\s+", "", text, flags=re.MULTILINE)  # 标题
    text = re.sub(r"^\s*>\s?", "", text, flags=re.MULTILINE)       # 引用
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def _serialize_summary(article: dict) -> dict:
    return {
        "id": str(article["_id"]),
        "title": article["title"],
        "summary": _summarize(article.get("content", "")),
        "created_at": article["created_at"].isoformat(),
    }


def _parse_oid(article_id: str) -> ObjectId:
    try:
        return ObjectId(article_id)
    except InvalidId:
        raise HTTPException(status_code=404, detail="文章不存在")


@router.get("")
async def list_articles():
    try:
        articles = get_db().articles.find().sort("created_at", -1)
        return [_serialize_summary(a) for a in articles]
    except PyMongoError as e:
        raise HTTPException(status_code=503, detail=f"数据库操作失败：{e}")


@router.post("", status_code=201)
async def create_article(payload: ArticleCreate):
    title = payload.title.strip()
    content = payload.content.strip()
    if not title or not content:
        raise HTTPException(status_code=400, detail="标题和内容不能为空")

    article = {
        "title": title,
        "content": content,
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = get_db().articles.insert_one(article)
    except PyMongoError as e:
        raise HTTPException(status_code=503, detail=f"数据库操作失败：{e}")
    article["_id"] = result.inserted_id
    return _serialize(article)


@router.post("/import", status_code=201)
async def import_article(file: UploadFile = File(...)):
    raw = await file.read()
    content = raw.decode("utf-8", errors="replace").strip()
    if not content:
        raise HTTPException(status_code=400, detail="文件内容为空")

    name = os.path.basename(file.filename or "")
    title = os.path.splitext(name)[0].strip() or "未命名文章"

    article = {
        "title": title,
        "content": content,
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = get_db().articles.insert_one(article)
    except PyMongoError as e:
        raise HTTPException(status_code=503, detail=f"数据库操作失败：{e}")
    article["_id"] = result.inserted_id
    return _serialize(article)


@router.get("/{article_id}")
async def get_article(article_id: str):
    oid = _parse_oid(article_id)
    try:
        article = get_db().articles.find_one({"_id": oid})
    except PyMongoError as e:
        raise HTTPException(status_code=503, detail=f"数据库操作失败：{e}")
    if article is None:
        raise HTTPException(status_code=404, detail="文章不存在")
    return _serialize(article)


@router.delete("/{article_id}")
async def delete_article(article_id: str):
    oid = _parse_oid(article_id)
    try:
        result = get_db().articles.delete_one({"_id": oid})
    except PyMongoError as e:
        raise HTTPException(status_code=503, detail=f"数据库操作失败：{e}")
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="文章不存在")
    return {"success": True}
