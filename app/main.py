from datetime import datetime, timezone
from decimal import Decimal
from itertools import count
from typing import Optional


from fastapi import FastAPI, Query, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI(
    title="Expense Tracker API",
    description="In-memory REST API for users, expense categories and records.",
    version="1.0.0",
)

# In-memory storage. Data is reset whenever the application restarts.
users: dict[int, dict] = {}
categories: dict[int, dict] = {}
records: dict[int, dict] = {}

_user_ids = count(1)
_category_ids = count(1)
_record_ids = count(1)


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class RecordCreate(BaseModel):
    user_id: int = Field(gt=0)
    category_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class UserOut(BaseModel):
    id: int
    name: str


class CategoryOut(BaseModel):
    id: int
    name: str


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    category_id: int
    created_at: datetime
    amount: Decimal


def not_found(entity: str, entity_id: int) -> dict:
    return {"error": "not_found", "message": f"{entity} with id {entity_id} was not found"}


@app.get("/users", response_model=list[UserOut], tags=["Users"])
def get_users():
    """Return all users."""
    return list(users.values())


@app.get("/user/{user_id}", response_model=UserOut, tags=["Users"])
def get_user(user_id: int):
    user = users.get(user_id)
    if user is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=not_found("User", user_id))
    return user


@app.post("/user", response_model=UserOut, status_code=status.HTTP_201_CREATED, tags=["Users"])
def create_user(payload: UserCreate):
    user = {"id": next(_user_ids), "name": payload.name.strip()}
    if not user["name"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail={"error": "invalid_request", "message": "Name must not be blank"})
    users[user["id"]] = user
    return user


@app.delete("/user/{user_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Users"])
def delete_user(user_id: int):
    if user_id not in users:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=not_found("User", user_id))
    del users[user_id]
    # Remove dependent records to keep the in-memory data consistent.
    for record_id in [rid for rid, item in records.items() if item["user_id"] == user_id]:
        del records[record_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/category", response_model=list[CategoryOut], tags=["Categories"])
def get_categories():
    return list(categories.values())


@app.post("/category", response_model=CategoryOut, status_code=status.HTTP_201_CREATED, tags=["Categories"])
def create_category(payload: CategoryCreate):
    category = {"id": next(_category_ids), "name": payload.name.strip()}
    if not category["name"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail={"error": "invalid_request", "message": "Name must not be blank"})
    categories[category["id"]] = category
    return category


@app.delete("/category/{category_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Categories"])
def delete_category(category_id: int):
    if category_id not in categories:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=not_found("Category", category_id))
    del categories[category_id]
    for record_id in [rid for rid, item in records.items() if item["category_id"] == category_id]:
        del records[record_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/record", response_model=RecordOut, status_code=status.HTTP_201_CREATED, tags=["Records"])
def create_record(payload: RecordCreate):
    from fastapi import HTTPException

    if payload.user_id not in users:
        raise HTTPException(status_code=404, detail=not_found("User", payload.user_id))
    if payload.category_id not in categories:
        raise HTTPException(status_code=404, detail=not_found("Category", payload.category_id))

    record = {
        "id": next(_record_ids),
        "user_id": payload.user_id,
        "category_id": payload.category_id,
        "created_at": datetime.now(timezone.utc),
        "amount": payload.amount,
    }
    records[record["id"]] = record
    return record


@app.get("/record", response_model=list[RecordOut], tags=["Records"])
def filter_records(
    user_id: Optional[int] = Query(default=None, gt=0),
    category_id: Optional[int] = Query(default=None, gt=0),
):
    from fastapi import HTTPException

    if user_id is None and category_id is None:
        return JSONResponse(
            status_code=400,
            content={
                "error": "invalid_request",
                "message": "At least one query parameter ('user_id' or 'category_id') is required for filtration"
            }
        )

    result = list(records.values())
    if user_id is not None:
        result = [item for item in result if item["user_id"] == user_id]
    if category_id is not None:
        result = [item for item in result if item["category_id"] == category_id]
    return result


@app.get("/record/{record_id}", response_model=RecordOut, tags=["Records"])
def get_record(record_id: int):
    record = records.get(record_id)
    if record is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=not_found("Record", record_id))
    return record


@app.delete("/record/{record_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Records"])
def delete_record(record_id: int):
    if record_id not in records:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=not_found("Record", record_id))
    del records[record_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)
