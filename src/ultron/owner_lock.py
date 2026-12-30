"""Owner lock: a local secret that marks this Ultron as its owner's.

Open Ultron is open source, so anyone can fork the code. The lock is a random
key kept in ~/.openjarvis/owner.key, never in the repo. When the lock is on,
the owner-only actions (changing Ultron, restarting it) need a request that
carries this key, so a fork -- which has the code but not the key -- cannot act
as the owner or pass itself off as this instance. The owner turns it on or off
from Settings; off, Ultron runs open for anyone, like plain open source.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import subprocess
import sys
from contextvars import ContextVar

from ultron.core.paths import get_config_dir

KEY = get_config_dir() / "owner.key"
# Tools/actions gated when the lock is on. Keep this list tight: only the ones
# that change or control Ultron itself, never everyday answers.
OWNER_ONLY = {"self_dev", "restart", "providers", "desktop_settings", "quit"}
# Set per request from the X-Ultron-Owner header (see _check); read by allowed().
owner_ok: ContextVar[bool] = ContextVar("owner_ok", default=False)


def _hash_token(token: str) -> str:
    return "sha256:" + hashlib.sha256(token.encode("utf-8")).hexdigest()


def _lock_key_file(path) -> None:  # noqa: ANN001
    """Restrict owner key file strictly to the current user (+ SYSTEM/Admins)."""
    if sys.platform != "win32":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        return
    user = os.environ.get("USERNAME", "").strip()
    grants = ["/grant:r", "*S-1-5-18:F", "*S-1-5-32-544:F"]
    if user:
        grants.append(f"{user}:F")
    try:
        subprocess.run(
            ["icacls", str(path), "/inheritance:r", *grants],
            capture_output=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        pass


def locked() -> bool:
    return KEY.exists()


def enable() -> str:
    """Turn the lock on; store only a SHA-256 hash on disk and return the raw key once."""
    if not KEY.exists():
        KEY.parent.mkdir(parents=True, exist_ok=True)
        raw = secrets.token_hex(32)
        KEY.write_text(_hash_token(raw), encoding="utf-8")
        _lock_key_file(KEY)
        return raw
    return ""


def disable() -> None:
    KEY.unlink(missing_ok=True)


def verify(token: str | None) -> bool:
    if not token or not KEY.exists():
        return False
    stored = KEY.read_text(encoding="utf-8").strip()
    presented = token.strip()
    if stored.startswith("sha256:"):
        return secrets.compare_digest(_hash_token(presented), stored)
    return secrets.compare_digest(presented, stored)


def allowed(name: str) -> bool:
    """May this action run? Open actions always; owner-only ones need the key
    when the lock is on."""
    return name not in OWNER_ONLY or not locked() or owner_ok.get()
