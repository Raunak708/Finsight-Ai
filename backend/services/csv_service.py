import io
import math
import uuid
from typing import Dict, List, Tuple

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models import Transaction
from schemas import UploadResponse
from services.anomaly_service import detect_anomalies
from services.categorisation_service import categorise_batch

REQUIRED_COLUMNS = {"date", "description", "amount"}


def _parse_amount(raw_value, row_num: int) -> float:
    """Parse numeric amount, allowing optional '$' and ',' formatting."""
    if pd.isna(raw_value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Row {row_num}: 'amount' is missing.",
        )

    if isinstance(raw_value, (int, float)):
        val = float(raw_value)
    else:
        cleaned = str(raw_value).strip().replace("$", "").replace(",", "")
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Row {row_num}: 'amount' cannot be empty.",
            )
        try:
            val = float(cleaned)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Row {row_num}: Invalid numeric amount '{raw_value}'.",
            )

    if not math.isfinite(val) or val == 0.0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Row {row_num}: 'amount' must be a non-zero finite number.",
        )
    return val


def _parse_date(raw_value, row_num: int):
    """Parse date value into a Python date object."""
    if pd.isna(raw_value) or not str(raw_value).strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Row {row_num}: 'date' is missing.",
        )

    parsed = pd.to_datetime(str(raw_value).strip(), errors="coerce")
    if pd.isna(parsed):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Row {row_num}: Invalid date format '{raw_value}'. Use YYYY-MM-DD (e.g., 2026-10-15).",
        )
    return parsed.date()


def process_csv_upload(
    file_bytes: bytes,
    filename: str,
    db: Session,
    replace_existing: bool = False,
) -> UploadResponse:
    """
    Validate, parse, categorise, persist, and run anomaly detection on an uploaded CSV file.
    """
    if not filename or not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Please upload a .csv file.",
        )

    if not file_bytes or not file_bytes.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded CSV file is empty.",
        )

    try:
        decoded = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to decode CSV file. Please save it using UTF-8 encoding.",
        )

    try:
        df = pd.read_csv(io.StringIO(decoded))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed CSV file: {exc}",
        )

    if df.empty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file contains headers but no transaction rows.",
        )

    # Normalize column headers
    df.columns = [str(col).strip().lower() for col in df.columns]
    missing_cols = sorted(REQUIRED_COLUMNS - set(df.columns))
    if missing_cols:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Missing required CSV column(s): {', '.join(missing_cols)}. "
                "Required columns are: date, description, amount (and optional: type)."
            ),
        )

    has_type_col = "type" in df.columns
    parsed_rows: List[dict] = []
    batch_inputs: List[Tuple[str, str]] = []

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # Account for 1-based indexing + header row
        tx_date = _parse_date(row["date"], row_num)

        raw_desc = row["description"]
        if pd.isna(raw_desc) or not str(raw_desc).strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Row {row_num}: 'description' cannot be empty.",
            )
        description = str(raw_desc).strip()[:255]

        raw_amount = _parse_amount(row["amount"], row_num)

        tx_type = None
        if has_type_col and not pd.isna(row["type"]) and str(row["type"]).strip():
            candidate_type = str(row["type"]).strip().lower()
            if candidate_type not in {"income", "expense"}:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Row {row_num}: Invalid type '{row['type']}'. Must be 'income' or 'expense'.",
                )
            tx_type = candidate_type
        else:
            tx_type = "income" if raw_amount > 0 else "expense"

        normalized_amount = abs(raw_amount) if tx_type == "income" else -abs(raw_amount)

        parsed_rows.append(
            {
                "date": tx_date,
                "description": description,
                "amount": round(normalized_amount, 2),
                "type": tx_type,
            }
        )
        batch_inputs.append((description, tx_type))

    categories = categorise_batch(batch_inputs)
    batch_id = uuid.uuid4().hex[:12]

    if replace_existing:
        db.query(Transaction).delete()
        db.commit()

    categories_summary: Dict[str, int] = {}
    new_records: List[Transaction] = []
    for row_data, category in zip(parsed_rows, categories):
        categories_summary[category] = categories_summary.get(category, 0) + 1
        new_records.append(
            Transaction(
                date=row_data["date"],
                description=row_data["description"],
                amount=row_data["amount"],
                type=row_data["type"],
                category=category,
                is_anomaly=False,
                anomaly_reason=None,
                anomaly_verified=False,
                upload_batch_id=batch_id,
            )
        )

    db.add_all(new_records)
    db.commit()

    active_anomalies = detect_anomalies(db)
    batch_anomalies = (
        db.query(Transaction)
        .filter(Transaction.upload_batch_id == batch_id, Transaction.is_anomaly.is_(True))
        .count()
    )

    return UploadResponse(
        message=f"Successfully imported {len(new_records)} transactions.",
        upload_batch_id=batch_id,
        inserted_count=len(new_records),
        anomalies_detected=batch_anomalies if batch_anomalies else active_anomalies,
        categories_summary=categories_summary,
    )
