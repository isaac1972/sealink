"""Server-rendered pages and HTMX fragments."""

from __future__ import annotations

import urllib.parse
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from .. import alerts, codec, db, firmware, security, services
from ..security import get_db, get_settings
from ..thresholds import EDITABLE_FIELDS
from .auth import render

router = APIRouter()


def _redirect_settings(boat_id: int, ok: str = "", err: str = "", fragment: str = "") -> RedirectResponse:
    query = {}
    if ok:
        query["ok"] = ok
    if err:
        query["err"] = err
    if fragment:
        query["section"] = fragment
    url = f"/boats/{boat_id}/settings"
    if query:
        url += "?" + urllib.parse.urlencode(query)
    return RedirectResponse(url, status_code=303)


def _is_htmx(request: Request) -> bool:
    return request.headers.get("hx-request", "") == "true"


# ------------------------------------------------------------------- pages


@router.get("/", response_class=HTMLResponse)
def index(request: Request, user: security.CurrentUser = Depends(security.current_user), conn=Depends(get_db)):
    boats = services.boat_summaries(conn, user)
    if len(boats) == 1:
        return RedirectResponse(f"/boats/{boats[0]['id']}", status_code=303)
    return render(request, "boats.html", {"user": user, "boats": boats})


def _dashboard_context(request: Request, ctx: security.BoatContext, conn) -> dict:
    state = services.boat_state(conn, ctx.boat)
    series = services.chart_series(state)
    default_index = next((i for i, s in enumerate(series) if s["metric"] == "temp" and s["channel"] is None), 0)
    gateway_node = next((n for n in state["nodes"] if n["node_id"] == 0), None)
    gateway_state = gateway_node["state"] if gateway_node else {}
    return {
        "user": ctx.user,
        "ctx": ctx,
        "state": state,
        "view": services.dashboard_view(state),
        "events": services.events(conn, ctx.boat["id"], 30),
        "cams": request.app.state.cams_poller.view(ctx.boat["id"]),
        "go2rtc_url": request.app.state.settings.go2rtc_url,
        "firmware_manifest": firmware.load_manifest(get_settings(request).firmware_dir),
        "series": series,
        "chart_json": db.dumps({"boat_id": state["id"], "series": series, "default": default_index}),
        "map_json": db.dumps(
            {
                "lat": gateway_state.get("lat"),
                "lon": gateway_state.get("lon"),
                "anchor": state["anchor"],
                "geofence_m": state["thresholds"]["geofence_m"],
                "name": state["name"],
            }
        ),
    }


