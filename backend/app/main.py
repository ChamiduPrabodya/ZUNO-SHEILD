
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.security.analyzer import analyze_prompt

app = FastAPI(
    title="ZUNO Shield API",
    description="Universal AI Application Security Platform",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


@app.get("/")
def root():
    return {
        "name": "ZUNO Shield",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "ZUNO Security Core"
    }


@app.get("/api/v1/system/status")
def system_status():
    return {
        "platform": "ZUNO Shield",
        "version": "0.1.0",
        "environment": "prototype",
        "status": "operational",
        "services": {
            "api_gateway": "operational",
            "security_core": "operational",
            "database": "not_configured",
            "ai_provider": "not_configured"
        },
        "message": "ZUNO Shield API is responding successfully."
    }


@app.post("/api/v1/security/analyze")
def security_analyze(request: AnalyzeRequest):
    if not request.text.strip():
        raise HTTPException(
            status_code=422,
            detail="Text cannot be empty."
        )

    result = analyze_prompt(request.text)

    return {
        "success": True,
        "analysis": result
    }
