from app.models.expense import ExpenseClaim, WorkflowEvent
from app.repositories.expense_repository import ExpenseRepository
from app.schemas.expense import DecisionRequest, ExpenseCreate


class WorkflowError(ValueError):
    pass


class ExpenseWorkflowService:
    def __init__(self, repository: ExpenseRepository):
        self.repository = repository

    def create_claim(self, payload: ExpenseCreate) -> ExpenseClaim:
        existing = self.repository.get_by_idempotency_key(payload.idempotency_key)
        if existing:
            return existing
        risk_score = self._risk_score(payload.amount, payload.description)
        claim = ExpenseClaim(
            **payload.model_dump(),
            status="draft",
            current_approver_role=None,
            risk_score=risk_score,
        )
        return self.repository.create(claim)

    def decide(self, claim: ExpenseClaim, decision: DecisionRequest) -> ExpenseClaim:
        old_status = claim.status
        new_status, approver = self._transition(claim, decision)
        claim.status = new_status
        claim.current_approver_role = approver
        event = WorkflowEvent(
            claim_id=claim.id,
            actor_id=decision.actor_id,
            actor_role=decision.actor_role,
            action=decision.action,
            from_status=old_status,
            to_status=new_status,
            comment=decision.comment,
        )
        self.repository.add_event(event)
        return self.repository.get(claim.id) or claim

    def _transition(self, claim: ExpenseClaim, decision: DecisionRequest) -> tuple[str, str | None]:
        if decision.action == "submit":
            if claim.status not in {"draft", "changes_requested"}:
                raise WorkflowError("Only draft or changes_requested claims can be submitted")
            return ("pending_manager", "manager")

        if decision.action == "request_changes":
            self._require_role(claim, decision.actor_role)
            return ("changes_requested", None)

        if decision.action == "reject":
            self._require_role(claim, decision.actor_role)
            return ("rejected", None)

        if decision.action == "approve":
            self._require_role(claim, decision.actor_role)
            if claim.status == "pending_manager":
                return ("pending_finance", "finance") if claim.amount >= 1000 or claim.risk_score >= 60 else ("approved", None)
            if claim.status == "pending_finance":
                return ("pending_director", "director") if claim.amount >= 5000 else ("approved", None)
            if claim.status == "pending_director":
                return ("approved", None)
        raise WorkflowError(f"Invalid transition from {claim.status} using action {decision.action}")

    def _require_role(self, claim: ExpenseClaim, role: str) -> None:
        if claim.current_approver_role and claim.current_approver_role != role:
            raise WorkflowError(f"Action requires role {claim.current_approver_role}")

    def _risk_score(self, amount: float, description: str) -> float:
        score = min(amount / 100, 70)
        suspicious_terms = ["cash", "misc", "urgent", "manual"]
        score += sum(8 for term in suspicious_terms if term in description.lower())
        return round(min(score, 100), 2)
