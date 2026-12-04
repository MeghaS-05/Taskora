
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.mongodb import (
    connect_to_mongodb,
    close_mongodb_connection,
)

from app.routes.health import router as health_router
from app.routes.tasks import router as tasks_router
from app.routes.projects import router as projects_router
from app.routes.auth import router as auth_router
from app.routes.workspaces import router as workspaces_router
from app.routes.collaboration import router as collaboration_router
from app.routes.ai import router as ai_router
from app.routes.dashboard import router as dashboard_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongodb()
    yield
    await close_mongodb_connection()


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered project management platform",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(health_router)
app.include_router(tasks_router)
app.include_router(projects_router)
app.include_router(auth_router)
app.include_router(workspaces_router)
app.include_router(collaboration_router)
app.include_router(ai_router)
app.include_router(dashboard_router)


@app.get("/")
async def home():
    return {
        "message": f"Welcome to {settings.APP_NAME} API!",
        "status": "running",
        "version": settings.APP_VERSION
    }
