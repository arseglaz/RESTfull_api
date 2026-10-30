from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


VALID_STATUSES = {"new", "in_progress", "completed"}


class RequestCreate(BaseModel):
    name: str
    contact: str
    message: str

class RequestUpdate(BaseModel):
    status: str


app = FastAPI()
requests_db: dict[int, dict[str, str | int]] = {}
next_request_id = 1

@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}

@app.post("/requests")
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
        raise HTTPException(status_code=404, detail="Request id does not exist")

    return requests_db[request_id]

@app.patch("/requests/{request_id}")
async def update_request(request_id: int, request_data: RequestUpdate) -> dict[str, str | int]:
    if request_id not in requests_db:
        raise HTTPException(status_code=404, detail="Request id does not exist")
    if request_data.status not in VALID_STATUSES:
        raise HTTPException(status_code=422, detail="Request status is not valid")

    requests_db[request_id]["status"] = request_data.status
    return requests_db[request_id]

@app.delete("/requests/{request_id}")
async def delete_request(request_id: int) -> dict[str, str | int]:
    if request_id not in requests_db:
        raise HTTPException(status_code=404, detail="Request id does not exist")
    del requests_db[request_id]

    return {"message": "Request deleted", "id": request_id}