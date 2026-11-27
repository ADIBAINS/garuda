"""FastAPI application factory."""

from fastapi import FastAPI

from garuda_api.lifespan import lifespan
from garuda_api.routes.analytics import router as analytics_router
from garuda_api.routes.phase2 import router as phase2_router
from garuda_api.routes.phase4 import router as phase4_router
from garuda_api.routes.system import router as system_router
from garuda_api.ws.routes import router as websocket_router


def create_app() -> FastAPI:
    """Create the Garuda API with versioned foundation routes."""
    app = FastAPI(title="Garuda Synthetic Digital Twin API", version="0.1.0", lifespan=lifespan)
    app.include_router(system_router, prefix="/api/v1")
    app.include_router(phase2_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(phase4_router, prefix="/api/v1")
    app.include_router(websocket_router, prefix="/api/v1")
    return app


app = create_app()
