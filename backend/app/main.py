from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    activities_map,
    admin_reports,
    ai_voice_assistant,
    auth_users,
    community_challenges_bank,
    cva_bot,
    water_ai_lab,
)
from app.core.config import PROJECT_ROOT, UPLOAD_DIR, settings
from app.core.database import Base, SessionLocal, engine
import app.models.entities  # noqa: F401
import app.models.cva_bot_entities  # noqa: F401
from app.services.seed_data import seed_initial_data
from app.services.cva_bot_seed import seed_cva_bot_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
        seed_cva_bot_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="WATER ACTION 360 API",
    description="Nền tảng số kết nối học sinh và cộng đồng cùng bảo vệ nguồn nước qua những hành động STEM thực tế.",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-TTS-Engine", "Content-Disposition"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

app.include_router(auth_users.router)
app.include_router(activities_map.router)
app.include_router(community_challenges_bank.router)
app.include_router(water_ai_lab.router)
app.include_router(cva_bot.router)
app.include_router(ai_voice_assistant.router)
app.include_router(admin_reports.router)


@app.get("/api/health")
def api_health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "demo_mode": settings.DEMO_MODE,
        "database_dialect": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
    }


# ── UNIFIED PRODUCTION SPA SERVING (Render.com / Cloud Single-Service Deploy) ──
FRONTEND_DIST_DIR: Path = PROJECT_ROOT / "frontend" / "dist"
if (FRONTEND_DIST_DIR / "index.html").exists():
    for static_sub in ("assets", "models", "images"):
        sub_dir = FRONTEND_DIST_DIR / static_sub
        if sub_dir.exists():
            app.mount(f"/{static_sub}", StaticFiles(directory=str(sub_dir)), name=f"spa_{static_sub}")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_react_spa(full_path: str):
        if full_path.startswith(("api/", "v1/", "uploads/")):
            raise HTTPException(status_code=404, detail="Endpoint not found")
        candidate = (FRONTEND_DIST_DIR / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(FRONTEND_DIST_DIR.resolve())):
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
