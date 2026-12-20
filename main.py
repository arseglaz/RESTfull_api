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


class RequestRepository:
    def __init__(self, storage: dict[UUID, dict[str, str | UUID]]) -> None:
        self._storage = storage

    def get_by_id(self, request_id: UUID) -> dict[str, str | UUID] | None:
        return self._storage.get(request_id)

    def get_all(self) -> list[dict[str, str | UUID]]:
        return list(self._storage.values())

    def create(self, data: dict[str, str]) -> dict[str, str | UUID]:
        request_id = uuid4()

        request_dict = {**data, "id": request_id, "status": "new"}
        self._storage[request_id] = request_dict

        return request_dict

    def update_status(self, request_id: UUID, new_status: str) -> dict[str, str | UUID] | None:
        request = self.get_by_id(request_id)

        if request is None:
            return None

        request["status"] = new_status
        return request

    def delete(self, request_id: UUID) -> bool:
        if request_id not in self._storage:
            return False
        del self._storage[request_id]
        return True


app = FastAPI()
requests_db: dict[UUID, dict[str, str | UUID]] = {}
request_repository = RequestRepository(requests_db)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.post("/requests", status_code=status.HTTP_201_CREATED)
async def create_request(request_data: RequestCreate) -> dict[str, UUID | str]:
    return request_repository.create(request_data.model_dump())


@app.get("/requests")
async def get_all_requests() -> list[dict[str, str | UUID]]:
    return request_repository.get_all()


@app.get("/requests/{request_id}")
async def get_request(request_id: UUID) -> dict[str, str | UUID]:
    stored_request = request_repository.get_by_id(request_id)

    if stored_request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")

    return stored_request


@app.patch("/requests/{request_id}")
async def update_request(request_id: UUID, request_data: RequestUpdate) -> dict[str, str | UUID]:
    stored_request = request_repository.update_status(
        request_id,
        request_data.status,
    )
    if stored_request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")
    return stored_request


@app.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_request(request_id: UUID) -> None:
    result = request_repository.delete(request_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request id does not exist")