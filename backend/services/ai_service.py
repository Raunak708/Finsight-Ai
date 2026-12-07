import json
import logging
from typing import List

from openai import OpenAI
from sqlalchemy.orm import Session

from config import settings
from models import ChatHistory, Transaction
from schemas import ChatMessageOut, ChatResponse
from services.analytics_service import get_analytics_summary

logger = logging.getLogger(__name__)

AI_DISCLAIMER = (
    "Informational guidance only — FinSight AI insights are generated from your uploaded "
    "data and do not constitute licensed financial, tax, or legal advice."
)


def _build_financial_context(db: Session) -> str:
    """Assemble structured financial summary, anomalies, and recent transactions for LLM context."""
    summary = get_analytics_summary(db)

    anomalies: List[Transaction] = (
        db.query(Transaction)
        .filter(Transaction.is_anomaly.is_(True))
        .order_by(Transaction.date.desc())
        .limit(10)
        .all()
    )

    recent_transactions: List[Transaction] = (
        db.query(Transaction)
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .limit(25)
        .all()
    )

    context_payload = {
        "summary": {
            "total_income": summary.total_income,
            "total_expenses": summary.total_expenses,
            "net_savings": summary.net_savings,
            "savings_rate_percent": summary.savings_rate,
            "active_anomalies_count": summary.active_anomalies_count,
            "total_transactions": summary.total_transactions,
        },
        "category_breakdown": [item.model_dump() for item in summary.category_breakdown],
        "monthly_comparison": [item.model_dump() for item in summary.monthly_comparison],
        "flagged_anomalies": [
            {
                "date": tx.date.isoformat(),
                "description": tx.description,
                "amount": abs(tx.amount),
                "category": tx.category,
                "verified": tx.anomaly_verified,
                "reason": tx.anomaly_reason,
            }
            for tx in anomalies
        ],
        "recent_transactions": [
            {
                "date": tx.date.isoformat(),
                "description": tx.description,
                "amount": tx.amount,
                "type": tx.type,
                "category": tx.category,
            }
            for tx in recent_transactions
        ],
    }
    return json.dumps(context_payload, indent=2)


def _generate_fallback_response(question: str, db: Session) -> str:
    """Provide grounded, data-backed guidance when OPENAI_API_KEY is not configured."""
    summary = get_analytics_summary(db)
    if summary.total_transactions == 0:
        return (
            "You haven't uploaded any transactions yet. Upload a CSV file or click **Load Sample Data** "
            "so I can analyze your income, spending categories, and unusual transactions.\n\n"
            f"*{AI_DISCLAIMER}*"
        )

    anomalies = (
        db.query(Transaction)
        .filter(Transaction.is_anomaly.is_(True), Transaction.anomaly_verified.is_(False))
        .order_by(Transaction.amount.asc())
        .all()
    )

    top_cats = summary.category_breakdown[:3]
    top_cat_lines = "\n".join(
        f"- **{c.category}**: ${c.amount:,.2f} ({c.percentage}% of expenses, {c.count} transactions)"
        for c in top_cats
    )

    anomaly_lines = (
        "\n".join(
            f"- **{a.date.isoformat()} — {a.description}** (${abs(a.amount):,.2f}): {a.anomaly_reason}"
            for a in anomalies[:4]
        )
        if anomalies
        else "- No unverified spending anomalies currently flagged."
    )

    target_extra_savings = round(summary.total_expenses * 0.15, 2)
    latest_month = summary.monthly_comparison[-1] if summary.monthly_comparison else None
    latest_month_note = (
        f"In **{latest_month.month_label}**, income was **${latest_month.income:,.2f}** vs. "
        f"**${latest_month.expenses:,.2f}** in expenses (net **${latest_month.net_savings:,.2f}**)."
        if latest_month
        else ""
    )

    return (
        f"### Financial Snapshot\n"
        f"- **Total Income:** ${summary.total_income:,.2f}\n"
        f"- **Total Expenses:** ${summary.total_expenses:,.2f}\n"
        f"- **Net Savings:** ${summary.net_savings:,.2f} (**{summary.savings_rate}%** savings rate)\n\n"
        f"{latest_month_note}\n\n"
        f"### Top Expense Categories\n{top_cat_lines}\n\n"
        f"### Active Spending Anomalies ({len(anomalies)})\n{anomaly_lines}\n\n"
        f"### Actionable Saving Ideas\n"
        f"- Trimming discretionary spikes and top categories by ~15% could free up roughly "
        f"**${target_extra_savings:,.2f}**.\n"
        f"- Review and verify the flagged anomalies in the **Transactions** tab to separate one-off emergencies "
        f"from recurring habits.\n\n"
        f"> *Note: Connect a valid `OPENAI_API_KEY` in `.env` for conversational `gpt-4o-mini` Q&A. {AI_DISCLAIMER}*"
    )


def handle_chat_query(question: str, db: Session) -> ChatResponse:
    """Persist user question, query OpenAI gpt-4o-mini with DB context, and persist assistant reply."""
    clean_question = question.strip()
    user_msg = ChatHistory(role="user", content=clean_question)
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    used_openai = False
    assistant_text = ""

    if settings.has_valid_openai_key:
        try:
            financial_context = _build_financial_context(db)
            past_messages = (
                db.query(ChatHistory)
                .filter(ChatHistory.id != user_msg.id)
                .order_by(ChatHistory.id.desc())
                .limit(8)
                .all()
            )
            past_messages.reverse()

            system_prompt = (
                "You are FinSight AI, an insightful, concise personal finance assistant. "
                "Answer the user's question strictly grounded in the provided JSON financial data. "
                "Use clean markdown formatting (bullet points, bold key figures). "
                "Highlight concrete numbers, category trends, and flagged anomalies when relevant, "
                "and provide practical, personalized saving suggestions. "
                "End with a brief one-line reminder that your insights are informational guidance, not professional financial advice.\n\n"
                f"USER FINANCIAL DATA:\n{financial_context}"
            )

            messages = [{"role": "system", "content": system_prompt}]
            for msg in past_messages:
                messages.append({"role": msg.role, "content": msg.content})
            messages.append({"role": "user", "content": clean_question})

            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            completion = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                temperature=0.3,
                max_tokens=700,
                messages=messages,
            )
            assistant_text = (completion.choices[0].message.content or "").strip()
            if assistant_text:
                used_openai = True
        except Exception as exc:
            logger.warning("OpenAI chat completion failed, falling back to local summary: %s", exc)

    if not assistant_text:
        assistant_text = _generate_fallback_response(clean_question, db)

    assistant_msg = ChatHistory(role="assistant", content=assistant_text)
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponse(
        user_message=ChatMessageOut.model_validate(user_msg),
        assistant_message=ChatMessageOut.model_validate(assistant_msg),
        used_openai=used_openai,
        disclaimer=AI_DISCLAIMER,
    )


def get_chat_history(db: Session, limit: int = 100) -> List[ChatMessageOut]:
    """Return persisted chat messages in chronological order."""
    rows = (
        db.query(ChatHistory)
        .order_by(ChatHistory.id.asc())
        .limit(limit)
        .all()
    )
    return [ChatMessageOut.model_validate(row) for row in rows]
