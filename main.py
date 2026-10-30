from typing import Literal

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel


class RequestCreate(BaseModel):
    name: str
    contact: str
    message: str


class RequestUpdate(BaseModel):
    status: Literal["new", "in_progress", "completed"]


app = FastAPI()
requests_db: dict[int, dict[str, str | int]] = {}
next_request_id = 1


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}

@app.post("/requests", status_code=status.HTTP_201_CREATED)
async def create_request(request_data: RequestCreate) -> dict[str, str | int]:
    global next_request_id

    request_dict = {
        **request_data.model_dump(),
        "id": next_request_id,
        "status": "new",
    }

    requests_db[next_request_id] = request_dict
    next_request_id += 1

    return request_dict

@app.get("/requests")
async def get_all_requests() -> list[dict[str, str | int]]:
    return list(requests_db.values())

@app.get("/requests/{request_id}")
async def get_request(request_id: int) -> dict[str, str | int]:
    if request_id not in requests_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")

    return requests_db[request_id]

@app.patch("/requests/{request_id}")
async def update_request(request_id: int, request_data: RequestUpdate) -> dict[str, str | int]:
    if request_id not in requests_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")

    requests_db[request_id]["status"] = request_data.status
    return requests_db[request_id]

@app.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_request(request_id: int) -> None:
    if request_id not in requests_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")
    del requests_db[request_id]