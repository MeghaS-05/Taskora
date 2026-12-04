
from fastapi import APIRouter, HTTPException, status, Depends
from bson import ObjectId
from datetime import datetime, timezone

from app.schemas.project import ProjectCreate, ProjectUpdate
from app.db.mongodb import database
from app.dependencies.auth import get_current_user


router = APIRouter(prefix="/projects", tags=["Projects"])


# ==========================================
# WORKSPACE ACCESS HELPERS
# ==========================================

async def get_workspace_access(workspace_id: str, user_id: str):
    if not ObjectId.is_valid(workspace_id):
        raise HTTPException(status_code=400, detail="Invalid workspace ID")

    workspace = await database["Workspace"].find_one({
        "_id": ObjectId(workspace_id)
    })

    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")

    member = next(
        (m for m in workspace.get("members", [])
         if m.get("user_id") == user_id),
        None
    )

    if member is None:
        raise HTTPException(status_code=403, detail="You are not a workspace member")

    return workspace, member["role"]


async def get_project_access(project_id: str, user_id: str):
    if not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid project ID")

    project = await database["Project"].find_one({
        "_id": ObjectId(project_id)
    })

    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    workspace, role = await get_workspace_access(
        project["workspace_id"], user_id
    )

    return project, workspace, role


def serialize_project(project):
    project["_id"] = str(project["_id"])
    return project


# ==========================================
# 1. CREATE PROJECT
# ==========================================

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_project(
    project: ProjectCreate,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    workspace, role = await get_workspace_access(
        project.workspace_id, user_id
    )

    if role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Only workspace owners and admins can create projects"
        )

    project_data = project.model_dump(mode="json")
    project_data["owner_id"] = user_id
    project_data["created_at"] = datetime.now(timezone.utc)
    project_data["updated_at"] = datetime.now(timezone.utc)

    result = await database["Project"].insert_one(project_data)

    new_project = await database["Project"].find_one(
        {"_id": result.inserted_id}
    )

    return {
        "message": "Project created successfully!",
        "project": serialize_project(new_project)
    }


# ==========================================
# 2. GET ALL ACCESSIBLE PROJECTS
# ==========================================

@router.get("/")
async def get_projects(
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    cursor = database["Workspace"].find({
        "members.user_id": user_id
    })

    workspace_ids = []

    async for workspace in cursor:
        workspace_ids.append(str(workspace["_id"]))

    project_cursor = database["Project"].find({
        "workspace_id": {"$in": workspace_ids}
    })

    projects = []

    async for project in project_cursor:
        projects.append(serialize_project(project))

    return {
        "count": len(projects),
        "projects": projects
    }


# ==========================================
# 3. GET PROJECT BY ID
# ==========================================

@router.get("/{project_id}")
async def get_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):
    project, workspace, role = await get_project_access(
        project_id, str(current_user["_id"])
    )

    return {"project": serialize_project(project)}


# ==========================================
# 4. UPDATE PROJECT
# ==========================================

@router.put("/{project_id}")
async def update_project(
    project_id: str,
    project: ProjectUpdate,
    current_user: dict = Depends(get_current_user)
):
    existing, workspace, role = await get_project_access(
        project_id, str(current_user["_id"])
    )

    if role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Only workspace owners and admins can update projects"
        )

    project_data = project.model_dump(
        mode="json",
        exclude_unset=True
    )

    if not project_data:
        raise HTTPException(
            status_code=400,
            detail="No project fields provided for update"
        )

    project_data["updated_at"] = datetime.now(timezone.utc)

    await database["Project"].update_one(
        {"_id": ObjectId(project_id)},
        {"$set": project_data}
    )

    updated = await database["Project"].find_one({
        "_id": ObjectId(project_id)
    })

    return {
        "message": "Project updated successfully!",
        "project": serialize_project(updated)
    }


# ==========================================
# 5. DELETE PROJECT
# ==========================================

@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):
    project, workspace, role = await get_project_access(
        project_id, str(current_user["_id"])
    )

    if role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Only workspace owners and admins can delete projects"
        )

    await database["Task"].delete_many({
        "project_id": project_id
    })

    await database["Project"].delete_one({
        "_id": ObjectId(project_id)
    })

    return {
        "message": "Project and its tasks deleted successfully!",
        "project_id": project_id
    }


# ==========================================
# 6. GET PROJECT TASKS
# ==========================================

@router.get("/{project_id}/tasks")
async def get_project_tasks(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):
    project, workspace, role = await get_project_access(
        project_id, str(current_user["_id"])
    )

    cursor = database["Task"].find({
        "project_id": project_id
    })

    tasks = []

    async for task in cursor:
        task["_id"] = str(task["_id"])
        tasks.append(task)

    return {
        "message": "Project tasks fetched successfully!",
        "project": serialize_project(project),
        "count": len(tasks),
        "tasks": tasks
    }
