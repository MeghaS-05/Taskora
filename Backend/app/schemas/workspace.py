from pydantic import BaseModel, Field
from typing import Optional, Literal

WorkspaceRole = Literal["owner","admin","member"]

class WorkspaceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None

class WorkspaceUpdate(BaseModel):
    name: str = Field(..., min_length=2,max_length=100)
    description: Optional[str] = None

class MemberAdd(BaseModel):
    email: str

class MemberRoleUpdate(BaseModel):
    role: Literal["admin","member"]