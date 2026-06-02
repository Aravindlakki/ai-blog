from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.db import init_db
from src.api.routers import auth, content, teams, billing, analytics
from src.config import logger

app = FastAPI(
    title="AI Content Studio - Enterprise REST API",
    description="Enterprise backend API powering content generation, multi-version management, team roles, and stripe simulated billing cycles.",
    version="1.0.0"
)

# Allow cross-origin communications for frontend integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    """Triggers database migrations and schemas initialization on server start."""
    logger.info("Initializing enterprise database tables via startup hooks.")
    init_db()

# Register routes
app.include_router(auth.router, prefix="/api/v1")
app.include_router(content.router, prefix="/api/v1")
app.include_router(teams.router, prefix="/api/v1")
app.include_router(billing.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "AI Content Studio Enterprise Backend",
        "documentation": "/docs"
    }
