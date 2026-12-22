import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.database.connection import initialize_database
from app.demo.identity_issuer import initialize_demo_identity_issuer
from app.security.identity_keys import load_public_keys_from_environment

logging.basicConfig(level=logging.INFO, format="%(message)s")

app = FastAPI(
    title="ZUNO Shield API",
    description="Enterprise AI Chatbot Security Platform prototype",
    version="0.2.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization", "X-ZUNO-Identity-Assertion", "X-ZUNO-Request-Id"],
)


@app.on_event("startup")
def startup() -> None:
    if os.getenv("ZUNO_ENABLE_DEMO_IDENTITY") == "1" and os.getenv("ZUNO_ENVIRONMENT", "").lower() != "development":
        raise RuntimeError("ZUNO_ENABLE_DEMO_IDENTITY=1 is permitted only when ZUNO_ENVIRONMENT=development.")
    initialize_database()
    load_public_keys_from_environment()
    initialize_demo_identity_issuer()


@app.get("/")
def root():
    return {"name": "ZUNO Shield", "version": "0.2.0", "status": "running"}


@app.get("/health")
def health():
    return {"status": "healthy", "service": "ZUNO Security Core"}


app.include_router(api_router, prefix="/api/v1")
