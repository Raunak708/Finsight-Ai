from typing import List
import pandas as pd
from sqlalchemy.orm import Session

from models import Transaction


def detect_anomalies(db: Session) -> int:
    """
    Analyze all expense transactions and flag statistical outliers.

    Uses per-category IQR and leave-one-out Z-score (so an extreme spike does not
    mask itself in small samples), plus an overall spending baseline fallback for
    categories with fewer than 3 transactions. Preserves `anomaly_verified = True`
    for alerts already reviewed by the user.

    Returns the count of active (unverified) anomalies after evaluation.
    """
    expenses: List[Transaction] = (
        db.query(Transaction)
        .filter(Transaction.type == "expense")
        .all()
    )

    if not expenses:
        return 0

    df = pd.DataFrame(
        [
            {
                "id": tx.id,
                "category": tx.category,
                "abs_amount": abs(float(tx.amount)),
                "anomaly_verified": bool(tx.anomaly_verified),
            }
            for tx in expenses
        ]
    )

    overall_median = float(df["abs_amount"].median())
    overall_q1 = float(df["abs_amount"].quantile(0.25))
    overall_q3 = float(df["abs_amount"].quantile(0.75))
    overall_iqr = overall_q3 - overall_q1
    overall_upper_iqr = overall_q3 + 1.5 * overall_iqr

    tx_by_id = {tx.id: tx for tx in expenses}

    # Precompute per-category groups
    grouped = {cat: grp for cat, grp in df.groupby("category")}

    for row in df.itertuples(index=False):
        tx = tx_by_id[row.id]
        # Respect human-in-the-loop review decisions
        if tx.anomaly_verified:
            continue

        val = float(row.abs_amount)
        grp = grouped[row.category]
        values = grp["abs_amount"].tolist()

        is_outlier = False
        reason = None

        if len(values) >= 3:
            q1 = float(grp["abs_amount"].quantile(0.25))
            q3 = float(grp["abs_amount"].quantile(0.75))
            iqr = q3 - q1
            upper_iqr = q3 + 1.5 * iqr
            median = float(grp["abs_amount"].median())

            # Leave-one-out mean & std so the candidate spike doesn't inflate its own baseline
            others = [v for i, v in enumerate(values) if i != values.index(val)] if len(values) > 1 else values
            others_series = pd.Series(others, dtype=float)
            loo_mean = float(others_series.mean())
            loo_std = float(others_series.std(ddof=1)) if len(others) >= 2 else 0.0
            loo_median = float(others_series.median())

            z_loo = (val - loo_mean) / loo_std if loo_std > 1e-6 else 0.0
            multiplier = val / loo_median if loo_median > 0 else 0.0

            # Trigger if both above practical floor ($50) and statistically anomalous
            iqr_flagged = val > upper_iqr and val >= max(50.0, median * 2.0)
            z_flagged = z_loo >= 3.0 and val >= max(50.0, loo_median * 2.0)

            if iqr_flagged or z_flagged:
                is_outlier = True
                stats_tag = f"Z-score: {z_loo:.2f}" if loo_std > 1e-6 else f"IQR upper bound: ${upper_iqr:,.2f}"
                reason = (
                    f"Unusually high {row.category} expense (${val:,.2f}): "
                    f"{multiplier:.1f}x above your typical {row.category} median (${loo_median:,.2f}) "
                    f"[{stats_tag}]."
                )
        else:
            # Sparse category fallback: compare against overall expense distribution
            multiplier = val / overall_median if overall_median > 0 else 0.0
            if val > max(overall_upper_iqr, overall_median * 3.5, 250.0):
                is_outlier = True
                reason = (
                    f"High-value {row.category} spike (${val:,.2f}): "
                    f"{multiplier:.1f}x above your overall median expense (${overall_median:,.2f})."
                )

        tx.is_anomaly = is_outlier
        tx.anomaly_reason = reason

    db.commit()

    active_count = (
        db.query(Transaction)
        .filter(Transaction.is_anomaly.is_(True), Transaction.anomaly_verified.is_(False))
        .count()
    )
    return active_count
