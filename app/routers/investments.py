from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.investment import Investment
from app.schemas.investment import InvestmentCreate, InvestmentUpdate, InvestmentResponse
from app.services import investment_service

router = APIRouter(prefix="/api/v1/investments", tags=["investments"])


def _to_response(inv: Investment) -> InvestmentResponse:
    return InvestmentResponse(
        id=inv.id,
        name=inv.name,
        investment_type=inv.investment_type or "Other",
        current_value=inv.current_value,
        currency=inv.currency or settings.BASE_CURRENCY,
        institution=inv.institution,
        icon=inv.icon or "📈",
        color=inv.color or "#8862f0",
        notes=inv.notes,
    )


@router.get("", response_model=list[InvestmentResponse])
def list_investments(
    type: str | None = Query(None),
    currency: str | None = Query(None, pattern="^[A-Z]{3}$"),
    db: Session = Depends(get_db),
):
    investments = investment_service.list_investments(db, type=type, currency=currency)
    return [_to_response(i) for i in investments]


@router.get("/summary")
def investments_summary(db: Session = Depends(get_db)):
    """Total value grouped by currency, with a by-type breakdown within each currency."""
    return investment_service.get_investments_summary(db)


@router.post("", response_model=InvestmentResponse, status_code=201)
def create_investment(data: InvestmentCreate, db: Session = Depends(get_db)):
    inv = investment_service.create_investment(db, data)
    return _to_response(inv)


@router.get("/{investment_id}", response_model=InvestmentResponse)
def get_investment(investment_id: int, db: Session = Depends(get_db)):
    inv = investment_service.get_investment(db, investment_id)
    if not inv:
        raise HTTPException(404, "Investment not found")
    return _to_response(inv)


@router.put("/{investment_id}", response_model=InvestmentResponse)
def update_investment(investment_id: int, data: InvestmentUpdate, db: Session = Depends(get_db)):
    inv = investment_service.update_investment(db, investment_id, data)
    if not inv:
        raise HTTPException(404, "Investment not found")
    return _to_response(inv)


@router.delete("/{investment_id}", status_code=204)
def delete_investment(investment_id: int, db: Session = Depends(get_db)):
    deleted = investment_service.delete_investment(db, investment_id)
    if not deleted:
        raise HTTPException(404, "Investment not found")
