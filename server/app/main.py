"""Application entry point: configuration, middleware, routers, background worker.

Run with:  uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from . import alerts, cams, db, notify
from .routes import api, auth, pages
from .settings import Settings

log = logging.getLogger("sealink")

BASE_DIR = Path(__file__).parent
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    settings.require_data_dir()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    conn = db.connect(settings.db_path)
    try:
        applied = db.migrate(conn)
        if applied:
            log.info("database migrated to version %s", applied[-1])
    finally:
        conn.close()

    alerts.configure(settings.base_url, telegram=bool(settings.telegram_bot_token), email=bool(settings.smtp_url))
    worker = notify.Worker(settings)
    cams_registry = cams.Registry(settings.data_dir)
    cams_poller = cams.Poller(cams_registry, interval=settings.cams_interval)

    def _cam_event(cam: cams.Cam, online: bool) -> None:
        """Log camera online/offline transitions in the boat event registry."""
        if cam.boat_id is None:
            return
        conn = db.connect(settings.db_path)
        try:
            conn.execute(
                "INSERT INTO events (boat_id, node_id, at, kind, message) VALUES (?, NULL, ?, 'cam', ?)",
                (cam.boat_id, int(time.time()), f"Camera {cam.name}: {'online' if online else 'offline'}"),
            )
            conn.commit()
        finally:
            conn.close()

    cams_poller.event_hook = _cam_event

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if settings.start_worker:
            worker.start()
            cams_poller.start()
        try:
            yield
        finally:
            cams_poller.stop()
            if worker.is_alive():
                worker.stop()
                worker.join(timeout=5)

    app = FastAPI(title="sealink", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.settings = settings
    app.state.worker = worker
    app.state.cams_registry = cams_registry
    app.state.cams_poller = cams_poller
    templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
    templates.env.globals["RULES"] = alerts.RULES
    templates.env.filters["ts"] = pages.format_ts
    app.state.templates = templates

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        # Cookie-authenticated state changes must come from this origin: a
        # cross-site page cannot read the session cookie but could replay a
        # form POST without this check. The ingest endpoint authenticates with
        # a Bearer token and never touches cookies, so it is exempt.
        if request.method in UNSAFE_METHODS and not request.url.path.startswith("/api/v1/ingest"):
            origin = request.headers.get("origin")
            referer = request.headers.get("referer", "")
            allowed = settings.origin
            same_origin = origin == allowed if origin else referer.startswith(allowed + "/")
            if not same_origin:
                return JSONResponse({"detail": "Richiesta rifiutata: origine non verificata"}, status_code=403)
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        # strict-origin-when-cross-origin leaks only the scheme+host to the map
        # tile provider, which requires a Referer on browser requests.
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: https://tile.openstreetmap.org https://*.tile.openstreetmap.org; "
            "script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'",
        )
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        wants_html = not request.url.path.startswith("/api/")
        if exc.status_code == 401 and wants_html:
            if request.headers.get("hx-request"):
                # An expired session during an HTMX poll: let htmx navigate the page.
                return JSONResponse({"detail": "Autenticazione richiesta"}, status_code=401, headers={"HX-Redirect": "/login"})
            return RedirectResponse("/login", status_code=303)
        if wants_html and exc.status_code in {403, 404, 405}:
            return templates.TemplateResponse(
                request, "error.html", {"status_code": exc.status_code, "detail": exc.detail}, status_code=exc.status_code
            )
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))

    app.include_router(auth.router)
    app.include_router(api.router)
    app.include_router(pages.router)
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
    # Gateway firmware release bins are public artifacts (open hardware); the
    # directory may not exist yet, so check_dir is off.
    app.mount("/firmware", StaticFiles(directory=str(app.state.settings.firmware_dir), check_dir=False), name="firmware")
    return app
