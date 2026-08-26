from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
import os

router = APIRouter(tags=["pages"])

app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates")
templates = Jinja2Templates(directory=os.path.abspath(templates_dir))

@router.get("/")
async def dashboard(request: Request):
    return templates.TemplateResponse(request, "dashboard.html")

@router.get("/transactions")
async def transactions_page(request: Request):
    return templates.TemplateResponse(request, "transactions.html")

@router.get("/categories")
async def categories_page(request: Request):
    return templates.TemplateResponse(request, "categories.html")

@router.get("/budgets")
async def budgets_page(request: Request):
    return templates.TemplateResponse(request, "budgets.html")

@router.get("/recurring")
async def recurring_page(request: Request):
    return templates.TemplateResponse(request, "recurring.html")

@router.get("/reports")
async def reports_page(request: Request):
    return templates.TemplateResponse(request, "reports.html")

@router.get("/import-export")
async def import_export_page(request: Request):
    return templates.TemplateResponse(request, "import_export.html")

@router.get("/savings-goals")
async def savings_goals_page(request: Request):
    return templates.TemplateResponse(request, "savings_goals.html")

@router.get("/investments")
async def investments_page(request: Request):
    return templates.TemplateResponse(request, "investments.html")

@router.get("/ai-chat")
async def ai_chat_page(request: Request):
    return templates.TemplateResponse(request, "ai_chat.html")
