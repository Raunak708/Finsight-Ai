from sqlalchemy import Boolean, Column, Date, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from database import Base


class Transaction(Base):
    """Represents a financial transaction (income or expense) uploaded by the user."""

    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    description = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    type = Column(String(20), nullable=False, index=True)  # "income" | "expense"
    category = Column(String(64), nullable=False, index=True)
    is_anomaly = Column(Boolean, nullable=False, default=False, index=True)
    anomaly_reason = Column(Text, nullable=True)
    anomaly_verified = Column(Boolean, nullable=False, default=False)
    upload_batch_id = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ChatHistory(Base):
    """Stores persistent user and AI assistant chat messages."""

    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String(20), nullable=False)  # "user" | "assistant"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
