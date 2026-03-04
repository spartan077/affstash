"""
Affiliate Auto-Pilot - Main FastAPI Application
A tool for content creators to find affiliate opportunities in their videos.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from backend.config import settings
from backend.routers import auth, jobs, upload
import os

# Create FastAPI app
app = FastAPI(
    title="Affiliate Auto-Pilot API",
    description="AI-powered affiliate opportunity finder for content creators",
    version="1.0.0"
)

# Configure CORS
allowed_origins = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Check if API is running and local LLM is available."""
    from backend.services.llm import check_local_llm_health

    local_llm_available = await check_local_llm_health()

    return {
        "status": "healthy",
        "local_llm": "available" if local_llm_available else "unavailable",
        "version": "1.0.0"
    }


# Root endpoint
@app.get("/")
async def root():
    """API information."""
    return {
        "name": "Affiliate Auto-Pilot API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# Include routers
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(upload.router)


# Global exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    """Handle Pydantic validation errors."""
    return JSONResponse(
        status_code=422,
        content={"error": "Validation error", "detail": str(exc)},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Handle unhandled exceptions."""
    import logging
    logging.error(f"Unhandled exception: {exc}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


# Startup event
@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    # Fix Windows console encoding
    import sys
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

    # Ensure temp directory exists
    os.makedirs(settings.temp_dir, exist_ok=True)

    # Initialize Playwright browsers if browser-use is available
    try:
        from playwright.sync_api import sync_playwright
        print("Playwright is available for browser automation")
    except ImportError:
        print("Playwright not installed - browser automation unavailable")

    print("Affiliate Auto-Pilot API started successfully")
    print(f"Temp directory: {settings.temp_dir}")
    print(f"Local LLM: {settings.local_llm_base_url}")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    print("Affiliate Auto-Pilot API shutting down")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
