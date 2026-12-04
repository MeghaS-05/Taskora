from datetime import date, datetime, timedelta, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.db.mongodb import database
from app.dependencies.auth import get_current_user


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


def parse_date(value):
    """Convert stored date values into Python date objects."""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None

    return None


def serialize_datetime(value):
    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, date):
        return value.isoformat()

    return value


@router.get("/overview")
async def get_dashboard_overview(
    current_user: dict = Depends(get_current_user)
):
    user_id = str(current_user["_id"])

    # 1. Get workspaces accessible to the logged-in user
    workspaces = await database["Workspace"].find(
        {"members.user_id": user_id}
    ).to_list(length=100)

    if not workspaces:
        raise HTTPException(
            status_code=404,
            detail="You don't belong to any workspace."
        )

    workspace_ids = [
        str(workspace["_id"]) for workspace in workspaces
    ]

    # 2. Get all projects in those workspaces
    projects = await database["Project"].find(
        {"workspace_id": {"$in": workspace_ids}}
    ).to_list(length=500)

    project_ids = [str(project["_id"]) for project in projects]

    # 3. Get all tasks belonging to those projects
    tasks = []

    if project_ids:
        tasks = await database["Task"].find(
            {"project_id": {"$in": project_ids}}
        ).to_list(length=2000)

    # 4. Calculate task statistics
    total_tasks = len(tasks)

    completed_tasks = [
        task for task in tasks
        if task.get("status") == "done"
    ]

    in_progress_tasks = [
        task for task in tasks
        if task.get("status") == "in_progress"
    ]

    pending_tasks = [
        task for task in tasks
        if task.get("status") == "todo"
    ]

    today = date.today()
    next_seven_days = today + timedelta(days=7)

    overdue_tasks = []
    upcoming_deadlines = []

    for task in tasks:
        due_date = parse_date(task.get("due_date"))

        if not due_date or task.get("status") == "done":
            continue

        if due_date < today:
            overdue_tasks.append(task)

        elif today <= due_date <= next_seven_days:
            upcoming_deadlines.append(task)

    # 5. Calculate project progress
    project_progress = []

    for project in projects:
        project_id = str(project["_id"])

        project_tasks = [
            task for task in tasks
            if task.get("project_id") == project_id
        ]

        project_total = len(project_tasks)

        project_completed = sum(
            1 for task in project_tasks
            if task.get("status") == "done"
        )

        progress = (
            round((project_completed / project_total) * 100, 2)
            if project_total else 0
        )

        project_progress.append({
            "project_id": project_id,
            "name": project.get("name"),
            "status": project.get("status"),
            "total_tasks": project_total,
            "completed_tasks": project_completed,
            "progress_percentage": progress,
            "due_date": project.get("due_date")
        })

    # 6. Build team workload analytics
    member_ids = set()

    for workspace in workspaces:
        for member in workspace.get("members", []):
            if member.get("user_id"):
                member_ids.add(member["user_id"])

    valid_member_object_ids = [
        ObjectId(member_id)
        for member_id in member_ids
        if ObjectId.is_valid(member_id)
    ]

    users = await database["User"].find(
        {"_id": {"$in": valid_member_object_ids}},
        {"name": 1, "email": 1}
    ).to_list(length=500)

    user_map = {
        str(user["_id"]): user
        for user in users
    }

    team_workload = []

    for member_id in member_ids:
        user = user_map.get(member_id, {})

        assigned_tasks = [
            task for task in tasks
            if member_id in task.get(
                "assignee_ids",
                [task.get("assigned_to")]
                if task.get("assigned_to") else []
            )
        ]

        team_workload.append({
            "user_id": member_id,
            "name": user.get("name", "Unknown"),
            "email": user.get("email"),
            "total_assigned": len(assigned_tasks),
            "completed": sum(
                1 for task in assigned_tasks
                if task.get("status") == "done"
            ),
            "in_progress": sum(
                1 for task in assigned_tasks
                if task.get("status") == "in_progress"
            ),
            "pending": sum(
                1 for task in assigned_tasks
                if task.get("status") == "todo"
            )
        })

    # 7. Upcoming deadlines
    upcoming_deadlines.sort(
        key=lambda task: parse_date(task.get("due_date"))
    )

    upcoming_deadline_data = [
        {
            "task_id": str(task["_id"]),
            "title": task.get("title"),
            "due_date": task.get("due_date"),
            "status": task.get("status"),
            "project_id": task.get("project_id")
        }
        for task in upcoming_deadlines
    ]

    # 8. Recent activity
    task_ids = [str(task["_id"]) for task in tasks]

    recent_activity = []

    if task_ids:
        activities = await database["Activity"].find(
            {"task_id": {"$in": task_ids}}
        ).sort(
            "created_at", -1
        ).to_list(length=10)

        task_map = {
            str(task["_id"]): task
            for task in tasks
        }

        for activity in activities:
            activity_task = task_map.get(
                activity.get("task_id"), {}
            )

            actor = user_map.get(
                activity.get("user_id"), {}
            )

            recent_activity.append({
                "activity_id": str(activity["_id"]),
                "task_id": activity.get("task_id"),
                "task_title": activity_task.get("title"),
                "user_id": activity.get("user_id"),
                "user_name": actor.get("name", "Unknown"),
                "action": activity.get("action"),
                "details": activity.get("details"),
                "created_at": serialize_datetime(
                    activity.get("created_at")
                )
            })

    # 9. Final dashboard response
    return {
        "summary": {
            "total_projects": len(projects),
            "total_tasks": total_tasks,
            "completed_tasks": len(completed_tasks),
            "pending_tasks": len(pending_tasks),
            "in_progress_tasks": len(in_progress_tasks),
            "overdue_tasks": len(overdue_tasks),
            "unassigned_tasks": sum(
                1 for task in tasks
                if not task.get("assignee_ids")
                and not task.get("assigned_to")
            )
        },

        "task_status_chart": [
            {
                "status": "todo",
                "count": len(pending_tasks)
            },
            {
                "status": "in_progress",
                "count": len(in_progress_tasks)
            },
            {
                "status": "done",
                "count": len(completed_tasks)
            }
        ],

        "project_progress": project_progress,

        "team_workload": team_workload,

        "overdue": {
            "count": len(overdue_tasks),
            "tasks": [
                {
                    "task_id": str(task["_id"]),
                    "title": task.get("title"),
                    "due_date": task.get("due_date"),
                    "status": task.get("status"),
                    "project_id": task.get("project_id")
                }
                for task in overdue_tasks
            ]
        },

        "upcoming_deadlines": upcoming_deadline_data,

        "recent_activity": recent_activity
    }