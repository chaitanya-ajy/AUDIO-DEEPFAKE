import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import engine, Base
from config import Config
from routes.auth import auth_bp
from routes.detect import detect_bp
from routes.analytics import analytics_bp
from routes.feedback import feedback_bp
from routes.disputes import disputes_bp
from routes.shares import shares_bp, public_bp
from routes.api_keys import api_keys_bp
from routes.teams import teams_bp
from routes.settings import settings_bp
from routes.spectrogram import spectrogram_bp
from routes.benchmark import benchmark_bp
from routes.reports import reports_bp
from middleware.rate_limit import RateLimitMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TRUEVOICE Audio Deepfake & Voice-Spoofing Detection API",
    description="Audio upload, Wav2Vec2 inference, and signal inspection API. Inference requires the licensed model checkpoint; benchmark endpoints return reference data.",
    version="2.1.0",
)

# Allow all localhost origins to handle any port Vite might spin up on
CORS_ORIGINS = Config.CORS_ORIGINS + [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:5175",
    "http://localhost:5176",
    "http://localhost:5177",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "http://127.0.0.1:5176",
    "http://127.0.0.1:5177",
]

# CORS middleware must be added BEFORE including routers
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Add rate limiting middleware
if Config.RATE_LIMIT_ENABLED:
    per_route = {
        "/api/auth/login": (
            Config.RATE_LIMIT_AUTH_REQUESTS,
            Config.RATE_LIMIT_AUTH_WINDOW_SECONDS,
        ),
        "/api/auth/register": (
            Config.RATE_LIMIT_AUTH_REQUESTS,
            Config.RATE_LIMIT_AUTH_WINDOW_SECONDS,
        ),
        "/api/detect": (
            Config.RATE_LIMIT_DETECT_REQUESTS,
            Config.RATE_LIMIT_DETECT_WINDOW_SECONDS,
        ),
    }
    app.add_middleware(
        RateLimitMiddleware,
        global_limit=Config.RATE_LIMIT_REQUESTS,
        global_window=Config.RATE_LIMIT_WINDOW_SECONDS,
        per_route=per_route,
    )
    logger.info("Rate limiting enabled")

# Ensure required directories exist
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
if Config.PDF_REPORT_ENABLED:
    os.makedirs(Config.PDF_REPORT_DIR, exist_ok=True)
os.makedirs(os.path.join(Config.UPLOAD_FOLDER, "spectrograms"), exist_ok=True)

# Register all routers
app.include_router(auth_bp)
app.include_router(detect_bp)
app.include_router(benchmark_bp)
app.include_router(analytics_bp)
app.include_router(feedback_bp)
app.include_router(disputes_bp)
app.include_router(shares_bp)
app.include_router(public_bp)
app.include_router(api_keys_bp)
app.include_router(teams_bp)
app.include_router(settings_bp)
app.include_router(spectrogram_bp)
app.include_router(reports_bp)


@app.get("/")
def root():
    """Root endpoint with API info."""
    return {
        "name": "TRUEVOICE Audio Deepfake API",
        "version": "2.1.0",
        "endpoints": {
            "auth": "/api/auth",
            "detect": "/api/detect",
            "benchmark": "/api/benchmark",
            "history": "/api/history",
            "analytics": "/api/analytics",
            "feedback": "/api/feedback",
            "disputes": "/api/disputes",
            "shares": "/api/shares",
            "public": "/api/public",
            "api_keys": "/api/api-keys",
            "teams": "/api/teams",
            "settings": "/api/settings",
            "spectrogram": "/api/spectrogram",
            "reports": "/api/reports",
            "health": "/api/health",
        },
    }


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "database": engine.url.drivername,
        "version": "2.0.0",
        "features": {
            "rate_limiting": Config.RATE_LIMIT_ENABLED,
            "caching": Config.CACHE_ENABLED,
            "queue": Config.QUEUE_ENABLED,
            "pdf_reports": Config.PDF_REPORT_ENABLED,
            "email": bool(Config.SMTP_HOST),
        },
    }


@app.on_event("startup")
async def startup_event():
    """Start background services on app startup."""
    from ml.queue import start_worker

    if Config.QUEUE_ENABLED:
        try:
            start_worker()
            logger.info("Background job worker started")
        except Exception as exc:
            logger.warning("Could not start background worker: %s", exc)


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown."""
    from ml.queue import stop_worker

    if Config.QUEUE_ENABLED:
        try:
            stop_worker()
            logger.info("Background job worker stopped")
        except Exception as exc:
            logger.warning("Could not stop background worker: %s", exc)


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 5002))
    uvicorn.run("app:app", host="127.0.0.1", port=port, reload=True)
