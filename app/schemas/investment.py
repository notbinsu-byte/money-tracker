from pydantic import BaseModel, Field
from typing import Union
from decimal import Decimal
from app.config import settings

# Fixed set of investment types surfaced in the UI dropdown.
ALLOWED_TYPES = [
    "High Yield Savings",
    "Mutual Funds",
    "Stocks",
    "Bonds",
    "Crypto",
    "Property",
    "Other",
]


class InvestmentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    investment_type: str = Field(default="Other", max_length=40)
    current_value: Decimal = Field(..., gt=0)
    currency: str = Field(default=settings.BASE_CURRENCY, pattern="^[A-Z]{3}$")
    institution: Union[str, None] = Field(None, max_length=100)
    icon: str = Field(default="📈", max_length=50)
    color: str = Field(default="#8862f0", pattern="^#[0-9a-fA-F]{6}$")
    notes: Union[str, None] = Field(None, max_length=500)


class InvestmentCreate(InvestmentBase):
    pass


class InvestmentUpdate(BaseModel):
    name: Union[str, None] = Field(None, min_length=1, max_length=100)
    investment_type: Union[str, None] = Field(None, max_length=40)
    current_value: Union[Decimal, None] = Field(None, gt=0)
    currency: Union[str, None] = Field(None, pattern="^[A-Z]{3}$")
    institution: Union[str, None] = Field(None, max_length=100)
    icon: Union[str, None] = Field(None, max_length=50)
    color: Union[str, None] = Field(None, pattern="^#[0-9a-fA-F]{6}$")
    notes: Union[str, None] = Field(None, max_length=500)


class InvestmentResponse(InvestmentBase):
    id: int

    model_config = {"from_attributes": True}
