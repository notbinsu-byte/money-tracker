from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import Response
from contextlib import asynccontextmanager
import os

from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models import Category, Transaction, Budget, RecurringTransaction, CurrencyRate, SavingsGoal, Investment

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Auto-generate recurring transactions on startup
    from app.services.recurring_service import generate_recurring_transactions
    db = SessionLocal()
    try:
        count = generate_recurring_transactions(db)
        if count:
            print(f"Generated {count} recurring transaction(s)")
    finally:
        db.close()
    yield

app = FastAPI(title=settings.APP_NAME, lifespan=lifespan, docs_url=None, redoc_url=None)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response

app_dir = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(app_dir, "static")), name="static")

# Register API routers
from app.routers import categories, transactions, budgets, recurring, reports, csv_io, currencies, pages, ai_chat, savings_goals, investments
app.include_router(pages.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(budgets.router)
app.include_router(recurring.router)
app.include_router(reports.router)
app.include_router(csv_io.router)
app.include_router(currencies.router)
app.include_router(ai_chat.router)
app.include_router(savings_goals.router)
app.include_router(investments.router)
