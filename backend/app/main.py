import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env before importing modules that read env vars at import time.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from . import models  # noqa: E402,F401  (registers tables on Base)
from .database import Base, engine  # noqa: E402
from .routers import admin_medicines, health, medicines, ocr, scans, users, voice  # noqa: E402

# Fine for a starter schema; switch to Alembic migrations once tables stabilise.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TamBot API", version="0.1.0")

origins = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (health, users, medicines, admin_medicines, scans, ocr, voice):
    app.include_router(r.router)
