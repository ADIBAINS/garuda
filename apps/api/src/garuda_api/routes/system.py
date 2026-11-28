"""System liveness, readiness, and degradation routes."""

from fastapi import APIRouter, Request
from garuda_contracts.system import ServiceState, SystemHealth

from garuda_api.persistence.status import current_status

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health", response_model=SystemHealth)
async def health(request: Request) -> SystemHealth:
    """Return liveness independently from optional external dependencies."""
    reasons = getattr(request.app.state, "degraded_reasons", [])
    available = current_status(request.app.state).database_available
    ready = bool(available and getattr(request.app.state, "can_ready", False))
    return SystemHealth(
        service="api",
        state=ServiceState.HEALTHY if ready and not reasons else ServiceState.DEGRADED,
        ready=ready,
        synthetic=True,
        details={
            "database": "ready" if available else "unavailable",
            "can": "ready" if getattr(request.app.state, "can_ready", False) else "unavailable",
        },
    )
