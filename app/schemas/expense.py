from datetime import datetime

from pydantic import BaseModel, Field


class ExpenseCreate(BaseModel):
    employee_id: str = Field(min_length=2, max_length=60)
    department: str = Field(min_length=2, max_length=80)
    amount: float = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    description: str = Field(min_length=5, max_length=500)
    idempotency_key: str = Field(min_length=8, max_length=120)


class DecisionRequest(BaseModel):
    actor_id: str
    actor_role: str
    action: str = Field(pattern="^(submit|approve|reject|request_changes)$")
    comment: str | None = None


class WorkflowEventResponse(BaseModel):
    id: str
    actor_id: str
    actor_role: str
    action: str
    from_status: str
    to_status: str
    comment: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ExpenseResponse(BaseModel):
    id: str
    employee_id: str
    department: str
    amount: float
    currency: str
    description: str
    status: str
    current_approver_role: str | None
    risk_score: float
    idempotency_key: str
    created_at: datetime
    updated_at: datetime
    events: list[WorkflowEventResponse] = []

    model_config = {"from_attributes": True}


class PaginatedExpenses(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[ExpenseResponse]
