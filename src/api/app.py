"""FastAPI application setup and configuration."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from src.api.routes import router
from src.logger import setup_logger
from src import __version__

logger = setup_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Voice Calculator Agent",
    description="Voice-native agentic system for complex calculations with real-time data",
    version=__version__,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api")

# Serve static files (web UI)
web_dir = os.path.join(os.path.dirname(__file__), "..", "web")
if os.path.exists(web_dir):
    app.mount("/static", StaticFiles(directory=web_dir), name="static")

    @app.get("/")
    async def serve_ui():
        """Serve the web UI."""
        index_path = os.path.join(web_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"message": "Voice Calculator Agent API", "version": __version__}
else:
    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "message": "Voice Calculator Agent API",
            "version": __version__,
            "docs": "/api/docs"
        }


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info(f"Voice Calculator Agent v{__version__} starting up...")
    logger.info("API documentation available at /api/docs")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("Voice Calculator Agent shutting down...")
