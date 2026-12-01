
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.db.mongodb import database
from app.dependencies.auth import get_current_user
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceUpdate,
    MemberAdd,
    MemberRoleUpdate,
)


router = APIRouter(
    prefix="/workspaces",
    tags=["Workspaces"]
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def serialize_workspace(workspace):
    workspace["id"] = str(workspace["_id"])
    workspace.pop("_id", None)

    return workspace


async def get_workspace_or_404(workspace_id: str):
    if not ObjectId.is_valid(workspace_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid workspace ID"
        )

    workspace = await database["Workspace"].find_one(
        {"_id": ObjectId(workspace_id)}
    )

    if not workspace:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    return workspace


def get_member(workspace, user_id: str):
    for member in workspace.get("members", []):
        if member["user_id"] == user_id:
            return member

    return None


def require_member(workspace, user_id: str):
    member = get_member(workspace, user_id)

    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this workspace"
        )

    return member


def require_admin(workspace, user_id: str):
    member = require_member(workspace, user_id)

    if member["role"] not in ["owner", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Admin permission required"
        )

    return member


def require_owner(workspace, user_id: str):
    member = require_member(workspace, user_id)

    if member["role"] != "owner":
        raise HTTPException(
            status_code=403,
            detail="Only the workspace owner can perform this action"
        )

    return member


# --------------------------------------------------
# CREATE WORKSPACE
# --------------------------------------------------

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_workspace(
    workspace_data: WorkspaceCreate,
    current_user=Depends(get_current_user)
):
    now = datetime.now(timezone.utc)
    user_id = str(current_user["_id"])

    workspace = {
        "name": workspace_data.name,
        "description": workspace_data.description,
        "owner_id": user_id,
        "members": [
            {
                "user_id": user_id,
                "role": "owner",
                "joined_at": now
            }
        ],
        "created_at": now,
        "updated_at": now
    }

    result = await database["Workspace"].insert_one(workspace)

    workspace["id"] = str(result.inserted_id)
    workspace.pop("_id", None)

    return {
        "message": "Workspace created successfully",
        "workspace": workspace
    }


# --------------------------------------------------
# GET MY WORKSPACES
# --------------------------------------------------

