from fastapi import APIRouter, Path

router = APIRouter(tags=["demo"])


@router.get("/items/item_list")
async def get_item_list(skip: int, limit: int = 10):
    return {"skip": skip, "limit": limit}


@router.get("/items/{item_id}")
async def read_item(item_id: int = Path(..., gt=0, lt=100), q: str = "test"):
    return {"item_id": item_id, "answer": f"这是第{item_id}个请求", "q": q}
