from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException
from app.config import settings
from app.models.investment import Investment
from app.schemas.investment import InvestmentCreate, InvestmentUpdate, ALLOWED_TYPES

# Coalesce NULL currency to the app base currency for consistent grouping/filtering
_inv_currency = func.coalesce(Investment.currency, settings.BASE_CURRENCY)


def _validate_type(value):
    if value is not None and value not in ALLOWED_TYPES:
        raise HTTPException(
            400, f"Invalid investment type. Allowed: {', '.join(ALLOWED_TYPES)}"
        )


def list_investments(db: Session, type: str | None = None, currency: str | None = None) -> list[Investment]:
    query = db.query(Investment)
    if type:
        query = query.filter(Investment.investment_type == type)
    if currency:
        query = query.filter(_inv_currency == currency)
    return query.order_by(Investment.created_at.desc()).all()


def get_investment(db: Session, investment_id: int) -> Investment | None:
    return db.query(Investment).filter(Investment.id == investment_id).first()


def create_investment(db: Session, data: InvestmentCreate) -> Investment:
    _validate_type(data.investment_type)
    inv = Investment(**data.model_dump())
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


def update_investment(db: Session, investment_id: int, data: InvestmentUpdate) -> Investment | None:
    inv = get_investment(db, investment_id)
    if not inv:
        return None
    update_data = data.model_dump(exclude_unset=True)
    if "investment_type" in update_data:
        _validate_type(update_data["investment_type"])
    for key, value in update_data.items():
        setattr(inv, key, value)
    db.commit()
    db.refresh(inv)
    return inv


def delete_investment(db: Session, investment_id: int) -> bool:
    inv = get_investment(db, investment_id)
    if not inv:
        return False
    db.delete(inv)
    db.commit()
    return True


def get_investments_summary(db: Session) -> dict:
    """Total value grouped by currency, with a by-type breakdown within each currency."""
    rows = (
        db.query(
            _inv_currency.label("currency"),
            Investment.investment_type.label("type"),
            func.sum(Investment.current_value).label("total"),
            func.count(Investment.id).label("count"),
        )
        .group_by(_inv_currency, Investment.investment_type)
        .all()
    )
    summary: dict[str, dict] = {}
    for r in rows:
        c = r.currency or settings.BASE_CURRENCY
        t = r.type or "Other"
        bucket = summary.setdefault(c, {"total": 0.0, "by_type": {}, "count": 0})
        amount = float(r.total or 0)
        bucket["total"] += amount
        bucket["count"] += int(r.count or 0)
        bucket["by_type"][t] = bucket["by_type"].get(t, 0.0) + amount
    # Round for clean JSON
    for bucket in summary.values():
        bucket["total"] = round(bucket["total"], 2)
        bucket["by_type"] = {k: round(v, 2) for k, v in bucket["by_type"].items()}
    return summary
