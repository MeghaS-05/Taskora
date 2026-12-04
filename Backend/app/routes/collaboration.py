
from fastapi import APIRouter, HTTPException, Depends, status
from bson import ObjectId
from datetime import datetime, timezone

from app.db.mongodb import database
from app.dependencies.auth import get_current_user
from app.schemas.comment import (
    CommentCreate,
    CommentUpdate,
    SubtaskCreate,
    SubtaskUpdate
)


router = APIRouter(
    prefix="/tasks",
    tags=["Task Collaboration"]
)


def now():
    return datetime.now(timezone.utc)


# ==========================================
# COMMON ACCESS HELPERS
# ==========================================

async def get_task_access(task_id, user_id):
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task ID")

    task = await database["Task"].find_one({
        "_id": ObjectId(task_id)
    })

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task.get("project_id")

    if not project_id or not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid task project")

    project = await database["Project"].find_one({
        "_id": ObjectId(project_id)
    })

    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    workspace_id = project.get("workspace_id")

    if not workspace_id or not ObjectId.is_valid(workspace_id):
        raise HTTPException(status_code=400, detail="Invalid workspace")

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

    return task, workspace, member["role"]


def serialize(document):
    document["_id"] = str(document["_id"])
    return document


async def record_activity(task_id, user_id, action, details=None):
    await database["Activity"].insert_one({
        "task_id": task_id,
        "user_id": user_id,
        "action": action,
        "details": details or {},
        "created_at": now()
    })


# ==========================================
# 1. CREATE COMMENT
# ==========================================

