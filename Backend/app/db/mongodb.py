from pymongo import AsyncMongoClient

from app.core.config import settings


client = AsyncMongoClient(settings.MONGODB_URL)

database = client[settings.DATABASE_NAME]


async def connect_to_mongodb():
    await client.admin.command("ping")
    print("Connected to MongoDB successfully!")


async def close_mongodb_connection():
    client.close()
    print("MongoDB connection closed.")