@router.get("/")
async def get_my_workspaces(
    current_user=Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    cursor = database["Workspace"].find(
        {"members.user_id": user_id}
    )

    workspaces = await cursor.to_list(length=100)

    return [
        serialize_workspace(workspace)
        for workspace in workspaces
    ]


# --------------------------------------------------
# GET SINGLE WORKSPACE
# --------------------------------------------------

@router.get("/{workspace_id}")
async def get_workspace(
    workspace_id: str,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    require_member(workspace, str(current_user["_id"]))

    return serialize_workspace(workspace)


# --------------------------------------------------
# UPDATE WORKSPACE
# --------------------------------------------------

@router.put("/{workspace_id}")
async def update_workspace(
    workspace_id: str,
    workspace_data: WorkspaceUpdate,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    require_admin(workspace, str(current_user["_id"]))

    update_data = workspace_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update data provided"
        )

    update_data["updated_at"] = datetime.now(timezone.utc)

    await database["Workspace"].update_one(
        {"_id": workspace["_id"]},
        {"$set": update_data}
    )

    updated_workspace = await get_workspace_or_404(workspace_id)

    return {
        "message": "Workspace updated successfully",
        "workspace": serialize_workspace(updated_workspace)
    }


# --------------------------------------------------
# DELETE WORKSPACE
# --------------------------------------------------

@router.delete("/{workspace_id}")
async def delete_workspace(
    workspace_id: str,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    require_owner(workspace, str(current_user["_id"]))

    # Find projects inside this workspace
    projects = await database["Project"].find(
        {"workspace_id": workspace_id}
    ).to_list(length=1000)

    project_ids = [
        str(project["_id"])
        for project in projects
    ]

    # Delete tasks belonging to those projects
    if project_ids:
        await database["Task"].delete_many(
            {"project_id": {"$in": project_ids}}
        )

    # Delete workspace projects
    await database["Project"].delete_many(
        {"workspace_id": workspace_id}
    )

    # Delete workspace
    await database["Workspace"].delete_one(
        {"_id": workspace["_id"]}
    )

    return {
        "message": "Workspace and its projects deleted successfully"
    }


# --------------------------------------------------
# ADD MEMBER
# --------------------------------------------------

@router.post("/{workspace_id}/members")
async def add_member(
    workspace_id: str,
    member_data: MemberAdd,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    require_admin(workspace, str(current_user["_id"]))

    email = member_data.email.strip().lower()

    user = await database["User"].find_one(
        {"email": email}
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User with this email does not exist. Ask them to register first."
        )

    user_id = str(user["_id"])

    if get_member(workspace, user_id):
        raise HTTPException(
            status_code=409,
            detail="User is already a workspace member"
        )

    new_member = {
        "user_id": user_id,
        "role": "member",
        "joined_at": datetime.now(timezone.utc)
    }

    await database["Workspace"].update_one(
        {"_id": workspace["_id"]},
        {
            "$push": {"members": new_member},
            "$set": {"updated_at": datetime.now(timezone.utc)}
        }
    )

    return {
        "message": "Member added successfully",
        "member": {
            "user_id": user_id,
            "name": user["name"],
            "email": user["email"],
            "role": "member"
        }
    }


# --------------------------------------------------
# LIST MEMBERS
# --------------------------------------------------

@router.get("/{workspace_id}/members")
async def get_members(
    workspace_id: str,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    require_member(workspace, str(current_user["_id"]))

    members = []

    for member in workspace.get("members", []):
        user = await database["User"].find_one(
            {"_id": ObjectId(member["user_id"])},
            {"name": 1, "email": 1}
        )

        if user:
            members.append({
                "user_id": member["user_id"],
                "name": user["name"],
                "email": user["email"],
                "role": member["role"],
                "joined_at": member["joined_at"]
            })

    return members


# --------------------------------------------------
# CHANGE MEMBER ROLE
# --------------------------------------------------

@router.patch("/{workspace_id}/members/{user_id}/role")
async def change_member_role(
    workspace_id: str,
    user_id: str,
    role_data: MemberRoleUpdate,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    # Only owner can change roles
    require_owner(workspace, str(current_user["_id"]))

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID"
        )

    member = get_member(workspace, user_id)

    if not member:
        raise HTTPException(
            status_code=404,
            detail="Workspace member not found"
        )

    if member["role"] == "owner":
        raise HTTPException(
            status_code=400,
            detail="Owner role cannot be changed"
        )

    await database["Workspace"].update_one(
        {
            "_id": workspace["_id"],
            "members.user_id": user_id
        },
        {
            "$set": {
                "members.$.role": role_data.role,
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )

    return {
        "message": "Member role updated successfully",
        "user_id": user_id,
        "new_role": role_data.role
    }


# --------------------------------------------------
# REMOVE MEMBER
# --------------------------------------------------

@router.delete("/{workspace_id}/members/{user_id}")
async def remove_member(
    workspace_id: str,
    user_id: str,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    requester = require_admin(
        workspace,
        str(current_user["_id"])
    )

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID"
        )

    member = get_member(workspace, user_id)

    if not member:
        raise HTTPException(
            status_code=404,
            detail="Workspace member not found"
        )

    if member["role"] == "owner":
        raise HTTPException(
            status_code=400,
            detail="Workspace owner cannot be removed"
        )

    # Admins can remove regular members only.
    # Only the owner can remove another admin.
    if requester["role"] == "admin" and member["role"] == "admin":
        raise HTTPException(
            status_code=403,
            detail="Admins cannot remove other admins"
        )

    await database["Workspace"].update_one(
        {"_id": workspace["_id"]},
        {
            "$pull": {"members": {"user_id": user_id}},
            "$set": {"updated_at": datetime.now(timezone.utc)}
        }
    )

    return {
        "message": "Member removed successfully"
    }


# --------------------------------------------------
# GET WORKSPACE PROJECTS
# --------------------------------------------------

@router.get("/{workspace_id}/projects")
async def get_workspace_projects(
    workspace_id: str,
    current_user=Depends(get_current_user)
):
    workspace = await get_workspace_or_404(workspace_id)

    require_member(workspace, str(current_user["_id"]))

    projects = await database["Project"].find(
        {"workspace_id": workspace_id}
    ).to_list(length=1000)

    result = []

    for project in projects:
        project["id"] = str(project["_id"])
        project.pop("_id", None)
        result.append(project)

    return result
