"""System liveness, readiness, and degradation routes."""

from fastapi import APIRouter, Request
from garuda_contracts.system import ServiceState, SystemHealth

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health", response_model=SystemHealth)
async def health(request: Request) -> SystemHealth:
    """Return liveness independently from optional external dependencies."""
    reasons = getattr(request.app.state, "degraded_reasons", [])
    ready = bool(
        getattr(request.app.state, "database_ready", False)
        and getattr(request.app.state, "can_ready", False)
    )
    return SystemHealth(
        service="api",
        state=ServiceState.HEALTHY if not reasons else ServiceState.DEGRADED,
        ready=ready,
        synthetic=True,
        details={
            "database": "ready"
            if getattr(request.app.state, "database_ready", False)
            else "unavailable",
            "can": "ready" if getattr(request.app.state, "can_ready", False) else "unavailable",
        },
    )
