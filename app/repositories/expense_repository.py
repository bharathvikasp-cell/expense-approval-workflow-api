from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.expense import ExpenseClaim, WorkflowEvent


class ExpenseRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, claim: ExpenseClaim) -> ExpenseClaim:
        self.db.add(claim)
        self.db.commit()
        self.db.refresh(claim)
        return claim

    def get(self, claim_id: str) -> ExpenseClaim | None:
        stmt = select(ExpenseClaim).options(selectinload(ExpenseClaim.events)).where(ExpenseClaim.id == claim_id)
        return self.db.scalars(stmt).first()

    def get_by_idempotency_key(self, key: str) -> ExpenseClaim | None:
        stmt = select(ExpenseClaim).where(ExpenseClaim.idempotency_key == key)
        return self.db.scalars(stmt).first()

    def list(self, limit: int, offset: int, status: str | None = None) -> tuple[int, list[ExpenseClaim]]:
        query = self.db.query(ExpenseClaim)
        if status:
            query = query.filter(ExpenseClaim.status == status)
        total = query.count()
        items = query.options(selectinload(ExpenseClaim.events)).order_by(ExpenseClaim.created_at.desc()).limit(limit).offset(offset).all()
        return total, items

    def add_event(self, event: WorkflowEvent) -> None:
        self.db.add(event)
        self.db.commit()
