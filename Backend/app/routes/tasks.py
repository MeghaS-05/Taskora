
from fastapi import APIRouter, HTTPException, status, Depends, Query
from bson import ObjectId
from datetime import datetime, timezone

from app.schemas.task import TaskCreate, TaskUpdate
from app.db.mongodb import database
from app.dependencies.auth import get_current_user


router = APIRouter(prefix="/tasks", tags=["Tasks"])


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def now():
    return datetime.now(timezone.utc)


async def log_activity(task_id, user_id, action, details=None):
    await database["Activity"].insert_one({
        "task_id": task_id,
        "user_id": user_id,
        "action": action,
        "details": details or {},
        "created_at": now()
    })


async def get_project_access(project_id, user_id):
    if not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid project ID")

    project = await database["Project"].find_one({
        "_id": ObjectId(project_id)
    })

    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    workspace_id = project.get("workspace_id")

    if not workspace_id or not ObjectId.is_valid(workspace_id):
        raise HTTPException(
            status_code=400,
            detail="Project has no valid workspace"
        )

    workspace = await database["Workspace"].find_one({
        "_id": ObjectId(workspace_id)
    })

    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")

    member = next(
        (
            item for item in workspace.get("members", [])
            if item.get("user_id") == user_id
        ),
        None
    )

    if member is None:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this workspace"
        )

    return project, workspace, member["role"]


async def get_task_access(task_id, user_id):
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task ID")

    task = await database["Task"].find_one({
        "_id": ObjectId(task_id)
    })

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    project, workspace, role = await get_project_access(
        task["project_id"], user_id
    )

    return task, project, workspace, role


async def validate_assignees(assignee_ids, workspace):
    if not isinstance(assignee_ids, list):
        raise HTTPException(status_code=400, detail="Assignees must be a list")

    if len(assignee_ids) != len(set(assignee_ids)):
        raise HTTPException(status_code=400, detail="Duplicate assignees are not allowed")

    workspace_members = {
        member.get("user_id")
        for member in workspace.get("members", [])
    }

    for user_id in assignee_ids:
        if not ObjectId.is_valid(user_id):
            raise HTTPException(status_code=400, detail="Invalid assignee ID")

        if user_id not in workspace_members:
            raise HTTPException(
                status_code=400,
                detail=f"User {user_id} is not a member of this workspace"
            )


def serialize_document(document):
    document["_id"] = str(document["_id"])
    return document


# ==========================================
# 1. CREATE TASK
# ==========================================

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_task(
    task: TaskCreate,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    project, workspace, role = await get_project_access(
        task.project_id, user_id
    )

    await validate_assignees(task.assignee_ids, workspace)

    task_data = task.model_dump(mode="json")
    task_data["created_by"] = user_id
    task_data["created_at"] = now()
    task_data["updated_at"] = now()

    result = await database["Task"].insert_one(task_data)

    new_task = await database["Task"].find_one({
        "_id": result.inserted_id
    })

    await log_activity(
        str(result.inserted_id),
        user_id,
        "task_created",
        {"title": task.title}
    )

    return {
        "message": "Task created successfully!",
        "task": serialize_document(new_task)
    }


# ==========================================
# 2. GET ALL ACCESSIBLE TASKS
# ==========================================

@router.get("/")
async def get_tasks(
    project_id: str = Query(default=None),
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    if project_id:
        await get_project_access(project_id, user_id)
        query = {"project_id": project_id}

    else:
        workspace_cursor = database["Workspace"].find({
            "members.user_id": user_id
        })

        workspace_ids = []

        async for workspace in workspace_cursor:
            workspace_ids.append(str(workspace["_id"]))

        project_cursor = database["Project"].find({
            "workspace_id": {"$in": workspace_ids}
        })

        project_ids = []

        async for project in project_cursor:
            project_ids.append(str(project["_id"]))

        query = {"project_id": {"$in": project_ids}}

    cursor = database["Task"].find(query)

    tasks = []

    async for task in cursor:
        tasks.append(serialize_document(task))

    return {"count": len(tasks), "tasks": tasks}


# ==========================================
# 3. GET TASK BY ID
# ==========================================

@router.get("/{task_id}")
async def get_task(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    task, project, workspace, role = await get_task_access(
        task_id, str(current_user["_id"])
    )

    return {"task": serialize_document(task)}


# ==========================================
# 4. UPDATE TASK
# ==========================================

@router.put("/{task_id}")
async def update_task(
    task_id: str,
    task: TaskUpdate,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    existing, old_project, old_workspace, role = await get_task_access(
        task_id, user_id
    )

    task_data = task.model_dump(
        mode="json",
        exclude_unset=True
    )

    if not task_data:
        raise HTTPException(
            status_code=400,
            detail="No task fields provided"
        )

    target_workspace = old_workspace

    if "project_id" in task_data:
        new_project, new_workspace, new_role = await get_project_access(
            task_data["project_id"], user_id
        )

        if task_data["project_id"] != existing["project_id"]:
            if role not in ["owner", "admin"] or new_role not in ["owner", "admin"]:
                raise HTTPException(
                    status_code=403,
                    detail="Only workspace owners/admins can move tasks between projects"
                )

            target_workspace = new_workspace

    assignee_ids = task_data.get(
        "assignee_ids",
        existing.get("assignee_ids", [])
    )

    await validate_assignees(assignee_ids, target_workspace)

    task_data["updated_at"] = now()

    changes = {
        key: {
            "old": existing.get(key),
            "new": value
        }
        for key, value in task_data.items()
        if key != "updated_at" and existing.get(key) != value
    }

    await database["Task"].update_one(
        {"_id": ObjectId(task_id)},
        {"$set": task_data}
    )

    updated_task = await database["Task"].find_one({
        "_id": ObjectId(task_id)
    })

    if changes:
        await log_activity(
            task_id,
            user_id,
            "task_updated",
            {"changes": changes}
        )

    return {
        "message": "Task updated successfully!",
        "task": serialize_document(updated_task)
    }


# ==========================================
# 5. DELETE TASK
# ==========================================

@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    task, project, workspace, role = await get_task_access(
        task_id, user_id
    )

    if role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Only workspace owners and admins can delete tasks"
        )

    await log_activity(
        task_id,
        user_id,
        "task_deleted",
        {"title": task.get("title")}
    )

    await database["Task"].delete_one({
        "_id": ObjectId(task_id)
    })

    await database["Comment"].delete_many({"task_id": task_id})
    await database["Subtask"].delete_many({"task_id": task_id})

    return {
        "message": "Task and related collaboration data deleted successfully!",
        "task_id": task_id
    }
