from app.repositories.expense_repository import ExpenseRepository
from app.schemas.expense import DecisionRequest, ExpenseCreate
from app.services.workflow import ExpenseWorkflowService


def test_expense_claim_moves_through_manager_and_finance(db_session):
    service = ExpenseWorkflowService(ExpenseRepository(db_session))
    claim = service.create_claim(
        ExpenseCreate(
            employee_id="E100",
            department="Operations",
            amount=2500,
            description="Client travel reimbursement",
            idempotency_key="workflow-key-1",
        )
    )

    claim = service.decide(claim, DecisionRequest(actor_id="E100", actor_role="employee", action="submit"))
    assert claim.status == "pending_manager"

    claim = service.decide(claim, DecisionRequest(actor_id="M1", actor_role="manager", action="approve"))
    assert claim.status == "pending_finance"

    claim = service.decide(claim, DecisionRequest(actor_id="F1", actor_role="finance", action="approve"))
    assert claim.status == "approved"
