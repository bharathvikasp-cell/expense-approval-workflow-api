from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.expense_repository import ExpenseRepository
from app.schemas.expense import DecisionRequest, ExpenseCreate, ExpenseResponse, PaginatedExpenses
from app.services.workflow import ExpenseWorkflowService, WorkflowError

router = APIRouter(prefix="/expenses", tags=["Expense Workflow"])


def service(db: Session) -> ExpenseWorkflowService:
    return ExpenseWorkflowService(ExpenseRepository(db))


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED, summary="Create an expense claim")
def create_expense(payload: ExpenseCreate, db: Session = Depends(get_db)) -> ExpenseResponse:
    return service(db).create_claim(payload)


@router.get("", response_model=PaginatedExpenses, summary="List expense claims")
def list_expenses(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status_filter: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedExpenses:
    total, items = ExpenseRepository(db).list(limit, offset, status_filter)
    return PaginatedExpenses(total=total, limit=limit, offset=offset, items=items)


@router.get("/{claim_id}", response_model=ExpenseResponse, summary="Get expense claim")
def get_expense(claim_id: str, db: Session = Depends(get_db)) -> ExpenseResponse:
    claim = ExpenseRepository(db).get(claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Expense claim not found")
    return claim


@router.post("/{claim_id}/decisions", response_model=ExpenseResponse, summary="Submit approval workflow decision")
def decide(claim_id: str, payload: DecisionRequest, db: Session = Depends(get_db)) -> ExpenseResponse:
    repo = ExpenseRepository(db)
    claim = repo.get(claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Expense claim not found")
    try:
        return ExpenseWorkflowService(repo).decide(claim, payload)
    except WorkflowError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
