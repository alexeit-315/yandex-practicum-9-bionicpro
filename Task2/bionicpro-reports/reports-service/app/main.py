import logging
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.endpoints import reports

app = FastAPI(
    title="BionicPRO Reports Service",
    description="API for generating user reports from DWH",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(reports.router, prefix="/api/v1", tags=["reports"])

@app.get("/health")
async def health_check():
    logging.debug("Проверка состояния сервиса /health")
    return {"status": "healthy", "service": "reports-service"}