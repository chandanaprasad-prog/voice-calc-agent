"""Main entry point for the Voice Calculator Agent application."""

import uvicorn

from src.config import settings
from src.logger import logger


def main() -> None:
    """Start the FastAPI application server."""
    logger.info("Starting Voice Calculator Agent...")
    logger.info(f"Server will run on {settings.host}:{settings.port}")

    uvicorn.run(
        "src.api.app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
