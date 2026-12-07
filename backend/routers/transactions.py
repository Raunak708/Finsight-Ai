from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from database import get_db
from models import Transaction
from schemas import (
    TransactionListResponse,
    TransactionOut,
    TransactionUpdate,
    UploadResponse,
    VALID_CATEGORIES,
)
from services.anomaly_service import detect_anomalies
from services.csv_service import process_csv_upload

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])

SAMPLE_CSV_PATH = Path(__file__).resolve().parent.parent.parent / "sample_data" / "sample_transactions.csv"


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_transactions_csv(
    file: UploadFile = File(...),
    replace_existing: bool = Query(False, description="Replace existing transactions before import"),
    db: Session = Depends(get_db),
):
    """Upload a CSV file containing financial transactions."""
    content = await file.read()
    return process_csv_upload(
        file_bytes=content,
        filename=file.filename or "",
        db=db,
        replace_existing=replace_existing,
    )


@router.post("/load-sample", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
def load_sample_transactions(
    replace_existing: bool = Query(True, description="Replace existing transactions with sample dataset"),
    db: Session = Depends(get_db),
):
    """Load the bundled 60-row sample_transactions.csv dataset for immediate demo/testing."""
    if not SAMPLE_CSV_PATH.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sample dataset file was not found on the server.",
        )
    content = SAMPLE_CSV_PATH.read_bytes()
    return process_csv_upload(
        file_bytes=content,
        filename="sample_transactions.csv",
        db=db,
        replace_existing=replace_existing,
    )


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    category: Optional[str] = Query(None, description="Filter by category"),
    month: Optional[str] = Query(None, description="Filter by month in YYYY-MM format"),
    type: Optional[str] = Query(None, description="Filter by transaction type: income or expense"),
    is_anomaly: Optional[bool] = Query(None, description="Filter by anomaly boolean flag"),
    anomaly_status: Optional[str] = Query(
        None,
        description="Filter by anomaly review status: all, active, verified, normal",
    ),
    search: Optional[str] = Query(None, description="Search in description or anomaly reason"),
    db: Session = Depends(get_db),
):
    """List transactions with optional filters for category, month, type, anomaly status, and search."""
    query = db.query(Transaction)

    if category and category.lower() != "all":
        query = query.filter(Transaction.category == category)

    if type and type.lower() in {"income", "expense"}:
        query = query.filter(Transaction.type == type.lower())

    if month and month.lower() != "all":
        try:
            year_str, month_str = month.split("-")
            year_num, month_num = int(year_str), int(month_str)
            start_date = date(year_num, month_num, 1)
            end_date = date(year_num + 1, 1, 1) if month_num == 12 else date(year_num, month_num + 1, 1)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid 'month' filter format. Use YYYY-MM (e.g., 2026-10).",
            )
        query = query.filter(Transaction.date >= start_date, Transaction.date < end_date)

    if is_anomaly is not None:
        query = query.filter(Transaction.is_anomaly.is_(is_anomaly))

    if anomaly_status and anomaly_status.lower() != "all":
        status_norm = anomaly_status.lower()
        if status_norm == "active":
            query = query.filter(
                Transaction.is_anomaly.is_(True),
                Transaction.anomaly_verified.is_(False),
            )
        elif status_norm == "verified":
            query = query.filter(
                Transaction.is_anomaly.is_(True),
                Transaction.anomaly_verified.is_(True),
            )
        elif status_norm == "normal":
            query = query.filter(Transaction.is_anomaly.is_(False))

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Transaction.description.ilike(pattern),
                Transaction.anomaly_reason.ilike(pattern),
            )
        )

    items = query.order_by(Transaction.date.desc(), Transaction.id.desc()).all()

    all_dates = db.query(Transaction.date).all()
    available_months = sorted({d[0].strftime("%Y-%m") for d in all_dates}, reverse=True)

    return TransactionListResponse(
        items=[TransactionOut.model_validate(item) for item in items],
        total=len(items),
        available_months=available_months,
        categories=VALID_CATEGORIES,
    )


@router.patch("/{transaction_id}", response_model=TransactionOut)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
):
    """Manually correct a transaction's category or verify/dismiss an anomaly alert."""
    tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not tx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with id {transaction_id} not found.",
        )

    category_changed = False
    if payload.category is not None and payload.category != tx.category:
        tx.category = payload.category
        category_changed = True

    if payload.anomaly_verified is not None:
        tx.anomaly_verified = payload.anomaly_verified

    if payload.is_anomaly is not None:
        tx.is_anomaly = payload.is_anomaly
        if not payload.is_anomaly:
            tx.anomaly_reason = None
            tx.anomaly_verified = False

    db.commit()
    db.refresh(tx)

    if category_changed:
        detect_anomalies(db)
        db.refresh(tx)

    return TransactionOut.model_validate(tx)
