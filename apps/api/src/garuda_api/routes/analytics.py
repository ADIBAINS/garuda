"""Detected analytics, acknowledgement, advisory, RUL and model routes."""
# ruff: noqa: D101, D102, D103, D107

from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from garuda_contracts.api import (
    AdvisoryList,
    EventList,
    ModelCircuitControl,
    ModelMetadata,
    RulList,
)
from garuda_contracts.faults import EventAcknowledgement

router = APIRouter(tags=["analytics"])


@router.get("/analytics/events", response_model=EventList)
async def events(mission_id: UUID, request: Request) -> EventList:
    return EventList(
        mission_id=mission_id,
        items=[x for x in request.app.state.runtime.events if x.mission_id == mission_id],
    )


@router.post("/analytics/events/{event_id}/acknowledge", response_model=EventAcknowledgement)
async def acknowledge(
    event_id: UUID, ack: EventAcknowledgement, request: Request
) -> EventAcknowledgement:
    if event_id != ack.event_id or not any(
        x.event_id == event_id for x in request.app.state.runtime.events
    ):
        raise HTTPException(404, "detected event not found")
    request.app.state.runtime.acknowledgements.append(ack)
    updated_event = None
    for i, event in enumerate(request.app.state.runtime.events):
        if event.event_id == event_id:
            request.app.state.runtime.events[i] = event.model_copy(update={"acknowledged": True})
            updated_event = request.app.state.runtime.events[i]
            break
    store = getattr(request.app.state.runtime, "store", None)
    if store is not None and updated_event is not None:
        await store.persist_acknowledgement(ack)
        await store.persist_event(updated_event)
    return ack


@router.get("/analytics/advisories", response_model=AdvisoryList)
async def advisories(mission_id: UUID, request: Request) -> AdvisoryList:
    ids = {x.event_id for x in request.app.state.runtime.events if x.mission_id == mission_id}
    return AdvisoryList(
        mission_id=mission_id,
        items=[x for x in request.app.state.runtime.advisories if x.event_id in ids],
    )


@router.get("/analytics/rul", response_model=RulList)
async def rul(mission_id: UUID, request: Request) -> RulList:
    # Keep the public bounded-history contract valid even for long missions.
    items = [x for x in request.app.state.runtime.rul if x.mission_id == mission_id][-500:]
    return RulList(
        mission_id=mission_id,
        items=items,
    )


@router.get("/analytics/model", response_model=ModelMetadata)
async def model(request: Request) -> ModelMetadata:
    engine = request.app.state.analytics
    runtime = engine.model
    reason = engine.circuit.reason
    shap_reason = runtime.shap_reason if runtime else "SHAP unavailable: model artifact unavailable"
    return ModelMetadata(
        model_version=runtime.version if runtime else None,
        feature_version="features-1.0.0",
        healthy=not engine.circuit.open,
        rule_only=engine.circuit.open,
        reason=reason,
        shap_available=shap_reason is None,
        shap_unavailable_reason=shap_reason,
    )


@router.post("/analytics/model/circuit", response_model=ModelMetadata)
async def circuit(control: ModelCircuitControl, request: Request) -> ModelMetadata:
    if not request.app.state.settings.demo_ml_control:
        raise HTTPException(404, "demo ML control disabled")
    engine = request.app.state.analytics
    logical_us = max(
        (snapshot.mission_time_us for snapshot in request.app.state.runtime.twins), default=0
    )
    engine.circuit.force(control.outage, logical_us)
    if not control.outage and engine.model is not None:
        # The same circuit requires three successful probes; no parallel analytics path.
        for _ in range(3):
            engine.circuit.success(logical_us)
    request.app.state.runtime.audit.append(f"ml_circuit:{control.outage}:{logical_us}")
    return await model(request)
