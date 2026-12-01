
from fastapi import APIRouter, HTTPException, status, Query
from bson import ObjectId

from app.schemas.task import TaskCreate, TaskUpdate
from app.db.mongodb import database


router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)


# 1. CREATE TASK - POST
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate):

    # Validate project ID
    if not ObjectId.is_valid(task.project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    # Check whether project exists
    project = await database["Project"].find_one(
        {"_id": ObjectId(task.project_id)}
    )

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    # Convert Pydantic model into dictionary
    task_data = task.model_dump(mode="json")

    # Insert task into MongoDB
    result = await database["Task"].insert_one(task_data)

    # Fetch the inserted task
    new_task = await database["Task"].find_one(
        {"_id": result.inserted_id}
    )

    # Convert MongoDB ObjectId into string
    new_task["_id"] = str(new_task["_id"])

    return {
        "message": "Task created successfully!",
        "task": new_task
    }


# 2. GET ALL TASKS OR PROJECT-SPECIFIC TASKS - GET
@router.get("/")
async def get_tasks(project_id: str = Query(default=None)):

    tasks = []

    # If project ID is provided
    if project_id is not None:

        # Validate project ID
        if not ObjectId.is_valid(project_id):
            raise HTTPException(
                status_code=400,
                detail="Invalid project ID"
            )

        # Check whether project exists
        project = await database["Project"].find_one(
            {"_id": ObjectId(project_id)}
        )

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

        # Find tasks belonging to this project
        cursor = database["Task"].find(
            {"project_id": project_id}
        )

    else:

        # Find all tasks
        cursor = database["Task"].find()

    # Iterate through MongoDB cursor
    async for task in cursor:

        task["_id"] = str(task["_id"])

        tasks.append(task)

    return {
        "count": len(tasks),
        "tasks": tasks
    }


# 3. GET TASK BY ID - GET
@router.get("/{task_id}")
async def get_task(task_id: str):

    # Validate task ID
    if not ObjectId.is_valid(task_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid task ID"
        )

    # Find task in MongoDB
    task = await database["Task"].find_one(
        {"_id": ObjectId(task_id)}
    )

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    # Convert ObjectId into string
    task["_id"] = str(task["_id"])

    return {
        "task": task
    }


# 4. UPDATE TASK - PUT
@router.put("/{task_id}")
async def update_task(task_id: str, task: TaskUpdate):

    # Validate task ID
    if not ObjectId.is_valid(task_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid task ID"
        )

    # Validate project ID
    if not ObjectId.is_valid(task.project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    # Check whether project exists
    project = await database["Project"].find_one(
        {"_id": ObjectId(task.project_id)}
    )

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    # Convert Pydantic model into dictionary
    task_data = task.model_dump(mode="json")

    # Update task in MongoDB
    result = await database["Task"].update_one(
        {"_id": ObjectId(task_id)},
        {"$set": task_data}
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    # Fetch updated task
    updated_task = await database["Task"].find_one(
        {"_id": ObjectId(task_id)}
    )

    # Convert ObjectId into string
    updated_task["_id"] = str(updated_task["_id"])

    return {
        "message": "Task updated successfully!",
        "task": updated_task
    }


# 5. DELETE TASK - DELETE
@router.delete("/{task_id}")
async def delete_task(task_id: str):

    # Validate task ID
    if not ObjectId.is_valid(task_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid task ID"
        )

    # Delete task from MongoDB
    result = await database["Task"].delete_one(
        {"_id": ObjectId(task_id)}
    )

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return {
        "message": "Task deleted successfully!",
        "task_id": task_id
    }
