from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from datetime import datetime, date

from app.db.mongodb import database
from app.dependencies.auth import get_current_user
from app.schemas.ai import AIAskRequest, AIAskResponse
from app.services.ai_service import ask_gemini
from app.core.config import settings

router = APIRouter(
    prefix="/ai",
    tags=["AI Assistant"]
)


def serialize_data(value):
    if isinstance(value, ObjectId):
        return str(value)

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            key: serialize_data(item)
            for key, item in value.items()
            if key != "_id"
        }

    if isinstance(value, list):
        return [serialize_data(item) for item in value]

    return value


@router.post("/ask", response_model=AIAskResponse)
async def ask_ai(
    request: AIAskRequest,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    # 1. Find workspaces where the user is a member.
    workspaces = await database["Workspace"].find({
        "members.user_id": user_id
    }).to_list(length=100)

    workspace_ids = [str(workspace["_id"]) for workspace in workspaces]

    if not workspace_ids:
        raise HTTPException(
            status_code=404,
            detail="You don't belong to any workspace."
        )

    # 2. Retrieve projects belonging to those workspaces.
    project_query = {
        "workspace_id": {"$in": workspace_ids}
    }

    if request.project_id:
        if not ObjectId.is_valid(request.project_id):
            raise HTTPException(
                status_code=400,
                detail="Invalid project ID."
            )

        project_query["_id"] = ObjectId(request.project_id)

    projects = await database["Project"].find(
        project_query
    ).to_list(length=100)

    if request.project_id and not projects:
        raise HTTPException(
            status_code=404,
            detail="Project not found or you don't have access."
        )

    project_ids = [str(project["_id"]) for project in projects]

    if not project_ids:
        raise HTTPException(
            status_code=404,
            detail="No projects found."
        )

    # 3. Retrieve tasks from accessible projects.
    tasks = await database["Task"].find({
        "project_id": {"$in": project_ids}
    }).to_list(length=300)

    # 4. Retrieve recent activity for those tasks.
    task_ids = [str(task["_id"]) for task in tasks]

    activities = []

    if task_ids:
        activities = await database["Activity"].find({
            "task_id": {"$in": task_ids}
        }).sort(
            "created_at", -1
        ).to_list(length=50)

    # 5. Prepare context for Gemini.
    context = {
        "workspaces": [
            {
                "id": str(workspace["_id"]),
                "name": workspace.get("name"),
            }
            for workspace in workspaces
        ],
        "projects": [
            serialize_data(project)
            for project in projects
        ],
        "tasks": [
            serialize_data(task)
            for task in tasks
        ],
        "recent_activity": [
            serialize_data(activity)
            for activity in activities
        ],
    }

    # 6. Ask Gemini.
    answer = await ask_gemini(
        question=request.question,
        context=context
    )

    return AIAskResponse(
        answer=answer,
        model=settings.GEMINI_MODEL
    )