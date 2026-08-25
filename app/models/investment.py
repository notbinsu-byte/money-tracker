from sqlalchemy import Column, Integer, String, Numeric, Text, DateTime
from sqlalchemy.sql import func
from app.config import settings
from app.database import Base


class Investment(Base):
    __tablename__ = "investments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    investment_type = Column(String(40), nullable=False, default="Other", server_default="Other")
    current_value = Column(Numeric(12, 2), nullable=False)
    currency = Column(
        String(3),
        default=lambda: settings.BASE_CURRENCY,
        server_default=settings.BASE_CURRENCY,
    )
    institution = Column(String(100), nullable=True)
    icon = Column(String(50), default="📈", server_default="📈")
    color = Column(String(7), default="#8862f0", server_default="#8862f0")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
