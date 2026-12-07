import csv
import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.orm import Session

from database import get_db
from models import Transaction
from services.analytics_service import get_analytics_summary

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/export")
def export_financial_report(
    format: str = Query("csv", pattern="^(csv|json)$", description="Export format: csv or json"),
    db: Session = Depends(get_db),
):
    """Export a clean financial summary report in CSV or structured JSON format."""
    summary = get_analytics_summary(db)
    transactions = (
        db.query(Transaction)
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .all()
    )
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if format == "json":
        payload = {
            "report_title": "FinSight AI Financial Summary Report",
            "generated_at": generated_at,
            "summary": summary.model_dump(),
            "transactions": [
                {
                    "id": tx.id,
                    "date": tx.date.isoformat(),
                    "description": tx.description,
                    "amount": tx.amount,
                    "type": tx.type,
                    "category": tx.category,
                    "is_anomaly": tx.is_anomaly,
                    "anomaly_verified": tx.anomaly_verified,
                    "anomaly_reason": tx.anomaly_reason,
                }
                for tx in transactions
            ],
        }
        return JSONResponse(
            content=payload,
            headers={"Content-Disposition": 'attachment; filename="finsight_report.json"'},
        )

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["FinSight AI — Financial Summary Report"])
    writer.writerow(["Generated At", generated_at])
    writer.writerow([])
    writer.writerow(["Key Metric", "Value"])
    writer.writerow(["Total Income", f"{summary.total_income:.2f}"])
    writer.writerow(["Total Expenses", f"{summary.total_expenses:.2f}"])
    writer.writerow(["Net Savings", f"{summary.net_savings:.2f}"])
    writer.writerow(["Savings Rate (%)", f"{summary.savings_rate:.1f}%"])
    writer.writerow(["Active Anomaly Alerts", summary.active_anomalies_count])
    writer.writerow([])

    writer.writerow(["Expense Category", "Total Spent", "Share (%)", "Transaction Count"])
    for item in summary.category_breakdown:
        writer.writerow([item.category, f"{item.amount:.2f}", f"{item.percentage:.1f}%", item.count])
    writer.writerow([])

    writer.writerow(["Month", "Income", "Expenses", "Net Savings"])
    for item in summary.monthly_comparison:
        writer.writerow(
            [item.month_label, f"{item.income:.2f}", f"{item.expenses:.2f}", f"{item.net_savings:.2f}"]
        )
    writer.writerow([])

    writer.writerow(["Transaction Ledger"])
    writer.writerow(["ID", "Date", "Description", "Type", "Category", "Amount", "Anomaly Flagged", "Anomaly Verified", "Anomaly Reason"])
    for tx in transactions:
        writer.writerow(
            [
                tx.id,
                tx.date.isoformat(),
                tx.description,
                tx.type,
                tx.category,
                f"{tx.amount:.2f}",
                "Yes" if tx.is_anomaly else "No",
                "Yes" if tx.anomaly_verified else "No",
                tx.anomaly_reason or "",
            ]
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="finsight_financial_report.csv"'},
    )
