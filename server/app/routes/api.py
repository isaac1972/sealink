"""JSON API: device ingest plus everything the dashboard needs."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from .. import alerts, db, firmware, ingest, security, services
from ..codec import BATCH_MAX_LEN, ProtocolError
from ..security import get_db, get_settings
from ..schemas import AnchorIn, GatewayIn, MemberIn, MemberUpdateIn, NodeNameIn, ProfileIn

router = APIRouter(prefix="/api/v1")


@router.get("/firmware/manifest")
def firmware_manifest(request: Request, gateway: sqlite3.Row = Depends(security.device_boat)):
    """OTA manifest for the calling gateway (Bearer token, like ingest)."""
    return firmware.manifest_response(get_settings(request).firmware_dir, gateway["firmware"] or "")

MAX_BODY = BATCH_MAX_LEN + 64
MAX_WINDOW_S = 400 * 86400


@router.post("/ingest")
async def ingest_batch(request: Request, gateway: sqlite3.Row = Depends(security.device_boat), conn=Depends(get_db)):
    body = await request.body()
    if len(body) > MAX_BODY:
        raise HTTPException(413, "batch troppo grande")
    try:
        result = ingest.ingest_batch(conn, gateway, body, request.headers.get("x-gateway-firmware", ""))
    except ProtocolError as exc:
        raise HTTPException(400, f"batch non valido: {exc}") from exc
    request.app.state.worker.poke()
    return {"accepted": result.accepted, "duplicates": result.duplicates, "server_time": result.server_time}


# ------------------------------------------------------------------- boats


@router.get("/boats")
def list_boats(user: security.CurrentUser = Depends(security.current_user), conn=Depends(get_db)):
    return {"boats": services.boat_summaries(conn, user)}


@router.get("/boats/{boat_id}")
def boat_detail(ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    state = services.boat_state(conn, ctx.boat)
    state["role"] = ctx.role
    return state


@router.get("/boats/{boat_id}/history")
def boat_history(
    boat_id: int,
    node: int,
    metric: str,
    channel: int | None = None,
    hours: float = 24,
    start: int | None = None,
    end: int | None = None,
    points: int = services.DEFAULT_HISTORY_POINTS,
    ctx: security.BoatContext = Depends(security.view_boat),
    conn=Depends(get_db),
):
    now = db.now()
    end = min(end or now, now + 3600)
    start = start if start is not None else end - int(hours * 3600)
    if not 0 < end - start <= MAX_WINDOW_S:
        raise HTTPException(400, "intervallo non valido")
    points = max(10, min(points, 2000))
    return {
        "node": node,
        "metric": metric,
        "channel": channel,
        "start": start,
        "end": end,
        "points": services.history(conn, boat_id, node, metric, channel, start, end, points),
    }


@router.get("/boats/{boat_id}/events")
def boat_events(limit: int = 50, ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    return {"events": services.events(conn, ctx.boat["id"], max(1, min(limit, 500)))}


# ------------------------------------------------------------------ alerts


@router.get("/boats/{boat_id}/alerts")
def boat_alerts(ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    return {"open": services.open_alerts(conn, ctx.boat["id"]), "history": services.alert_history(conn, ctx.boat["id"])}


@router.post("/boats/{boat_id}/alerts/ack-all")
def ack_all(ctx: security.BoatContext = Depends(security.ack_alerts), conn=Depends(get_db)):
    return {"acknowledged": alerts.acknowledge_all(conn, ctx.boat["id"], ctx.user.id)}


@router.post("/boats/{boat_id}/alerts/{alert_id}/ack")
def ack_one(alert_id: int, ctx: security.BoatContext = Depends(security.ack_alerts), conn=Depends(get_db)):
    row = conn.execute("SELECT boat_id FROM alerts WHERE id = ?", (alert_id,)).fetchone()
    if row is None or row["boat_id"] != ctx.boat["id"]:
        raise HTTPException(404, "Allarme non trovato")
    alerts.acknowledge(conn, alert_id, ctx.user.id)
    return {"ok": True}


# ----------------------------------------------------------------- settings


@router.put("/boats/{boat_id}/profile")
def set_profile(body: ProfileIn, ctx: security.BoatContext = Depends(security.change_profile), conn=Depends(get_db)):
    try:
        services.set_profile(conn, ctx.boat["id"], body.profile)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"profile": body.profile}


@router.put("/boats/{boat_id}/thresholds")
async def set_thresholds(request: Request, ctx: security.BoatContext = Depends(security.edit_settings), conn=Depends(get_db)):
    try:
        changes = await request.json()
    except ValueError as exc:
        raise HTTPException(400, "JSON non valido") from exc
    if not isinstance(changes, dict):
        raise HTTPException(400, "Atteso un oggetto JSON")
    try:
        thresholds = services.update_thresholds(conn, ctx.boat, changes)
    except (ValueError, TypeError) as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"thresholds": thresholds}


@router.post("/boats/{boat_id}/anchor")
def set_anchor(body: AnchorIn, ctx: security.BoatContext = Depends(security.change_profile), conn=Depends(get_db)):
    if (body.lat is None) != (body.lon is None):
        raise HTTPException(400, "indicare latitudine e longitudine insieme")
    anchor = services.set_anchor(conn, ctx.boat["id"], body.lat, body.lon)
    if anchor is None:
        raise HTTPException(409, "nessuna posizione GPS disponibile dal gateway")
    return {"anchor": anchor}


@router.put("/boats/{boat_id}/nodes/{node_id}")
def rename_node(
    boat_id: int, node_id: int, body: NodeNameIn, ctx: security.BoatContext = Depends(security.edit_settings), conn=Depends(get_db)
):
    if not 0 <= node_id <= 254:
        raise HTTPException(400, "node_id non valido")
    services.rename_node(conn, boat_id, node_id, body.name)
    return {"ok": True}


# ------------------------------------------------------------------ members


@router.get("/boats/{boat_id}/members")
def list_members(ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    return {"members": services.members(conn, ctx.boat["id"]), "role": ctx.role}


@router.post("/boats/{boat_id}/members")
def add_member(body: MemberIn, ctx: security.BoatContext = Depends(security.manage_boat), conn=Depends(get_db)):
    try:
        services.add_member(conn, ctx.boat["id"], body.email, body.role)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"ok": True}


@router.put("/boats/{boat_id}/members/{user_id}")
def update_member(
    boat_id: int, user_id: int, body: MemberUpdateIn, ctx: security.BoatContext = Depends(security.manage_boat), conn=Depends(get_db)
):
    try:
        services.update_member(conn, boat_id, user_id, body.role, body.notify_email, body.notify_telegram)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"ok": True}


@router.delete("/boats/{boat_id}/members/{user_id}")
def remove_member(boat_id: int, user_id: int, ctx: security.BoatContext = Depends(security.manage_boat), conn=Depends(get_db)):
    try:
        services.remove_member(conn, boat_id, user_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"ok": True}


# ----------------------------------------------------------------- gateways


@router.post("/boats/{boat_id}/gateways")
def create_gateway(
    request: Request, body: GatewayIn, ctx: security.BoatContext = Depends(security.manage_boat), conn=Depends(get_db)
):
    gateway_id, token = services.provision_gateway(conn, ctx.boat["id"], body.name)
    return {"id": gateway_id, "token": token, "ingest_url": f"{get_settings(request).origin}/api/v1/ingest"}


@router.delete("/boats/{boat_id}/gateways/{gateway_id}")
def revoke_gateway(boat_id: int, gateway_id: str, ctx: security.BoatContext = Depends(security.manage_boat), conn=Depends(get_db)):
    row = conn.execute("SELECT boat_id FROM gateways WHERE id = ?", (gateway_id,)).fetchone()
    if row is None or row["boat_id"] != boat_id:
        raise HTTPException(404, "Gateway non trovato")
    services.revoke_gateway(conn, gateway_id)
    return {"ok": True}


@router.get("/boats/{boat_id}/cams")
def boat_cams(request: Request, ctx: security.BoatContext = Depends(security.view_boat)):
    """Configured IP cameras with their polling status."""
    return request.app.state.cams_poller.view(ctx.boat["id"])


@router.get("/boats/{boat_id}/cams/{cam_id}/snapshot.jpg")
def boat_cam_snapshot(request: Request, cam_id: str, ctx: security.BoatContext = Depends(security.view_boat)):
    """Last good snapshot of a camera (session-authenticated proxy)."""
    registry = request.app.state.cams_registry
    cam = next((c for c in registry.cams(ctx.boat["id"]) if c.id == cam_id), None)
    if cam is None:
        raise HTTPException(404, "camera sconosciuta")
    data = request.app.state.cams_poller.snapshot(cam_id)
    if data is None:
        raise HTTPException(404, "nessuna immagine disponibile")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