@router.post("/{task_id}/comments", status_code=status.HTTP_201_CREATED)
async def create_comment(
    task_id: str,
    comment: CommentCreate,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    task, workspace, role = await get_task_access(task_id, user_id)

    comment_data = {
        "task_id": task_id,
        "user_id": user_id,
        "content": comment.content,
        "created_at": now(),
        "updated_at": now()
    }

    result = await database["Comment"].insert_one(comment_data)

    new_comment = await database["Comment"].find_one({
        "_id": result.inserted_id
    })

    await record_activity(
        task_id,
        user_id,
        "comment_added",
        {"comment_id": str(result.inserted_id)}
    )

    return {
        "message": "Comment added successfully!",
        "comment": serialize(new_comment)
    }


# ==========================================
# 2. GET ALL COMMENTS
# ==========================================

@router.get("/{task_id}/comments")
async def get_comments(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    await get_task_access(task_id, str(current_user["_id"]))

    cursor = database["Comment"].find({
        "task_id": task_id
    }).sort("created_at", 1)

    comments = []

    async for comment in cursor:
        comments.append(serialize(comment))

    return {
        "count": len(comments),
        "comments": comments
    }


# ==========================================
# 3. UPDATE COMMENT
# ==========================================

@router.put("/{task_id}/comments/{comment_id}")
async def update_comment(
    task_id: str,
    comment_id: str,
    comment: CommentUpdate,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    await get_task_access(task_id, user_id)

    if not ObjectId.is_valid(comment_id):
        raise HTTPException(status_code=400, detail="Invalid comment ID")

    existing = await database["Comment"].find_one({
        "_id": ObjectId(comment_id),
        "task_id": task_id
    })

    if existing is None:
        raise HTTPException(status_code=404, detail="Comment not found")

    if existing["user_id"] != user_id:
        raise HTTPException(
            status_code=403,
            detail="You can only edit your own comments"
        )

    await database["Comment"].update_one(
        {"_id": ObjectId(comment_id)},
        {
            "$set": {
                "content": comment.content,
                "updated_at": now()
            }
        }
    )

    updated = await database["Comment"].find_one({
        "_id": ObjectId(comment_id)
    })

    await record_activity(
        task_id,
        user_id,
        "comment_updated",
        {"comment_id": comment_id}
    )

    return {
        "message": "Comment updated successfully!",
        "comment": serialize(updated)
    }


# ==========================================
# 4. DELETE COMMENT
# ==========================================

@router.delete("/{task_id}/comments/{comment_id}")
async def delete_comment(
    task_id: str,
    comment_id: str,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    task, workspace, role = await get_task_access(task_id, user_id)

    if not ObjectId.is_valid(comment_id):
        raise HTTPException(status_code=400, detail="Invalid comment ID")

    comment = await database["Comment"].find_one({
        "_id": ObjectId(comment_id),
        "task_id": task_id
    })

    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")

    if comment["user_id"] != user_id and role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot delete another member's comment"
        )

    await database["Comment"].delete_one({
        "_id": ObjectId(comment_id)
    })

    await record_activity(
        task_id,
        user_id,
        "comment_deleted",
        {"comment_id": comment_id}
    )

    return {"message": "Comment deleted successfully!"}


# ==========================================
# 5. GET TASK ACTIVITY HISTORY
# ==========================================

@router.get("/{task_id}/activity")
async def get_task_activity(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    await get_task_access(task_id, str(current_user["_id"]))

    cursor = database["Activity"].find({
        "task_id": task_id
    }).sort("created_at", -1)

    activities = []

    async for activity in cursor:
        activities.append(serialize(activity))

    return {
        "count": len(activities),
        "activities": activities
    }


# ==========================================
# 6. CREATE SUBTASK
# ==========================================

@router.post("/{task_id}/subtasks", status_code=status.HTTP_201_CREATED)
async def create_subtask(
    task_id: str,
    subtask: SubtaskCreate,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    task, workspace, role = await get_task_access(task_id, user_id)

    subtask_data = {
        "task_id": task_id,
        "title": subtask.title,
        "description": subtask.description,
        "is_completed": False,
        "created_by": user_id,
        "created_at": now(),
        "updated_at": now()
    }

    result = await database["Subtask"].insert_one(subtask_data)

    new_subtask = await database["Subtask"].find_one({
        "_id": result.inserted_id
    })

    await record_activity(
        task_id,
        user_id,
        "subtask_created",
        {"title": subtask.title}
    )

    return {
        "message": "Subtask created successfully!",
        "subtask": serialize(new_subtask)
    }


# ==========================================
# 7. GET ALL SUBTASKS
# ==========================================

@router.get("/{task_id}/subtasks")
async def get_subtasks(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    await get_task_access(task_id, str(current_user["_id"]))

    cursor = database["Subtask"].find({
        "task_id": task_id
    }).sort("created_at", 1)

    subtasks = []

    async for subtask in cursor:
        subtasks.append(serialize(subtask))

    completed = sum(
        1 for subtask in subtasks if subtask["is_completed"]
    )

    return {
        "count": len(subtasks),
        "completed": completed,
        "remaining": len(subtasks) - completed,
        "subtasks": subtasks
    }


# ==========================================
# 8. UPDATE SUBTASK
# ==========================================

@router.put("/{task_id}/subtasks/{subtask_id}")
async def update_subtask(
    task_id: str,
    subtask_id: str,
    subtask: SubtaskUpdate,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    await get_task_access(task_id, user_id)

    if not ObjectId.is_valid(subtask_id):
        raise HTTPException(status_code=400, detail="Invalid subtask ID")

    existing = await database["Subtask"].find_one({
        "_id": ObjectId(subtask_id),
        "task_id": task_id
    })

    if existing is None:
        raise HTTPException(status_code=404, detail="Subtask not found")

    update_data = subtask.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No subtask fields provided"
        )

    update_data["updated_at"] = now()

    await database["Subtask"].update_one(
        {"_id": ObjectId(subtask_id)},
        {"$set": update_data}
    )

    updated = await database["Subtask"].find_one({
        "_id": ObjectId(subtask_id)
    })

    await record_activity(
        task_id,
        user_id,
        "subtask_updated",
        {
            "subtask_id": subtask_id,
            "changes": update_data
        }
    )

    return {
        "message": "Subtask updated successfully!",
        "subtask": serialize(updated)
    }


# ==========================================
# 9. DELETE SUBTASK
# ==========================================

@router.delete("/{task_id}/subtasks/{subtask_id}")
async def delete_subtask(
    task_id: str,
    subtask_id: str,
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    task, workspace, role = await get_task_access(task_id, user_id)

    if not ObjectId.is_valid(subtask_id):
        raise HTTPException(status_code=400, detail="Invalid subtask ID")

    subtask = await database["Subtask"].find_one({
        "_id": ObjectId(subtask_id),
        "task_id": task_id
    })

    if subtask is None:
        raise HTTPException(status_code=404, detail="Subtask not found")

    if role not in ["owner", "admin"] and subtask["created_by"] != user_id:
        raise HTTPException(
            status_code=403,
            detail="Only the creator or a workspace admin can delete this subtask"
        )

    await database["Subtask"].delete_one({
        "_id": ObjectId(subtask_id)
    })

    await record_activity(
        task_id,
        user_id,
        "subtask_deleted",
        {"title": subtask["title"]}
    )

    return {"message": "Subtask deleted successfully!"}
