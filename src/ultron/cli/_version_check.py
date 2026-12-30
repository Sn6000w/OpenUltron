"""Update checks are intentionally disabled in this public distribution."""

from __future__ import annotations


def check_for_updates(command_name: str) -> None:
    """No-op: this build never polls GitHub or PyPI for updates."""
    return
