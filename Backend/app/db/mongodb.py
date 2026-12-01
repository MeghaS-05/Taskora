from pymongo import AsyncMongoClient

from app.core.config import settings


client = AsyncMongoClient(settings.MONGODB_URL)

database = client[settings.DATABASE_NAME]


async def connect_to_mongodb():

    await client.admin.command("ping")

    # Prevent duplicate email registrations
    await database["User"].create_index(
        "email",
        unique=True
    )

    # Automatically delete expired revoked-token records
    await database["RevokedToken"].create_index(
        "expires_at",
        expireAfterSeconds=0
    )

    print("Connected to local MongoDB successfully!")


async def close_mongodb_connection():
    client.close()
    print("MongoDB connection closed.")