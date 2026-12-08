import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env before importing modules that read env vars at import time.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402

from . import models  # noqa: E402,F401  (registers tables on Base)
from .database import Base, engine  # noqa: E402
from .routers import admin_draft, admin_fda, admin_glossary, admin_medicines, ask, health, medicines, ocr, scans, users, voice  # noqa: E402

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

for r in (health, users, medicines, ask, admin_medicines, admin_draft, admin_fda, admin_glossary, scans, ocr, voice):
    app.include_router(r.router)


# ---------- Built UI (production on the Pi) ----------
# After `npm run build`, the backend also serves frontend/dist on the same port as the API, so
# the kiosk browser only needs http://localhost:8000. In development Vite serves the UI instead.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if (DIST / "index.html").is_file():

    @app.get("/{path:path}", include_in_schema=False)
    def built_ui(path: str):
        # Declared after the API routers, so it only sees paths no API route matched.
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404, detail={"error": "not_found"})
        file = (DIST / path).resolve()
        if path and file.is_file() and DIST in file.parents:  # parents check blocks "../" tricks
            return FileResponse(file)  # JS, CSS, fonts, images
        # Any other path is a page of the React app (e.g. /personnel/scan): React Router shows it.
        return FileResponse(DIST / "index.html")
