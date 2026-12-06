from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

app = FastAPI(title="Basic CRUD API", version="1.0.0")


class ItemCreate(BaseModel):
    name: str
    description: str | None = None


class Item(ItemCreate):
    id: int


# In-memory store to keep the initial setup simple.
# Later, you can swap this for PostgreSQL / Azure Database for PostgreSQL.
items_db: dict[int, Item] = {}
next_id = 1


@app.get("/health")
def health_check():
    """Health endpoint used by Kubernetes liveness/readiness probes."""
    return {"status": "ok"}


@app.post("/items", response_model=Item, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemCreate):
    global next_id
    item = Item(id=next_id, name=payload.name, description=payload.description)
    items_db[next_id] = item
    next_id += 1
    return item


@app.get("/items", response_model=list[Item])
def list_items():
    return list(items_db.values())


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    if item_id not in items_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return items_db[item_id]


@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, payload: ItemCreate):
    if item_id not in items_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    updated = Item(id=item_id, name=payload.name, description=payload.description)
    items_db[item_id] = updated
    return updated


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int):
    if item_id not in items_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    del items_db[item_id]
