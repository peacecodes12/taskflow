from datetime import date
from typing import Optional
import uuid
from pydantic import BaseModel, field_validator, model_validator
from enum import Enum


class TaskStatus(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class TaskPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class CreateTaskRequest(BaseModel):
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    assignee_id: Optional[uuid.UUID] = None
    due_date: Optional[date] = None

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Title must not be blank")
        return v.strip()

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, v: Optional[date]) -> Optional[date]:
        if v is None:
            return v

        if v <= date.today():
            raise ValueError("due_date must be greater than today")

        return v

class UpdateTaskRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assignee_id: Optional[uuid.UUID] = None
    due_date: Optional[date] = None

    @model_validator(mode="after")
    def at_least_one_field(self):
        fields = [self.title, self.description, self.status, self.priority, self.assignee_id, self.due_date]
        if all(f is None for f in fields):
            raise ValueError("Provide at least one field to update")
        return self

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, v: Optional[date]) -> Optional[date]:
        if v is None:
            return v

        if v <= date.today():
            raise ValueError("due_date must be greater than today")

        return v
