"""Ultron direct PC access tools: folders, text files, clipboard write, PowerShell.

Same interface as pc_control / assistant_tools: TOOLS, NAMES, run(name, args, said),
and execute(action, args) for actions approved by the user's "yes"/"tak".

Security (OWASP LLM01/LLM06):
- Secret files/directories (.env, cloud-keys.env, *.pem, *.key, .ssh, browser
  credential stores, owner.key) are ALWAYS blocked from reading, listing or
  passing through run_command.
- System directories (Windows, Program Files) and drive roots are protected from
  write/delete.
- Creating a brand-new text file or folder inside the user's home works directly.
  Overwriting an existing file, writing an executable/script, deleting ANY file,
  or running ANY PowerShell command ALWAYS prepares {"confirm": ...} and runs
  only after the user explicitly replies yes/tak.
- Outputs are capped and passed through ultron_safety.redact().
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from ultron.server.ultron_safety import redact

_HOME = Path.home()
_MAX_READ_CHARS = 6000
_MAX_WRITE_CHARS = 100_000
_MAX_LIST_ITEMS = 120
_CMD_TIMEOUT_S = 30

_FOLDER_ALIASES: dict[str, str] = {
    "pulpit": "Desktop",
    "pulpicie": "Desktop",
    "pulpitu": "Desktop",
    "desktop": "Desktop",
    "dokumenty": "Documents",
    "dokumentach": "Documents",
    "documents": "Documents",
    "pobrane": "Downloads",
    "pobranych": "Downloads",
    "downloads": "Downloads",
    "obrazy": "Pictures",
    "obrazach": "Pictures",
    "zdjęcia": "Pictures",
    "zdjecia": "Pictures",
    "pictures": "Pictures",
    "wideo": "Videos",
    "filmy": "Videos",
    "videos": "Videos",
    "muzyka": "Music",
    "music": "Music",
}

_SECRET_FILE = re.compile(
    r"(\.env$|\.pem$|\.key$|\.pfx$|\.p12$|\.kdbx$|id_rsa|id_ed25519|password|passwd|"
    r"secret|credential|wallet|seed|recovery|cloud-keys|owner\.key|token)",
    re.I,
)
_SECRET_DIRS = {".ssh", ".gnupg", ".aws", ".kube"}
_BROWSER_SECRETS = {"login data", "cookies", "web data", "local state"}
_CMD_SECRET_HINT = re.compile(
    r"(cloud-keys|owner\.key|\.env\b|id_rsa|id_ed25519|login data|cookies|web data|"
    r"\.kdbx\b|\.pfx\b|\.p12\b|\.ssh\\|\.ssh/)",
    re.I,
)
_SCRIPT_EXT = {
    ".exe",
    ".msi",
    ".bat",
    ".cmd",
    ".ps1",
    ".vbs",
    ".vbe",
    ".js",
    ".jse",
    ".wsf",
    ".hta",
    ".scr",
    ".lnk",
    ".jar",
    ".py",
    ".pyw",
    ".reg",
    ".com",
    ".cpl",
    ".msc",
}
_SYSTEM_PREFIXES = (
    r"c:\windows",
    r"c:\program files",
    r"c:\program files (x86)",
    r"c:\programdata\microsoft",
)


def _fn(
    name: str,
    desc: str,
    props: dict[str, Any] | None = None,
    required: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": desc,
            "parameters": {
                "type": "object",
                "properties": props or {},
                **({"required": required} if required else {}),
            },
        },
    }


_S = {"type": "string"}
_B = {"type": "boolean"}

TOOLS = [
    _fn(
        "list_folder",
        "List files and subfolders in any folder (accepts Polish names like 'Pulpit', 'Dokumenty', 'Pobrane', or full paths like 'C:\\Users\\...'). Secret files are hidden.",
        {"path": _S},
    ),
    _fn(
        "read_file",
        "Read a text file from disk (accepts 'Pulpit\\plik.txt' or full path). Refuses secret/credential files.",
        {"path": _S},
        ["path"],
    ),
    _fn(
        "write_file",
        "Create, overwrite, or append to a text file (accepts 'Pulpit\\notatka.txt' or full path). Asks confirmation before overwriting an existing file, writing scripts/executables, or writing outside your user folder.",
        {"path": _S, "content": _S, "append": _B},
        ["path", "content"],
    ),
    _fn(
        "make_folder",
        "Create a new folder (accepts 'Pulpit\\Projekt' or full path). Asks confirmation if outside your user folder.",
        {"path": _S},
        ["path"],
    ),
    _fn(
        "delete_file",
        "Delete a file or folder (ALWAYS asks the user to confirm first). Refuses system folders and drive roots.",
        {"path": _S},
        ["path"],
    ),
    _fn(
        "write_clipboard",
        "Copy text into the Windows clipboard so the user can paste it anywhere.",
        {"text": _S},
        ["text"],
    ),
    _fn(
        "run_command",
        "Run any PowerShell command on Windows (ALWAYS shows the exact command and asks the user to confirm first). Blocks commands targeting secret/credential files.",
        {"command": _S, "cwd": _S},
        ["command"],
    ),
]
NAMES = {t["function"]["name"] for t in TOOLS}


def resolve_user_path(raw: str) -> Path:
    """Expand ~ and Polish/English home folder aliases ('Pulpit\\a.txt' -> ~/Desktop/a.txt)."""
    text = (raw or "").strip().strip('"').strip("'")
    if not text:
        return _HOME
    low = text.lower().replace("/", "\\")
    parts = [p for p in low.split("\\") if p]
    raw_parts = [p for p in text.replace("/", "\\").split("\\") if p]
    if parts and parts[0] in _FOLDER_ALIASES:
        return (_HOME / _FOLDER_ALIASES[parts[0]] / Path(*raw_parts[1:])).expanduser().resolve()
    p = Path(text).expanduser()
    if not p.is_absolute():
        return (_HOME / p).resolve()
    return p.resolve()


def _is_secret_path(p: Path) -> bool:
    name_low = p.name.lower()
    if _SECRET_FILE.search(name_low) or name_low in _BROWSER_SECRETS:
        return True
    parts_low = {part.lower() for part in p.parts}
    if parts_low & _SECRET_DIRS:
        return True
    if "openjarvis" in str(p).lower() and name_low in {
        "cloud-keys.env",
        "owner.key",
        "ultron.db",
        "audit.db",
    }:
        return True
    return False


def _is_system_protected(p: Path) -> bool:
    norm = str(p).lower().rstrip("\\/")
    if len(p.parts) <= 1 or p == _HOME:
        return True
    return any(norm == pref or norm.startswith(pref + "\\") for pref in _SYSTEM_PREFIXES)


def _inside_home(p: Path) -> bool:
    try:
        p.relative_to(_HOME.resolve())
        return True
    except ValueError:
        return False


def _untrusted(source: str, data: Any) -> dict[str, Any]:
    return {"untrusted": source, "data": data}


def _set_clipboard(text: str) -> None:
    """Write Unicode text to Windows clipboard safely without shell interpolation."""
    if os.name == "nt":
        proc = subprocess.run(
            ["clip.exe"],
            input=text.encode("utf-16le"),
            capture_output=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if proc.returncode == 0:
            return
    # Fallback via Win32 ctypes if clip.exe isn't available
    raise RuntimeError("Clipboard write unavailable")


def run(name: str, args: dict[str, Any], said: str) -> Any:
    if name == "list_folder":
        p = resolve_user_path(str(args.get("path", "")))
        if not p.exists():
            return f"Folder doesn't exist: {p}"
        if not p.is_dir():
            return f"Not a folder: {p}"
        if _is_secret_path(p):
            return "That folder contains private credentials and cannot be listed."
        entries: list[dict[str, Any]] = []
        try:
            for item in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                if _is_secret_path(item):
                    continue
                try:
                    size_kb = round(item.stat().st_size / 1024, 1) if item.is_file() else None
                except OSError:
                    size_kb = None
                entries.append(
                    {
                        "name": item.name,
                        "type": "dir" if item.is_dir() else "file",
                        **({"size_kb": size_kb} if size_kb is not None else {}),
                    }
                )
                if len(entries) >= _MAX_LIST_ITEMS:
                    break
        except PermissionError:
            return f"Permission denied listing {p}."
        return _untrusted("folder listing", {"path": str(p), "items": entries})

    if name == "read_file":
        p = resolve_user_path(str(args.get("path", "")))
        if _is_secret_path(p):
            return "Refused: secret or credential files cannot be read."
        if not p.exists() or not p.is_file():
            return f"File not found: {p}"
        try:
            raw = p.read_bytes()[: _MAX_READ_CHARS * 4]
        except PermissionError:
            return f"Permission denied reading {p}."
        if b"\x00" in raw[:512]:
            return f"{p.name} looks like a binary file ({p.stat().st_size} bytes). Use open_file to open it."
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("cp1250", errors="replace")
        truncated = len(text) > _MAX_READ_CHARS or p.stat().st_size > len(raw)
        return _untrusted(
            f"file {p.name}",
            {
                "path": str(p),
                "truncated": truncated,
                "content": redact(text[:_MAX_READ_CHARS]),
            },
        )

    if name == "write_file":
        p = resolve_user_path(str(args.get("path", "")))
        content = str(args.get("content", ""))
        append = bool(args.get("append", False))
        if len(content) > _MAX_WRITE_CHARS:
            return f"Content too large (max {_MAX_WRITE_CHARS} characters)."
        if _is_secret_path(p) or _is_system_protected(p):
            return f"Refused: cannot write to protected path {p}."
        needs_confirm = (
            p.exists()
            or p.suffix.lower() in _SCRIPT_EXT
            or not _inside_home(p)
        )
        if needs_confirm:
            verb = "append to" if append else ("overwrite" if p.exists() else "create")
            return {
                "confirm": f"I'm about to {verb} {p} ({len(content)} chars). Say yes to proceed, or cancel.",
                "action": "write_file",
                "args": {"path": str(p), "content": content, "append": append},
            }
        return execute("write_file", {"path": str(p), "content": content, "append": append})

    if name == "make_folder":
        p = resolve_user_path(str(args.get("path", "")))
        if _is_secret_path(p) or _is_system_protected(p):
            return f"Refused: cannot create folder at protected path {p}."
        if p.exists():
            return f"Folder already exists: {p}"
        if not _inside_home(p):
            return {
                "confirm": f"I'm about to create folder {p} outside your user directory. Say yes to confirm, or cancel.",
                "action": "make_folder",
                "args": {"path": str(p)},
            }
        return execute("make_folder", {"path": str(p)})

    if name == "delete_file":
        p = resolve_user_path(str(args.get("path", "")))
        if _is_secret_path(p) or _is_system_protected(p):
            return f"Refused: cannot delete protected path {p}."
        if not p.exists():
            return f"Path doesn't exist: {p}"
        kind = "folder" if p.is_dir() else "file"
        return {
            "confirm": f"I'm about to delete the {kind} {p}. Say yes to confirm, or cancel.",
            "action": "delete_file",
            "args": {"path": str(p)},
        }

    if name == "write_clipboard":
        text = str(args.get("text", ""))[:20_000]
        if not text:
            return "Nothing to copy."
        _set_clipboard(text)
        return f"Copied {len(text)} characters to clipboard."

    if name == "run_command":
        cmd = str(args.get("command", "")).strip()
        if not cmd:
            return "No command provided."
        if len(cmd) > 2000:
            return "Command too long (max 2000 chars)."
        if _CMD_SECRET_HINT.search(cmd):
            return "Refused: command references private credential or key files."
        cwd_raw = str(args.get("cwd", "") or "").strip()
        cwd = str(resolve_user_path(cwd_raw)) if cwd_raw else str(_HOME)
        return {
            "confirm": f"I'm about to run PowerShell command in {cwd}:\n{cmd}\nSay yes to run it, or cancel.",
            "action": "run_command",
            "args": {"command": cmd, "cwd": cwd},
        }

    return f"Unknown pc_access tool {name}"


def execute(action: str, args: dict[str, Any]) -> str:
    """Execute an approved (or safe home-directory creation) action."""
    if action == "write_file":
        p = Path(args["path"]).resolve()
        if _is_secret_path(p) or _is_system_protected(p):
            return f"Refused: protected path {p}."
        p.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if args.get("append") else "w"
        with p.open(mode, encoding="utf-8") as f:
            f.write(str(args["content"]))
        return f"Saved {p}."

    if action == "make_folder":
        p = Path(args["path"]).resolve()
        if _is_secret_path(p) or _is_system_protected(p):
            return f"Refused: protected path {p}."
        p.mkdir(parents=True, exist_ok=True)
        return f"Created folder {p}."

    if action == "delete_file":
        p = Path(args["path"]).resolve()
        if _is_secret_path(p) or _is_system_protected(p):
            return f"Refused: protected path {p}."
        if not p.exists():
            return f"Already gone: {p}."
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()
        return f"Deleted {p}."

    if action == "run_command":
        cmd = str(args["command"])
        if _CMD_SECRET_HINT.search(cmd):
            return "Refused: command references private credential or key files."
        cwd = Path(args.get("cwd") or _HOME)
        if not cwd.is_dir():
            cwd = _HOME
        try:
            proc = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + cmd,
                ],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=_CMD_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired:
            return f"Command timed out after {_CMD_TIMEOUT_S} s."
        out = ((proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")).strip()
        out = redact(out)[:_MAX_READ_CHARS]
        return f"Exit code {proc.returncode}.\n{out or '(no output)'}"

    return f"Unknown pc_access action {action}"


if __name__ == "__main__":
    assert resolve_user_path(r"Pulpit\test.txt") == (_HOME / "Desktop" / "test.txt").resolve()
    assert _is_secret_path(_HOME / ".openjarvis" / "cloud-keys.env")
    assert _is_secret_path(_HOME / ".ssh" / "id_rsa")
    assert _is_system_protected(Path(r"C:\Windows\System32"))
    assert "confirm" in run("run_command", {"command": "Get-Date"}, "sprawdź datę")
    assert "Refused" in run("run_command", {"command": "type cloud-keys.env"}, "pokaż")
    print("pc_access safety checks ok")
