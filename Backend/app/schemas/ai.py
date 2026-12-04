from pydantic import BaseModel, Field
from typing import Optional


class AIAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    project_id: Optional[str] = None


class AIAskResponse(BaseModel):
    answer: str
    model: str