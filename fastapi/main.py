from fastapi import FastAPI,Path

app = FastAPI()


@app.get("/")
async def read_root():
    return {"Hello": "World"}

@app.get("/items/{item_id}")
async def read_item(item_id: int=Path(...,gt=0,lt=100), q: str = 'test',description="这是一个查询参数,取值范围为0-100"):
    return {"item_id": item_id, "answer": f"这是第{item_id}个请求","q": q}

@app.get("/items/item_list")
async def get_item_list(skip: int, limit: int = 10):
    return {"skip": skip, "limit": limit}