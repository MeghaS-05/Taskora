from fastapi import APIRouter, HTTPException, status
from bson import ObjectId
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.db.mongodb import database


router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)


# 1. CREATE PROJECT - POST
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_project(project: ProjectCreate):
    project_data = project.model_dump(mode="json")
    result = await database["Project"].insert_one(project_data)
    new_project = await database["Project"].find_one(
        {"_id": result.inserted_id}
    )
    new_project["_id"] = str(new_project["_id"])
    return {
        "message": "Project created successfully!",
        "project": new_project
    }


# 2. GET ALL PROJECTS - GET
@router.get("/")
async def get_projects():
    projects = []
    cursor = database["Project"].find()
    async for project in cursor:
        project["_id"] = str(project["_id"])
        projects.append(project)
    return {
        "count": len(projects),
        "projects": projects
    }


# 3. GET PROJECT BY ID - GET
@router.get("/{project_id}")
async def get_project(project_id: str):
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )
    project = await database["Project"].find_one(
        {"_id": ObjectId(project_id)}
    )
    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )
    project["_id"] = str(project["_id"])
    return {
        "project": project
    }


# 4. UPDATE PROJECT - PUT
@router.put("/{project_id}")
async def update_project(project_id: str, project: ProjectUpdate):
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )
    project_data = project.model_dump(mode="json")
    result = await database["Project"].update_one(
        {"_id": ObjectId(project_id)},
        {"$set": project_data}
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )
    updated_project = await database["Project"].find_one(
        {"_id": ObjectId(project_id)}
    )
    updated_project["_id"] = str(updated_project["_id"])
    return {
        "message": "Project updated successfully!",
        "project": updated_project
    }


# 5. DELETE PROJECT - DELETE
@router.delete("/{project_id}")
async def delete_project(project_id: str):
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )
    result = await database["Project"].delete_one(
        {"_id": ObjectId(project_id)}
    )
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )
    return {
        "message": "Project deleted successfully!",
        "project_id": project_id
    }


# 6. GET ALL TASKS OF A PROJECT - GET
@router.get("/{project_id}/tasks")
async def get_project_tasks(project_id: str):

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

    # Find all tasks belonging to this project
    cursor = database["Task"].find(
        {"project_id": project_id}
    )

    tasks = []

    # Iterate through the MongoDB cursor
    async for task in cursor:

        task["_id"] = str(task["_id"])

        tasks.append(task)

    return {
        "project_id": project_id,
        "project_name": project["name"],
        "count": len(tasks),
        "tasks": tasks
    }
