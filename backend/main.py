"""
Study Agent API - Phase 1.5
FastAPI backend for AI-powered Study Planner
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from models.database import init_db
from routers import onboarding, materials, planner

# Create FastAPI app
app = FastAPI(
    title="Study Agent API",
    description="AI-powered Study Planner with 80-20 Analysis and Forgetting Curve",
    version="1.5.0"
)

# CORS configuration - allow all origins for cloud deployment
allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for cloud deployment
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(onboarding.router)
app.include_router(materials.router)
app.include_router(planner.router)


@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    init_db()


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": "Study Agent API",
        "version": "1.5.0",
        "status": "running",
        "features": [
            "Onboarding - 學期初始化",
            "Materials - 教材/試題上傳與分析",
            "Planner - 80-20 + 遺忘曲線學習計畫"
        ],
        "docs_url": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
