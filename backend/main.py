from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db
from routers import analytics, chat, reports, transactions


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FinSight AI API",
    description="AI-powered personal finance, expense analytics, anomaly detection, and advisory API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(transactions.router)
app.include_router(analytics.router)
app.include_router(chat.router)
app.include_router(reports.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    """Health check endpoint verifying API availability."""
    return {
        "status": "ok",
        "service": "FinSight AI",
        "openai_configured": settings.has_valid_openai_key,
    }
