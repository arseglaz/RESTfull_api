from typing import Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel


class RequestCreate(BaseModel):
    name: str
    contact: str
    message: str


class RequestUpdate(BaseModel):
    status: Literal["new", "in_progress", "completed"]


app = FastAPI()
requests_db: dict[UUID, dict[str, str | UUID]] = {}


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}

@app.post("/requests", status_code=status.HTTP_201_CREATED)
async def create_request(request_data: RequestCreate) -> dict[str, UUID | str]:
    request_id = uuid4()

    request_dict = {
        **request_data.model_dump(),
        "id": request_id,
        "status": "new",
    }

    requests_db[request_id] = request_dict

    return request_dict

@app.get("/requests")
async def get_all_requests() -> list[dict[str, str | UUID]]:
    return list(requests_db.values())

@app.get("/requests/{request_id}")
async def get_request(request_id: UUID) -> dict[str, str | UUID]:
    if request_id not in requests_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")

    return requests_db[request_id]

@app.patch("/requests/{request_id}")
async def update_request(request_id: UUID, request_data: RequestUpdate) -> dict[str, str | UUID]:
    if request_id not in requests_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")

    requests_db[request_id]["status"] = request_data.status
    return requests_db[request_id]

@app.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_request(request_id: UUID) -> None:
    if request_id not in requests_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")
    del requests_db[request_id]