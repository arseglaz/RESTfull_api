import asyncio
import os

import asyncpg


async def main():
    connection = await asyncpg.connect(os.environ["DATABASE_URL"])

    try:
        rows = await connection.fetch(
            "SELECT id, name, contact, message, status FROM requests"
        )
        print(rows)
    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(main())
