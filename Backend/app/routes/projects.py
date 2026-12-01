
from fastapi import APIRouter, HTTPException, status, Depends
from bson import ObjectId

from app.schemas.project import ProjectCreate, ProjectUpdate
from app.db.mongodb import database
from app.dependencies.auth import get_current_user


router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)


# ==========================================
# 1. CREATE PROJECT - POST
# ==========================================

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_project(
    project: ProjectCreate,
    current_user: dict = Depends(get_current_user)
):

    # Convert project schema into dictionary
    project_data = project.model_dump(mode="json")

    # Assign project ownership to logged-in user
    project_data["owner_id"] = str(current_user["_id"])

    # Insert project into MongoDB
    result = await database["Project"].insert_one(project_data)

    # Fetch the newly created project
    new_project = await database["Project"].find_one(
        {"_id": result.inserted_id}
    )

    # Convert MongoDB ObjectId into string
    new_project["_id"] = str(new_project["_id"])

    return {
        "message": "Project created successfully!",
        "project": new_project
    }


# ==========================================
# 2. GET ALL USER PROJECTS - GET
# ==========================================

@router.get("/")
async def get_projects(
    current_user: dict = Depends(get_current_user)
):

    # Find only projects belonging to logged-in user
    cursor = database["Project"].find(
        {
            "owner_id": str(current_user["_id"])
        }
    )

    projects = []

    # Iterate through MongoDB cursor
    async for project in cursor:

        # Convert ObjectId into string
        project["_id"] = str(project["_id"])

        projects.append(project)

    return {
        "count": len(projects),
        "projects": projects
    }


# ==========================================
# 3. GET PROJECT BY ID - GET
# ==========================================

@router.get("/{project_id}")
async def get_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    # STEP 1: Validate project ID
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    # STEP 2: Find project belonging to current user
    project = await database["Project"].find_one(
        {
            "_id": ObjectId(project_id),
            "owner_id": str(current_user["_id"])
        }
    )

    # STEP 3: If project does not exist or belongs to another user
    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    # STEP 4: Convert ObjectId into string
    project["_id"] = str(project["_id"])

    return {
        "project": project
    }


# ==========================================
# 4. UPDATE PROJECT - PUT
# ==========================================

@router.put("/{project_id}")
async def update_project(
    project_id: str,
    project: ProjectUpdate,
    current_user: dict = Depends(get_current_user)
):

    # STEP 1: Validate project ID
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    # STEP 2: Convert updated project data into dictionary
    project_data = project.model_dump(mode="json")

    # STEP 3: Update only the project owned by current user
    result = await database["Project"].update_one(
        {
            "_id": ObjectId(project_id),
            "owner_id": str(current_user["_id"])
        },
        {
            "$set": project_data
        }
    )

    # STEP 4: Check whether project exists and belongs to user
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    # STEP 5: Fetch updated project
    updated_project = await database["Project"].find_one(
        {
            "_id": ObjectId(project_id),
            "owner_id": str(current_user["_id"])
        }
    )

    # STEP 6: Convert ObjectId into string
    updated_project["_id"] = str(updated_project["_id"])

    return {
        "message": "Project updated successfully!",
        "project": updated_project
    }


# ==========================================
# 5. DELETE PROJECT - DELETE
# ==========================================

@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    # STEP 1: Validate project ID
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    # STEP 2: Find project belonging to current user
    project = await database["Project"].find_one(
        {
            "_id": ObjectId(project_id),
            "owner_id": str(current_user["_id"])
        }
    )

    # STEP 3: Check whether project exists
    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    # STEP 4: Delete all tasks belonging to this project
    await database["Task"].delete_many(
        {
            "project_id": project_id
        }
    )

    # STEP 5: Delete the project
    await database["Project"].delete_one(
        {
            "_id": ObjectId(project_id),
            "owner_id": str(current_user["_id"])
        }
    )

    return {
        "message": "Project and its tasks deleted successfully!",
        "project_id": project_id
    }


# ==========================================
# 6. GET ALL TASKS OF A PROJECT - GET
# ==========================================

@router.get("/{project_id}/tasks")
async def get_project_tasks(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):

    # STEP 1: Validate project ID
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid project ID"
        )

    # STEP 2: Find project belonging to current user
    project = await database["Project"].find_one(
        {
            "_id": ObjectId(project_id),
            "owner_id": str(current_user["_id"])
        }
    )

    # STEP 3: Check whether project exists
    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    # STEP 4: Find tasks belonging to the project
    cursor = database["Task"].find(
        {
            "project_id": project_id
        }
    )

    # STEP 5: Store tasks in a list
    tasks = []

    # STEP 6: Iterate through MongoDB cursor
    async for task in cursor:

        # Convert MongoDB ObjectId into string
        task["_id"] = str(task["_id"])

        tasks.append(task)

    # STEP 7: Convert project ObjectId into string
    project["_id"] = str(project["_id"])

    # STEP 8: Return project and its tasks
    return {
        "message": "Project tasks fetched successfully!",
        "project": project,
        "count": len(tasks),
        "tasks": tasks
    }
