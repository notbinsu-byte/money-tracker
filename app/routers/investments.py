from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.investment import Investment
from app.schemas.investment import (
    InvestmentCreate, InvestmentUpdate, InvestmentResponse, ALLOWED_TYPES,
)

router = APIRouter(prefix="/api/v1/investments", tags=["investments"])


def _to_response(inv: Investment) -> InvestmentResponse:
    return InvestmentResponse(
        id=inv.id,
        name=inv.name,
        investment_type=inv.investment_type or "Other",
        current_value=inv.current_value,
        currency=inv.currency or "USD",
        institution=inv.institution,
        icon=inv.icon or "📈",
        color=inv.color or "#8862f0",
        notes=inv.notes,
    )


def _validate_type(value):
    if value is not None and value not in ALLOWED_TYPES:
        raise HTTPException(
            400, f"Invalid investment type. Allowed: {', '.join(ALLOWED_TYPES)}"
        )


@router.get("", response_model=list[InvestmentResponse])
def list_investments(
    type: str | None = Query(None),
    currency: str | None = Query(None, pattern="^[A-Z]{3}$"),
    db: Session = Depends(get_db),
):
    query = db.query(Investment)
    if type:
        query = query.filter(Investment.investment_type == type)
    if currency:
        query = query.filter(func.coalesce(Investment.currency, "USD") == currency)
    investments = query.order_by(Investment.created_at.desc()).all()
    return [_to_response(i) for i in investments]


@router.get("/summary")
def investments_summary(db: Session = Depends(get_db)):
    """Total value grouped by currency, with a by-type breakdown within each currency."""
    cur = func.coalesce(Investment.currency, "USD")
    rows = (
        db.query(
            cur.label("currency"),
            Investment.investment_type.label("type"),
            func.sum(Investment.current_value).label("total"),
            func.count(Investment.id).label("count"),
        )
        .group_by(cur, Investment.investment_type)
        .all()
    )
    summary: dict[str, dict] = {}
    for r in rows:
        c = r.currency or "USD"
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


@router.post("", response_model=InvestmentResponse, status_code=201)
def create_investment(data: InvestmentCreate, db: Session = Depends(get_db)):
    _validate_type(data.investment_type)
    inv = Investment(**data.model_dump())
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return _to_response(inv)


@router.get("/{investment_id}", response_model=InvestmentResponse)
def get_investment(investment_id: int, db: Session = Depends(get_db)):
    inv = db.query(Investment).filter(Investment.id == investment_id).first()
    if not inv:
        raise HTTPException(404, "Investment not found")
    return _to_response(inv)


@router.put("/{investment_id}", response_model=InvestmentResponse)
def update_investment(investment_id: int, data: InvestmentUpdate, db: Session = Depends(get_db)):
    inv = db.query(Investment).filter(Investment.id == investment_id).first()
    if not inv:
        raise HTTPException(404, "Investment not found")
    update_data = data.model_dump(exclude_unset=True)
    if "investment_type" in update_data:
        _validate_type(update_data["investment_type"])
    for key, value in update_data.items():
        setattr(inv, key, value)
    db.commit()
    db.refresh(inv)
    return _to_response(inv)


@router.delete("/{investment_id}", status_code=204)
def delete_investment(investment_id: int, db: Session = Depends(get_db)):
    inv = db.query(Investment).filter(Investment.id == investment_id).first()
    if not inv:
        raise HTTPException(404, "Investment not found")
    db.delete(inv)
    db.commit()
