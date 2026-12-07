from datetime import datetime
from typing import List

import pandas as pd
from sqlalchemy.orm import Session

from models import Transaction
from schemas import (
    AnalyticsSummaryResponse,
    CategoryBreakdownItem,
    MonthlyComparisonItem,
)


def get_analytics_summary(db: Session) -> AnalyticsSummaryResponse:
    """Compute core KPIs, category breakdown, and monthly trends using Pandas."""
    transactions: List[Transaction] = db.query(Transaction).all()

    if not transactions:
        return AnalyticsSummaryResponse(
            total_income=0.0,
            total_expenses=0.0,
            net_savings=0.0,
            savings_rate=0.0,
            active_anomalies_count=0,
            total_transactions=0,
            category_breakdown=[],
            monthly_comparison=[],
        )

    df = pd.DataFrame(
        [
            {
                "id": tx.id,
                "date": pd.Timestamp(tx.date),
                "amount": float(tx.amount),
                "abs_amount": abs(float(tx.amount)),
                "type": tx.type,
                "category": tx.category,
                "is_anomaly": bool(tx.is_anomaly),
                "anomaly_verified": bool(tx.anomaly_verified),
            }
            for tx in transactions
        ]
    )

    income_df = df[df["type"] == "income"]
    expense_df = df[df["type"] == "expense"]

    total_income = round(float(income_df["abs_amount"].sum()), 2)
    total_expenses = round(float(expense_df["abs_amount"].sum()), 2)
    net_savings = round(total_income - total_expenses, 2)
    savings_rate = round((net_savings / total_income) * 100.0, 1) if total_income > 0 else 0.0

    active_anomalies_count = int(
        df[(df["is_anomaly"] == True) & (df["anomaly_verified"] == False)].shape[0]  # noqa: E712
    )

    category_breakdown: List[CategoryBreakdownItem] = []
    if not expense_df.empty and total_expenses > 0:
        cat_agg = (
            expense_df.groupby("category", as_index=False)
            .agg(amount=("abs_amount", "sum"), count=("id", "count"))
            .sort_values(by="amount", ascending=False)
        )
        for row in cat_agg.itertuples(index=False):
            amt = round(float(row.amount), 2)
            pct = round((amt / total_expenses) * 100.0, 1)
            category_breakdown.append(
                CategoryBreakdownItem(
                    category=row.category,
                    amount=amt,
                    percentage=pct,
                    count=int(row.count),
                )
            )

    df["month"] = df["date"].dt.strftime("%Y-%m")
    monthly_rows = []
    for month_str, grp in df.groupby("month"):
        m_income = round(float(grp[grp["type"] == "income"]["abs_amount"].sum()), 2)
        m_expenses = round(float(grp[grp["type"] == "expense"]["abs_amount"].sum()), 2)
        month_label = datetime.strptime(month_str, "%Y-%m").strftime("%b %Y")
        monthly_rows.append(
            MonthlyComparisonItem(
                month=month_str,
                month_label=month_label,
                income=m_income,
                expenses=m_expenses,
                net_savings=round(m_income - m_expenses, 2),
            )
        )

    monthly_rows.sort(key=lambda item: item.month)

    return AnalyticsSummaryResponse(
        total_income=total_income,
        total_expenses=total_expenses,
        net_savings=net_savings,
        savings_rate=savings_rate,
        active_anomalies_count=active_anomalies_count,
        total_transactions=int(df.shape[0]),
        category_breakdown=category_breakdown,
        monthly_comparison=monthly_rows,
    )
