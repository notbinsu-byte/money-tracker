import csv
import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from sqlalchemy.orm import Session
from app.models.transaction import Transaction
from app.models.category import Category
from app.models.investment import Investment
from app.schemas.investment import ALLOWED_TYPES
from app.services.currency_service import get_cached_rate
from app.config import settings

EXPORT_FIELDS = ["date", "type", "amount", "currency", "description", "category", "notes"]

INVESTMENT_FIELDS = ["name", "investment_type", "current_value", "currency", "institution", "notes"]

def _sanitize_csv_field(value: str) -> str:
    """Prevent CSV injection by escaping formula-triggering characters."""
    if not value:
        return value
    # Strip embedded newlines that could inject new rows with formula triggers
    value = value.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    if value[0] in ("=", "+", "-", "@", "\t", "|"):
        return "'" + value
    return value

def export_transactions(db: Session, type: str | None = None) -> str:
    """Export transactions to CSV string."""
    query = db.query(Transaction).order_by(Transaction.date.desc())
    if type:
        query = query.filter(Transaction.type == type)
    transactions = query.all()

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=EXPORT_FIELDS)
    writer.writeheader()
    for t in transactions:
        writer.writerow({
            "date": t.date.isoformat(),
            "type": t.type,
            "amount": str(t.amount),
            "currency": t.currency or settings.BASE_CURRENCY,
            "description": _sanitize_csv_field(t.description),
            "category": _sanitize_csv_field(t.category.name if t.category else ""),
            "notes": _sanitize_csv_field(t.notes or ""),
        })
    return output.getvalue()

def get_csv_template() -> str:
    """Return an empty CSV template."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=EXPORT_FIELDS)
    writer.writeheader()
    writer.writerow({
        "date": "2024-01-15",
        "type": "expense",
        "amount": "29.99",
        "currency": settings.BASE_CURRENCY,
        "description": "Example transaction",
        "category": "Food & Dining",
        "notes": "Optional notes",
    })
    return output.getvalue()

def parse_csv(content: str) -> tuple[list[dict], list[str]]:
    """Parse CSV content and return (rows, errors)."""
    content = content.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(content))
    rows = []
    errors = []
    for i, row in enumerate(reader, start=2):
        line_errors = []
        if not row.get("date"):
            line_errors.append(f"Row {i}: missing date")
        else:
            try:
                datetime.strptime(row["date"].strip(), "%Y-%m-%d")
            except ValueError:
                line_errors.append(f"Row {i}: invalid date format (use YYYY-MM-DD)")
        if row.get("type", "").strip() not in ("expense", "income"):
            line_errors.append(f"Row {i}: type must be 'expense' or 'income'")
        if not row.get("amount"):
            line_errors.append(f"Row {i}: missing amount")
        else:
            try:
                amt = Decimal(row["amount"].strip())
                if amt <= 0:
                    line_errors.append(f"Row {i}: amount must be positive")
            except InvalidOperation:
                line_errors.append(f"Row {i}: invalid amount")
        if not row.get("description", "").strip():
            line_errors.append(f"Row {i}: missing description")

        if line_errors:
            errors.extend(line_errors)
        else:
            rows.append(row)
    return rows, errors

def import_transactions(db: Session, rows: list[dict]) -> int:
    """Import parsed CSV rows as transactions."""
    count = 0
    for row in rows:
        cat_name = row.get("category", "").strip()
        category = db.query(Category).filter(Category.name == cat_name).first()
        if not category:
            category = db.query(Category).filter(
                Category.name == ("Other Expense" if row["type"].strip() == "expense" else "Other Income")
            ).first()

        if not category:
            category = db.query(Category).first()
        if not category:
            raise ValueError("No categories exist in database. Please seed categories first.")

        amount = Decimal(row["amount"].strip())
        currency = row.get("currency", settings.BASE_CURRENCY).strip() or settings.BASE_CURRENCY
        base = settings.BASE_CURRENCY
        if currency != base:
            rate = get_cached_rate(db, base, currency)
            if not rate:
                raise ValueError(
                    f"No exchange rate cached for {base}->{currency}. "
                    "Refresh rates via /api/v1/currencies/refresh and re-import."
                )
            amount_in_base = round(amount / rate, 2)
        else:
            amount_in_base = amount
        t = Transaction(
            type=row["type"].strip(),
            amount=amount,
            currency=currency,
            amount_in_base=amount_in_base,
            description=row["description"].strip(),
            date=datetime.strptime(row["date"].strip(), "%Y-%m-%d").date(),
            category_id=category.id if category else None,
            notes=row.get("notes", "").strip() or None,
        )
        db.add(t)
        count += 1
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise ValueError(f"Database error during import: {str(e)}")
    return count


# ---------- Investments ----------

def export_investments(db: Session) -> str:
    """Export investments to CSV string."""
    investments = db.query(Investment).order_by(Investment.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=INVESTMENT_FIELDS)
    writer.writeheader()
    for inv in investments:
        writer.writerow({
            "name": _sanitize_csv_field(inv.name),
            "investment_type": _sanitize_csv_field(inv.investment_type or "Other"),
            "current_value": str(inv.current_value),
            "currency": inv.currency or settings.BASE_CURRENCY,
            "institution": _sanitize_csv_field(inv.institution or ""),
            "notes": _sanitize_csv_field(inv.notes or ""),
        })
    return output.getvalue()


def get_investment_csv_template() -> str:
    """Return an example CSV template for importing investments."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=INVESTMENT_FIELDS)
    writer.writeheader()
    writer.writerow({
        "name": "Vanguard 500 Index",
        "investment_type": "Mutual Funds",
        "current_value": "12000.50",
        "currency": settings.BASE_CURRENCY,
        "institution": "Vanguard",
        "notes": "Optional notes",
    })
    return output.getvalue()


