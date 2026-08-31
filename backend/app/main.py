import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.salla_auth import (
    router as salla_auth_router,
)

from app.routes.dashboard import (
    router as dashboard_router,
)


app = FastAPI(
    title="Salla Merchant Decision Copilot API",
    description=(
        "AI-powered merchant decision "
        "intelligence platform"
    ),
    version="0.1.0",
)


# -----------------------------------------------------
# CORS
# -----------------------------------------------------

frontend_url = os.getenv(
    "FRONTEND_URL",
    "https://salla-merchant-copilot.vercel.app",
)

allowed_origins = [
    frontend_url,
    "https://salla-merchant-copilot.vercel.app",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=(
        r"https://salla-merchant-copilot-[a-z0-9]+-"
        r"amanhasankms-projects\.vercel\.app"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------------------------------
# Salla OAuth Routes
# -----------------------------------------------------

app.include_router(
    salla_auth_router
)


# -----------------------------------------------------
# Dashboard Routes
# -----------------------------------------------------

app.include_router(
    dashboard_router
)


# -----------------------------------------------------
# Root
# -----------------------------------------------------

@app.get("/")
def root():
    return {
        "message": (
            "Salla Merchant Decision "
            "Copilot API is running"
        ),
        "version": "0.1.0",
    }


# -----------------------------------------------------
# Health Check
# -----------------------------------------------------

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "salla-merchant-copilot",
    }