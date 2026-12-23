from pymongo import AsyncMongoClient

from app.core.config import settings

mongo_client: AsyncMongoClient | None = None


async def connect_mongo() -> None:
    global mongo_client
    mongo_client = AsyncMongoClient(settings.MONGO_URI)


async def close_mongo() -> None:
    global mongo_client
    if mongo_client is not None:
        await mongo_client.close()
        mongo_client = None


def get_db():
    if mongo_client is None:
        raise RuntimeError("MongoDB client is not initialized. Call connect_mongo() first.")
    return mongo_client[settings.MONGO_DB_NAME]
