"""Gateway firmware release store (OTA).

Releases live as plain files in ``settings.firmware_dir``: one ``<version>.bin``
per release plus ``manifest.json`` describing the newest one:

    {"version": "gw-1.1.0", "size": 1090000,
     "sha256": "...", "url": "/firmware/gw-1.1.0.bin"}

The gateway polls ``/api/v1/firmware/manifest`` (Bearer gateway token) and,
when ``version`` differs from its own ``FIRMWARE_VERSION``, streams the bin
into the idle OTA slot (see ``firmware/gateway/gateway.ino`` §OTA and
``firmware/gateway/partitions.csv``). The dashboard uploads new releases and
shows current vs available versions. Firmware binaries are public artifacts
(open hardware): ``/firmware/`` is served unauthenticated.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
MANIFEST_NAME = "manifest.json"


class FirmwareError(ValueError):
    """Invalid release input (bad version, empty binary)."""


def bin_name(version: str) -> str:
    if not VERSION_RE.match(version):
        raise FirmwareError("versione non valida: A-Za-z0-9._-, max 32 caratteri")
    return f"{version}.bin"


def load_manifest(fdir: Path) -> dict | None:
    try:
        data = json.loads((fdir / MANIFEST_NAME).read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not data.get("version"):
        return None
    return data


def save_release(fdir: Path, version: str, blob: bytes) -> dict:
    """Stores ``blob`` as release ``version`` and repoints the manifest."""
    if not blob:
        raise FirmwareError("binario vuoto")
    name = bin_name(version)
    fdir.mkdir(parents=True, exist_ok=True)
    (fdir / name).write_bytes(blob)
    manifest = {
        "version": version,
        "size": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest(),
        "url": f"/firmware/{name}",
    }
    (fdir / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def manifest_response(fdir: Path, current: str) -> dict:
    """What a gateway on ``current`` should see: update available or not."""
    manifest = load_manifest(fdir)
    if manifest is None or manifest["version"] == current:
        return {"update_available": False, "version": current}
    return {"update_available": True, **manifest}