from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

VALID_CATEGORIES = [
    "Food",
    "Shopping",
    "Transportation",
    "Bills & Utilities",
    "Entertainment",
    "Healthcare",
    "Income",
    "Other",
]


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: date
    description: str
    amount: float
    type: Literal["income", "expense"]
    category: str
    is_anomaly: bool
    anomaly_reason: Optional[str] = None
    anomaly_verified: bool
    upload_batch_id: str
    created_at: datetime


class TransactionListResponse(BaseModel):
    items: List[TransactionOut]
    total: int
    available_months: List[str]
    categories: List[str]


class TransactionUpdate(BaseModel):
    category: Optional[str] = None
    anomaly_verified: Optional[bool] = None
    is_anomaly: Optional[bool] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in VALID_CATEGORIES:
            raise ValueError(f"Invalid category '{value}'. Allowed: {', '.join(VALID_CATEGORIES)}")
        return value


class UploadResponse(BaseModel):
    message: str
    upload_batch_id: str
    inserted_count: int
    anomalies_detected: int
    categories_summary: dict[str, int]


class CategoryBreakdownItem(BaseModel):
    category: str
    amount: float
    percentage: float
    count: int


class MonthlyComparisonItem(BaseModel):
    month: str
    month_label: str
    income: float
    expenses: float
    net_savings: float


class AnalyticsSummaryResponse(BaseModel):
    total_income: float
    total_expenses: float
    net_savings: float
    savings_rate: float
    active_anomalies_count: int
    total_transactions: int
    category_breakdown: List[CategoryBreakdownItem]
    monthly_comparison: List[MonthlyComparisonItem]


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class ChatResponse(BaseModel):
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    used_openai: bool
    disclaimer: str