def parse_investments_csv(content: str) -> tuple[list[dict], list[str]]:
    """Parse investment CSV content and return (rows, errors)."""
    content = content.lstrip("﻿")
    reader = csv.DictReader(io.StringIO(content))
    rows = []
    errors = []
    for i, row in enumerate(reader, start=2):
        line_errors = []
        if not row.get("name", "").strip():
            line_errors.append(f"Row {i}: missing name")
        inv_type = row.get("investment_type", "").strip() or "Other"
        if inv_type not in ALLOWED_TYPES:
            line_errors.append(
                f"Row {i}: invalid investment_type '{inv_type}' (allowed: {', '.join(ALLOWED_TYPES)})"
            )
        if not row.get("current_value"):
            line_errors.append(f"Row {i}: missing current_value")
        else:
            try:
                val = Decimal(row["current_value"].strip())
                if val <= 0:
                    line_errors.append(f"Row {i}: current_value must be positive")
            except InvalidOperation:
                line_errors.append(f"Row {i}: invalid current_value")
        currency = row.get("currency", settings.BASE_CURRENCY).strip().upper() or settings.BASE_CURRENCY
        if len(currency) != 3 or not currency.isalpha():
            line_errors.append(f"Row {i}: currency must be a 3-letter code (e.g. {settings.BASE_CURRENCY})")

        if line_errors:
            errors.extend(line_errors)
        else:
            rows.append(row)
    return rows, errors


def import_investments(db: Session, rows: list[dict]) -> int:
    """Import parsed CSV rows as investments."""
    count = 0
    for row in rows:
        inv_type = row.get("investment_type", "").strip() or "Other"
        inv = Investment(
            name=row["name"].strip(),
            investment_type=inv_type,
            current_value=Decimal(row["current_value"].strip()),
            currency=(row.get("currency", settings.BASE_CURRENCY).strip().upper() or settings.BASE_CURRENCY),
            institution=row.get("institution", "").strip() or None,
            notes=row.get("notes", "").strip() or None,
        )
        db.add(inv)
        count += 1
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise ValueError(f"Database error during import: {str(e)}")
    return count
