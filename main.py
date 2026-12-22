import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID, uuid4

import asyncpg
from fastapi import Depends, FastAPI, HTTPException, Request, status
from pydantic import BaseModel


class RequestCreate(BaseModel):
    name: str
    contact: str
    message: str


class RequestUpdate(BaseModel):
    status: Literal["new", "in_progress", "completed"]


class PostgresRequestRepository:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def get_all(self) -> list[dict[str, str | UUID]]:
        rows = await self._pool.fetch(
            "SELECT id, name, contact, message, status FROM requests"
        )

        return [dict(row) for row in rows]

    async def get_by_id(self, request_id: UUID) -> dict[str, str | UUID] | None:
        row = await self._pool.fetchrow(
            "SELECT id, name, contact, message, status FROM requests WHERE id = $1",
            request_id,
        )

        if row is None:
            return None
        return dict(row)

    async def create(self, data: dict[str, str]) -> dict[str, str | UUID]:
        request_id = uuid4()
        row = await self._pool.fetchrow(
            """
            INSERT INTO requests (id, name, contact, message)
            VALUES ($1, $2, $3, $4)
            RETURNING id, name, contact, message, status
            """,
            request_id,
            data["name"],
            data["contact"],
            data["message"],
        )
        return dict(row)

    async def update_status(
        self, request_id: UUID, new_status: str
    ) -> dict[str, str | UUID] | None:
        row = await self._pool.fetchrow(
            """
            UPDATE requests
            SET status = $1
            WHERE id = $2
            RETURNING id, name, contact, message, status
            """,
            new_status,
            request_id,
        )

        if row is None:
            return None
        return dict(row)

    async def delete(self, request_id: UUID) -> bool:
        deleted_id = await self._pool.fetchval(
            """
            DELETE FROM requests
            WHERE id = $1
            RETURNING id
            """,
            request_id,
        )

        return deleted_id is not None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    pool = await asyncpg.create_pool(
        dsn=os.environ["DATABASE_URL"],
        min_size=1,
        max_size=5,
    )

    try:
        await pool.fetchval("SELECT 1")
        app.state.db_pool = pool
        app.state.request_repository = PostgresRequestRepository(pool)
        yield
    finally:
        await pool.close()


app = FastAPI(lifespan=lifespan)


async def get_request_repository(request: Request) -> PostgresRequestRepository:
    return request.app.state.request_repository


RequestRepositoryDep = Annotated[
    PostgresRequestRepository,
    Depends(get_request_repository),
]


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.post("/requests", status_code=status.HTTP_201_CREATED)
async def create_request(
    request_data: RequestCreate, repository: RequestRepositoryDep
) -> dict[str, str | UUID]:
    return await repository.create(request_data.model_dump())


@app.get("/requests")
async def get_all_requests(
    repository: RequestRepositoryDep,
) -> list[dict[str, str | UUID]]:
    return await repository.get_all()


@app.get("/requests/{request_id}")
async def get_request(
    request_id: UUID, repository: RequestRepositoryDep
) -> dict[str, str | UUID]:
    stored_request = await repository.get_by_id(request_id)

    if stored_request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request id does not exist",
        )

    return stored_request


@app.patch("/requests/{request_id}")
async def update_request(
    request_id: UUID, request_data: RequestUpdate, repository: RequestRepositoryDep
) -> dict[str, str | UUID]:
    stored_request = await repository.update_status(
        request_id,
        request_data.status,
    )
    if stored_request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request id does not exist",
        )
    return stored_request


@app.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_request(request_id: UUID, repository: RequestRepositoryDep) -> None:
    deleted = await repository.delete(request_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request id does not exist",
        )
