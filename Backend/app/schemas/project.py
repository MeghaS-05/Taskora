from pydantic import BaseModel, Field
from typing import Optional
from datetime import date
from enum import Enum

class ProjectStatus(str, Enum):
    PLANNING="planning"
    ACTIVE="active"
    ON_HOLD="on_hold"
    COMPLETED="completed"

class ProjectCreate(BaseModel):
    name:str = Field(
        ...,
        min_length=3,
        max_length=100
    )

    description: Optional[str] = None
    status: ProjectStatus = ProjectStatus.PLANNING
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class ProjectUpdate(BaseModel):
    name:str = Field(
        ...,
        min_length=3,
        max_length=100
    )
    description: Optional[str] = None
    status: ProjectStatus = ProjectStatus.PLANNING
    start_date: Optional[date] = None
    end_date: Optional[date] = None