@router.get("/boats/{boat_id}", response_class=HTMLResponse)
def dashboard(request: Request, ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    return render(request, "dashboard.html", _dashboard_context(request, ctx, conn))


@router.get("/boats/{boat_id}/fragments/state", response_class=HTMLResponse)
def fragment_state(request: Request, ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    state = services.boat_state(conn, ctx.boat)
    return render(request, "_state.html", {"ctx": ctx, "state": state, "view": services.dashboard_view(state)})


@router.get("/boats/{boat_id}/fragments/alerts", response_class=HTMLResponse)
def fragment_alerts(request: Request, ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    return render(request, "_alerts.html", {"ctx": ctx, "state": services.boat_state(conn, ctx.boat)})


@router.get("/boats/{boat_id}/fragments/events", response_class=HTMLResponse)
def fragment_events(request: Request, ctx: security.BoatContext = Depends(security.view_boat), conn=Depends(get_db)):
    return render(request, "_events.html", {"ctx": ctx, "events": services.events(conn, ctx.boat["id"], 30)})


@router.get("/boats/{boat_id}/fragments/cams", response_class=HTMLResponse)
def fragment_cams(request: Request, ctx: security.BoatContext = Depends(security.view_boat)):
    """Camera tiles fragment (HTMX auto-refresh)."""
    return render(
        request,
        "_cams.html",
        {
            "ctx": ctx,
            "cams": request.app.state.cams_poller.view(ctx.boat["id"]),
            "go2rtc_url": request.app.state.settings.go2rtc_url,
        },
    )


@router.get("/boats/{boat_id}/cams/{cam_id}/snapshot.jpg")
def cam_snapshot(request: Request, cam_id: str, ctx: security.BoatContext = Depends(security.view_boat)):
    """Last good snapshot of a camera (session-authenticated proxy; hides cam creds)."""
    registry = request.app.state.cams_registry
    cam = next((c for c in registry.cams(ctx.boat["id"]) if c.id == cam_id), None)
    if cam is None:
        raise HTTPException(status_code=404, detail="camera sconosciuta")
    data = request.app.state.cams_poller.snapshot(cam_id)
    if data is None:
        raise HTTPException(status_code=404, detail="nessuna immagine disponibile")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.get("/boats/{boat_id}/settings", response_class=HTMLResponse)
def settings_page(
    request: Request,
    ok: str = "",
    err: str = "",
    section: str = "",
    new_gateway: dict | None = None,
    ctx: security.BoatContext = Depends(security.view_boat),
    conn=Depends(get_db),
):
    state = services.boat_state(conn, ctx.boat)
    return render(
        request,
        "settings.html",
        {
            "user": ctx.user,
            "ctx": ctx,
            "state": state,
            "members": services.members(conn, ctx.boat["id"]),
            "gateways": services.gateways(conn, ctx.boat["id"]),
            "alert_history": services.alert_history(conn, ctx.boat["id"], 40),
            "rules": [d for d in alerts.RULES.values() if ctx.boat["profile"] in d.profiles],
            "view": services.dashboard_view(state),
            "editable": EDITABLE_FIELDS,
            "ok": ok,
            "err": err,
            "section": section,
            "new_gateway": new_gateway,
            "ingest_url": f"{get_settings(request).origin}/api/v1/ingest",
            "help": THRESHOLD_HELP,
            "units": UNITS,
        },
    )


# ----------------------------------------------------------------- alerts


def _ack_response(request: Request, boat_id: int, ctx: security.BoatContext, conn) -> RedirectResponse | HTMLResponse:
    if _is_htmx(request):
        return render(request, "_alerts.html", {"ctx": ctx, "state": services.boat_state(conn, ctx.boat)})
    return _redirect_settings(boat_id, ok="Allarme confermato.", fragment="alerts")


@router.post("/boats/{boat_id}/alerts/{alert_id}/ack")
def ack_alert(
    boat_id: int,
    alert_id: int,
    request: Request,
    ctx: security.BoatContext = Depends(security.ack_alerts),
    conn=Depends(get_db),
):
    row = conn.execute("SELECT boat_id FROM alerts WHERE id = ?", (alert_id,)).fetchone()
    if row is None or row["boat_id"] != boat_id:
        raise HTTPException(404, "Allarme non trovato")
    alerts.acknowledge(conn, alert_id, ctx.user.id)
    return _ack_response(request, boat_id, ctx, conn)


@router.post("/boats/{boat_id}/alerts/ack-all")
def ack_all(request: Request, ctx: security.BoatContext = Depends(security.ack_alerts), conn=Depends(get_db)):
    alerts.acknowledge_all(conn, ctx.boat["id"], ctx.user.id)
    return _ack_response(request, ctx.boat["id"], ctx, conn)


# ---------------------------------------------------------------- firmware OTA


@router.post("/boats/{boat_id}/firmware")
async def post_firmware(
    boat_id: int,
    request: Request,
    ctx: security.BoatContext = Depends(security.edit_settings),
    conn=Depends(get_db),
):
    """Uploads a gateway firmware release (bin + version); the OTA manifest repoints."""
    form = await request.form()
    version = str(form.get("version") or "").strip()
    upload = form.get("file")
    read = getattr(upload, "read", None)
    if read is None:
        raise HTTPException(400, "file mancante")
    blob = await read()
    try:
        firmware.save_release(get_settings(request).firmware_dir, version, blob)
    except firmware.FirmwareError as exc:
        raise HTTPException(422, str(exc))
    return RedirectResponse(f"/boats/{ctx.boat['id']}", status_code=303)


# ---------------------------------------------------------------- settings


@router.post("/boats/{boat_id}/settings/profile")
def post_profile(
    boat_id: int,
    profile: str = Form(""),
    ctx: security.BoatContext = Depends(security.change_profile),
    conn=Depends(get_db),
):
    try:
        services.set_profile(conn, boat_id, profile)
    except ValueError as exc:
        return _redirect_settings(boat_id, err=str(exc), fragment="profile")
    return _redirect_settings(boat_id, ok="Profilo aggiornato.", fragment="profile")


@router.post("/boats/{boat_id}/settings/thresholds")
async def post_thresholds(
    boat_id: int,
    request: Request,
    ctx: security.BoatContext = Depends(security.edit_settings),
    conn=Depends(get_db),
):
    form = dict(await request.form())
    changes = {k: v for k, v in form.items() if k in EDITABLE_FIELDS}
    changes["disabled_rules"] = [name for name in alerts.RULES if form.get(f"rule_{name}") == "off"]
    try:
        services.update_thresholds(conn, ctx.boat, changes)
    except (ValueError, TypeError) as exc:
        return _redirect_settings(boat_id, err=str(exc), fragment="thresholds")
    return _redirect_settings(boat_id, ok="Soglie salvate.", fragment="thresholds")


@router.post("/boats/{boat_id}/settings/anchor")
def post_anchor(
    boat_id: int,
    lat: str = Form(""),
    lon: str = Form(""),
    ctx: security.BoatContext = Depends(security.change_profile),
    conn=Depends(get_db),
):
    try:
        lat_v = float(lat) if lat.strip() else None
        lon_v = float(lon) if lon.strip() else None
    except ValueError:
        return _redirect_settings(boat_id, err="Coordinate non valide.", fragment="anchor")
    anchor = services.set_anchor(conn, boat_id, lat_v, lon_v)
    if anchor is None:
        return _redirect_settings(boat_id, err="Nessuna posizione GPS disponibile dal gateway.", fragment="anchor")
    return _redirect_settings(boat_id, ok="Ancora aggiornata.", fragment="anchor")


@router.post("/boats/{boat_id}/settings/anchor/clear")
def clear_anchor(boat_id: int, ctx: security.BoatContext = Depends(security.change_profile), conn=Depends(get_db)):
    with db.write_tx(conn):
        conn.execute("UPDATE boats SET anchor = NULL WHERE id = ?", (boat_id,))
        conn.execute(
            "INSERT INTO events (boat_id, node_id, at, kind, message) VALUES (?, NULL, ?, 'anchor', ?)",
            (boat_id, db.now(), "Ancora di posizione rimossa"),
        )
        alerts.evaluate_boat(conn, boat_id)
    return _redirect_settings(boat_id, ok="Ancora rimossa: allarme posizione e inclinazione disattivati.", fragment="anchor")


@router.post("/boats/{boat_id}/settings/nodes/{node_id}")
def post_node_name(
    boat_id: int,
    node_id: int,
    name: str = Form(""),
    ctx: security.BoatContext = Depends(security.edit_settings),
    conn=Depends(get_db),
):
    if not 0 <= node_id <= 254:
        raise HTTPException(404, "Nodo non trovato")
    services.rename_node(conn, boat_id, node_id, name)
    return _redirect_settings(boat_id, ok="Nome nodo salvato.", fragment="nodes")


@router.post("/boats/{boat_id}/settings/members")
def post_member(
    boat_id: int,
    email: str = Form(""),
    role: str = Form("viewer"),
    ctx: security.BoatContext = Depends(security.manage_boat),
    conn=Depends(get_db),
):
    try:
        services.add_member(conn, boat_id, email, role)
    except LookupError as exc:
        return _redirect_settings(boat_id, err=str(exc), fragment="members")
    except ValueError as exc:
        return _redirect_settings(boat_id, err=str(exc), fragment="members")
    return _redirect_settings(boat_id, ok="Membro aggiunto.", fragment="members")


@router.post("/boats/{boat_id}/settings/members/{user_id}")
def post_member_update(
    boat_id: int,
    user_id: int,
    role: str = Form(None),
    notify_email: str = Form(None),
    notify_telegram: str = Form(None),
    ctx: security.BoatContext = Depends(security.manage_boat),
    conn=Depends(get_db),
):
    try:
        services.update_member(
            conn, boat_id, user_id, role, notify_email is not None, notify_telegram is not None
        )
    except LookupError as exc:
        return _redirect_settings(boat_id, err=str(exc), fragment="members")
    except ValueError as exc:
        return _redirect_settings(boat_id, err=str(exc), fragment="members")
    return _redirect_settings(boat_id, ok="Membro aggiornato.", fragment="members")


@router.post("/boats/{boat_id}/settings/members/{user_id}/delete")
def post_member_delete(
    boat_id: int,
    user_id: int,
    ctx: security.BoatContext = Depends(security.manage_boat),
    conn=Depends(get_db),
):
    try:
        services.remove_member(conn, boat_id, user_id)
    except ValueError as exc:
        return _redirect_settings(boat_id, err=str(exc), fragment="members")
    return _redirect_settings(boat_id, ok="Membro rimosso.", fragment="members")


@router.post("/boats/{boat_id}/settings/gateways")
async def post_gateway(
    boat_id: int,
    request: Request,
    name: str = Form("Gateway"),
    ctx: security.BoatContext = Depends(security.manage_boat),
    conn=Depends(get_db),
):
    gateway_id, token = services.provision_gateway(conn, boat_id, name)
    return settings_page(
        request,
        ok="Gateway creato: copia il token ora, non sarà più mostrato.",
        section="gateways",
        new_gateway={"id": gateway_id, "token": token},
        ctx=ctx,
        conn=conn,
    )


@router.post("/boats/{boat_id}/settings/gateways/{gateway_id}/delete")
def post_gateway_delete(
    boat_id: int,
    gateway_id: str,
    ctx: security.BoatContext = Depends(security.manage_boat),
    conn=Depends(get_db),
):
    row = conn.execute("SELECT boat_id FROM gateways WHERE id = ?", (gateway_id,)).fetchone()
    if row is None or row["boat_id"] != boat_id:
        raise HTTPException(404, "Gateway non trovato")
    services.revoke_gateway(conn, gateway_id)
    return _redirect_settings(boat_id, ok="Gateway revocato: il suo token non è più valido.", fragment="gateways")


@router.post("/boats/{boat_id}/settings/me")
def post_me(
    boat_id: int,
    name: str = Form(""),
    telegram_chat_id: str = Form(""),
    ctx: security.BoatContext = Depends(security.view_boat),
    conn=Depends(get_db),
):
    services.update_user(conn, ctx.user.id, name, telegram_chat_id)
    return _redirect_settings(boat_id, ok="Profilo salvato.", fragment="me")


# ------------------------------------------------------------- template aids

THRESHOLD_HELP = {
    "node_low_batt_v": "Sotto questa tensione la Li-Po del nodo va ricaricata via USB",
    "battery_low_v": "Tensione batteria servizi/motore che attiva l'allarme",
    "battery_critical_v": "Sotto questa tensione l'allarme diventa critico",
    "frost_c": "Temperatura sonda (serbatoio / vano motore) per il rischio gelo",
    "humidity_pct": "Umidità relativa oltre la quale segnalare",
    "dewpoint_margin_k": "Allarme condensa se temperatura − punto di rugiada è inferiore",
    "tilt_deg": "Variazione di rollio/beccaccio rispetto all'ancora",
    "geofence_m": "Distanza massima dall'ancora di posizione",
    "node_offline_min": "Minuti senza pacchetti prima di dichiarare un nodo offline",
    "gateway_offline_min": "Minuti senza contatto prima di dichiarare il gateway offline",
    "rssi_min_dbm": "Segnale radio sotto questa potenza è segnalato come debole",
}
UNITS = {
    "node_low_batt_v": "V", "battery_low_v": "V", "battery_critical_v": "V", "frost_c": "°C", "humidity_pct": "%",
    "dewpoint_margin_k": "K", "tilt_deg": "°", "geofence_m": "m", "node_offline_min": "min",
    "gateway_offline_min": "min", "rssi_min_dbm": "dBm",
}


def format_ts(value: int | None) -> str:
    """Jinja filter: epoch seconds -> UTC text; app.js rewrites it in local time."""
    if not value:
        return "mai"
    dt = datetime.fromtimestamp(value, tz=timezone.utc)
    return dt.strftime("%d/%m/%Y %H:%M UTC")
