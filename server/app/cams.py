"""IP camera integration: config (cams.json), snapshot polling, last-good cache.

Cameras are third-party devices on the boat LAN. The server never touches the
video stream: it polls a still-JPEG snapshot URL (HTTP or file://) on an
interval and keeps the last good frame for the dashboard. Live view is left to
go2rtc (RTSP -> WebRTC/HLS), see docs/CAMERE-IP.md.

Config lives in ``<data_dir>/cams.json`` — a JSON list of::

    [{"id": "cabina", "name": "Cabina", "boat_id": 1,
      "snapshot": "http://192.168.1.50/snapshot.jpg", "stream": "sealink-cabina"}]

``snapshot`` accepts http(s):// or file:// URLs. ``boat_id`` optional: entries
without it are shown for every boat (single-boat deployments). The file is
re-read on every access, so cameras can be added/removed without restart.
"""

from __future__ import annotations

import json
import logging
import threading
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

log = logging.getLogger("sealink.cams")


@dataclass
class Cam:
    id: str
    name: str
    snapshot: str = ""
    rtsp: str = ""
    stream: str = ""
    boat_id: int | None = None
    enabled: bool = True


@dataclass
class CamStatus:
    online: bool = False
    fetched_at: int | None = None
    error: str = ""
    size: int = 0


class Registry:
    """Reads ``cams.json`` from the data dir on every access (hot-reload)."""

    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "cams.json"

    def cams(self, boat_id: int | None = None) -> list[Cam]:
        try:
            raw = json.loads(self.path.read_text())
        except FileNotFoundError:
            return []
        except (json.JSONDecodeError, OSError) as exc:
            log.warning("cams.json non leggibile: %s", exc)
            return []
        out: list[Cam] = []
        items = raw if isinstance(raw, list) else []
        for item in items:
            if not isinstance(item, dict) or not item.get("id"):
                log.warning("voce cam malformata ignorata: %r", item)
                continue
            try:
                boat_raw = item.get("boat_id")
                cam = Cam(
                    id=str(item["id"]),
                    name=str(item.get("name") or item["id"]),
                    snapshot=str(item.get("snapshot") or ""),
                    rtsp=str(item.get("rtsp") or ""),
                    stream=str(item.get("stream") or ""),
                    boat_id=int(boat_raw) if boat_raw is not None else None,
                    enabled=bool(item.get("enabled", True)),
                )
            except (TypeError, ValueError):
                log.warning("voce cam malformata ignorata: %r", item)
                continue
            if not cam.enabled:
                continue
            if boat_id is not None and cam.boat_id is not None and cam.boat_id != boat_id:
                continue
            out.append(cam)
        return out


class Poller:
    """Background thread: fetches snapshots on an interval, keeps last good frame."""

    def __init__(self, registry: Registry, interval: int = 60, timeout: int = 10):
        self.registry = registry
        self.interval = max(5, int(interval))
        self.timeout = max(2, int(timeout))
        self.event_hook: Callable[[Cam, bool], None] | None = None
        self._last: dict[str, bytes] = {}
        self._status: dict[str, CamStatus] = {}
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------ fetch

    def tick(self) -> None:
        """One polling pass over every enabled camera (also used by tests)."""
        for cam in self.registry.cams():
            was_online = self.status(cam.id).online
            if not cam.snapshot:
                self._status[cam.id] = CamStatus(error="nessun URL snapshot")
                if was_online:
                    self._notify(cam, False)
                continue
            try:
                req = urllib.request.Request(cam.snapshot, headers={"User-Agent": "sealink-cams/1.0"})
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = resp.read()
                if not data:
                    raise ValueError("body vuoto")
                self._last[cam.id] = data
                self._status[cam.id] = CamStatus(online=True, fetched_at=int(time.time()), size=len(data))
            except Exception as exc:  # noqa: BLE001 - any fetch error means offline
                prev = self._status.get(cam.id)
                self._status[cam.id] = CamStatus(
                    online=False,
                    error=str(exc)[:200],
                    fetched_at=prev.fetched_at if prev else None,
                )
                if was_online:
                    log.warning("cam %s offline: %s", cam.id, exc)
            now_online = self.status(cam.id).online
            if now_online != was_online:
                self._notify(cam, now_online)
            if now_online and not was_online:
                log.info("cam %s online", cam.id)

    def _notify(self, cam: Cam, online: bool) -> None:
        if self.event_hook is None:
            return
        try:
            self.event_hook(cam, online)
        except Exception:  # noqa: BLE001 - a broken hook must not kill the poller
            log.exception("hook eventi cam fallito per %s", cam.id)

    # ------------------------------------------------------------------ reads

    def snapshot(self, cam_id: str) -> bytes | None:
        return self._last.get(cam_id)

    def status(self, cam_id: str) -> CamStatus:
        return self._status.get(cam_id) or CamStatus()

    def view(self, boat_id: int | None = None) -> list[dict]:
        """Merged config+status rows for templates and the API."""
        rows = []
        for cam in self.registry.cams(boat_id):
            st = self.status(cam.id)
            rows.append(
                {
                    "id": cam.id,
                    "name": cam.name,
                    "stream": cam.stream,
                    "online": st.online,
                    "configured": bool(cam.snapshot),
                    "fetched_at": st.fetched_at,
                    "error": st.error,
                    "size": st.size,
                    "has_image": cam.id in self._last,
                }
            )
        return rows

    # ----------------------------------------------------------------- thread

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="sealink-cams", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        self.tick()  # first frame right away, not after one interval
        while not self._stop.wait(self.interval):
            self.tick()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=self.timeout + 2)
            self._thread = None