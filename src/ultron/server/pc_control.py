"""Ultron PC control (Windows): open/close apps, system status, temp cleanup,
startup apps.

Safety model (OWASP LLM06 "excessive agency"): read-only and low-risk actions
run directly. Anything that closes, deletes or changes settings is only
*prepared* here and returned as {"confirm": ...}; the brain holds it and runs
``execute()`` only after the user's next message is a clear yes. Websites the
user didn't name themselves also need a yes, so injected text can't use the
browser to leak data to an attacker's URL.
"""

from __future__ import annotations

import difflib
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import webbrowser
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urlparse

import psutil

from ultron.core.utils import open_path

_MAC = sys.platform == "darwin"
_LINUX = sys.platform.startswith("linux")

# site -> when open_website last opened it. ponytail: time only; a tab closed
# within 3 minutes is "still open" until then.
_OPENED: dict[str, float] = {}


def _running(app: str) -> int | None:
    try:
        from ultron.server.desktop_control import app_window
    except Exception:  # not on Windows
        return None
    return app_window(app)


def _switch_to_tab(site: str) -> bool:
    try:
        from ultron.server.desktop_control import switch_to_tab
    except Exception:  # not on Windows
        return False
    return switch_to_tab(site)


def _showing(site: str) -> bool:
    """A window of the user's (not Ultron's) already shows this site, e.g. "GitHub - Edge"."""
    try:
        from ultron.server.desktop_control import _HWNDS, _find_hwnd
    except Exception:  # not on Windows
        return False
    name = site.split(".")[0]
    _HWNDS.pop(name, None)  # the tab may have changed since: look again
    return len(name) > 2 and _find_hwnd(name, name) is not None


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Open/launch an app on the user's PC by name (e.g. Opera, Chrome, Edge, Discord, Spotify, Notepad, VS Code, Calculator, File Explorer, Settings).",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_website",
            "description": (
                "Open a website in the USER'S OWN everyday browser (Opera/Chrome/Edge, where they are signed in), or search "
                "Google when given plain words. To read or click on that page afterwards, use desktop_elements and "
                "desktop_click with app '' (active window) or 'Opera'/'Chrome'/'Edge'. Never call this again for a site already open."
            ),
            "parameters": {
                "type": "object",
                "properties": {"url_or_search": {"type": "string"}},
                "required": ["url_or_search"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "system_status",
            "description": "Current CPU, RAM and disk usage plus the apps using the most memory/CPU.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "close_app",
            "description": "Close a running app by name (asks the user to confirm first; unsaved work may be lost).",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clean_temp_files",
            "description": "Free disk space by deleting temporary files older than a day (shows the size and asks the user to confirm first).",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "startup_apps",
            "description": "List apps that start automatically with Windows and whether each is enabled.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_startup_app",
            "description": "Enable or disable an app starting with Windows (asks the user to confirm first).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "enabled": {"type": "boolean"},
                },
                "required": ["name", "enabled"],
            },
        },
    },
]
NAMES = {t["function"]["name"] for t in TOOLS}

# Never offered for closing: killing these breaks Windows or Ultron itself.
_PROTECTED = {
    "system",
    "registry",
    "smss",
    "csrss",
    "wininit",
    "winlogon",
    "services",
    "lsass",
    "svchost",
    "dwm",
    "explorer",
    "fontdrvhost",
    "sihost",
    "ctfmon",
    "conhost",
    "audiodg",
    "memory compression",
    "python",
    "pythonw",
    "node",
    "uv",
    "ollama",
    "ollama app",
    "llama-server",
    "ultron",
    "msmpeng",
}

_ALIASES = {
    "chrome": "chrome",
    "google chrome": "chrome",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "opera": "opera",
    "operę": "opera",
    "opere": "opera",
    "opera gx": "opera",
    "przeglądarka opera": "opera",
    "przegladarka opera": "opera",
    "brave": "brave",
    "firefox": "firefox",
    "discord": "discord",
    "discorda": "discord",
    "spotify": "spotify",
    "steam": "steam",
    "steama": "steam",
    "telegram": "telegram",
    "telegrama": "telegram",
    "whatsapp": "whatsapp",
    "vlc": "vlc",
    "obs": "obs64",
    "notepad": "notepad",
    "notatnik": "notepad",
    "notatnika": "notepad",
    "calculator": "calc",
    "calc": "calc",
    "kalkulator": "calc",
    "kalkulatora": "calc",
    "paint": "mspaint",
    "painta": "mspaint",
    "file explorer": "explorer",
    "explorer": "explorer",
    "eksplorator": "explorer",
    "eksplorator plików": "explorer",
    "eksplorator plikow": "explorer",
    "files": "explorer",
    "pliki": "explorer",
    "settings": "ms-settings:",
    "ustawienia": "ms-settings:",
    "task manager": "taskmgr",
    "menedżer zadań": "taskmgr",
    "menedzer zadan": "taskmgr",
    "terminal": "wt",
    "cmd": "cmd",
    "command prompt": "cmd",
    "wiersz poleceń": "cmd",
    "wiersz polecen": "cmd",
    "powershell": "powershell",
    "vs code": "code",
    "vscode": "code",
    "visual studio code": "code",
    "control panel": "control",
    "panel sterowania": "control",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
}

# Polish inflected spellings -> canonical ASCII alias / stem for lookup.
_PL_APP_NORMALIZE = {
    "operę": "opera",
    "opere": "opera",
    "opery": "opera",
    "przeglądarkę opera": "opera",
    "przegladarke opera": "opera",
    "przeglądarka opera": "opera",
    "przegladarka opera": "opera",
    "przeglądarkę": "opera",
    "przegladarke": "opera",
    "discorda": "discord",
    "steama": "steam",
    "telegrama": "telegram",
    "notatnika": "notatnik",
    "kalkulatora": "kalkulator",
    "painta": "paint",
    "eksploratora": "eksplorator",
}

# Direct per-user exe locations tried when an alias isn't on Windows PATH.
_WIN_EXE_FALLBACKS: dict[str, list[str]] = {
    "opera": [
        r"%LOCALAPPDATA%\Programs\Opera\opera.exe",
        r"%LOCALAPPDATA%\Programs\Opera GX\opera.exe",
        r"%ProgramFiles%\Opera\opera.exe",
    ],
    "discord": [
        r"%LOCALAPPDATA%\Discord\Update.exe",
    ],
    "spotify": [
        r"%APPDATA%\Spotify\Spotify.exe",
    ],
    "code": [
        r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe",
        r"%ProgramFiles%\Microsoft VS Code\Code.exe",
    ],
    "chrome": [
        r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
        r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
        r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
    ],
    "brave": [
        r"%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe",
    ],
    "firefox": [
        r"%ProgramFiles%\Mozilla Firefox\firefox.exe",
    ],
}

# Full app names on Linux, tried when no installed app has the spoken name itself.
_VS_CODE = ("visual studio code", "code - oss")
_LINUX_ALIASES = {
    "settings": ("system settings",),
    "vs code": _VS_CODE,
    "vscode": _VS_CODE,
    "visual studio code": _VS_CODE,
}
_FILE_MANAGER = {"files", "file explorer", "explorer", "file manager"}
# Never closed on Linux: the desktop itself, and programs that run many other things.
_LINUX_PROTECTED = re.compile(
    r"systemd|plasmashell|kwin.*|gnome-shell|xorg|xwayland|sway|hyprland"
    r"|python[\d.]*|(ba|da|fi|z)?sh|env|flatpak|snap|java|electron\d*|gjs|perl|wine.*"
)


# -- helpers -------------------------------------------------------------------


def _app_dirs() -> list[Path]:
    """Where macOS keeps apps: the Start Menu's equivalent."""
    return [
        Path("/Applications"),
        Path("/System/Applications"),
        Path("/Applications/Utilities"),
        Path.home() / "Applications",
    ]


def _desktop_dirs() -> list[Path]:
    """Where Linux keeps apps' .desktop files, the user's own first (XDG base dirs)."""
    home = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    system = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    dirs = [Path(d) for d in (home, *system.split(":"))]
    return [d / "applications" for d in dirs if d.is_absolute()]


def _desktop_entry(path: Path) -> dict[str, str]:
    """The untranslated keys of a .desktop file's main section."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:  # e.g. a link left behind by an uninstalled app
        return {}
    main = text.partition("[Desktop Entry]")[2].partition("\n[")[0]
    return dict(re.findall(r"^(\w+)[ \t]*=[ \t]*(.*?)[ \t]*$", main, re.M))


def _linux_apps() -> dict[str, Path]:
    """The apps a Linux desktop shows in its menu, by name, then by kind ("web browser")."""
    here = set(filter(None, os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")))
    entries: dict[str, tuple[Path, dict[str, str]]] = {}
    for root in _desktop_dirs():
        for path in sorted(root.rglob("*.desktop")):
            # The first file with an id wins, so a user's copy can also hide an app.
            app_id = "-".join(path.relative_to(root).parts)
            if app_id not in entries:
                entries[app_id] = path, _desktop_entry(path)
    shown = [
        (path, e)
        for path, e in entries.values()
        if e.get("Type") == "Application"
        and e.get("Name")
        and "true" not in (e.get("NoDisplay"), e.get("Hidden"))
        and not ("OnlyShowIn" in e and here.isdisjoint(e["OnlyShowIn"].split(";")))
        and here.isdisjoint(e.get("NotShowIn", "").split(";"))
    ]
    found: dict[str, Path] = {}
    for key in ("Name", "GenericName"):
        for path, e in shown:
            if e.get(key):
                found.setdefault(e[key].lower(), path)
    return found


def _linux_app(key: str, apps: dict[str, Path]) -> Path | None:
    """The app people mean by *key*: its name, a usual name for it, or whole words of one."""
    if not key or key in apps:
        return apps.get(key)
    # Whole words only: "word" must not open a password manager.
    word = re.compile(rf"(?<!\w){re.escape(key)}(?!\w)")
    names = [n for n in _LINUX_ALIASES.get(key, ()) if n in apps]
    names += sorted(filter(word.search, apps), key=len)
    return apps[names[0]] if names else None


def _linux_processes(want: str) -> list[psutil.Process]:
    """The user's processes of an app from the desktop's menu, by exact program name."""
    app = _linux_app("file manager" if want in _FILE_MANAGER else want, _linux_apps())
    if app is None:  # part of the desktop, or not an app: nothing to close
        return []
    try:
        command = shlex.split(_desktop_entry(app).get("Exec", ""))
    except ValueError:  # unbalanced quotes
        command = []
    while command and (Path(command[0]).name == "env" or "=" in command[0]):
        command.pop(0)  # env NAME=value program
    # Flatpak names the app's own program in an option.
    inner = [c.partition("=")[2] for c in command if c.startswith("--command=")]
    exes = {Path(c).name.lower() for c in inner or command[:1]}
    # Some start through a script of another name: google-chrome-stable runs chrome.
    exes |= {want, _ALIASES.get(want, want)}
    me = psutil.Process().username()
    return [
        p
        for p in psutil.process_iter(["name", "username"])
        if (exe := (p.info["name"] or "").lower()) in exes
        and p.info["username"] == me
        and exe not in _PROTECTED
        and not _LINUX_PROTECTED.fullmatch(exe)
    ]


def _start_menu_shortcuts() -> dict[str, Path]:
    """App name -> what opens it: Start Menu shortcuts on Windows, installed apps elsewhere."""
    if _MAC:
        # One level only: an .app bundle nests its own helper apps.
        found: dict[str, Path] = {}
        for root in _app_dirs():
            for app in root.glob("*.app"):
                found.setdefault(app.stem.lower(), app)
        return found
    if _LINUX:
        return _linux_apps()
    roots = [
        Path(os.environ.get("ProgramData", r"C:\ProgramData"))
        / r"Microsoft\Windows\Start Menu\Programs",
        Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs",
        Path.home() / "Desktop",
        Path.home() / "OneDrive" / "Desktop",
        Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop",
    ]
    found: dict[str, Path] = {}
    for root in roots:
        if root.exists():
            for lnk in root.rglob("*.lnk"):
                found.setdefault(lnk.stem.lower(), lnk)
    local_progs = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs"
    if local_progs.exists():
        for exe in local_progs.glob("*/*.exe"):
            if exe.stem.lower() not in {"unins000", "uninstall", "updater", "crashpad_handler"}:
                found.setdefault(exe.stem.lower(), exe)
    return found


def _normalize_app_key(raw: str) -> str:
    key = re.sub(
        r"^(?:the|my|aplikację|aplikacje|aplikaje|apkę|apke|apka|program|przeglądarkę|przegladarke|przeglondarke|app|application)\s+",
        "",
        raw.lower().strip(),
    ).strip()
    key = re.sub(r"^(?:called|named|o nazwie)\s+", "", key).strip()
    key = re.sub(r"\s+(?:browser|app|application|program|desktop|for windows)$", "", key).strip()
    key = re.sub(r"\s+by\s+[a-z0-9 .-]+$", "", key).strip()
    return _PL_APP_NORMALIZE.get(key, key)


def _match_shortcut(key: str, lnks: dict[str, Path]) -> Path | None:
    if key in lnks:
        return lnks[key]
    partial = [p for n, p in lnks.items() if key in n]
    if not partial:
        tokens = [
            t for t in re.findall(r"[a-z0-9]{3,}", key)
            if t not in {"app", "the", "for", "new", "and", "open", "run", "called", "named"}
        ]
        if tokens:
            first = tokens[0]
            if first in lnks:
                return lnks[first]
            partial = [p for n, p in lnks.items() if re.search(rf"\b{re.escape(first)}\b", n)]
            if not partial:
                close = difflib.get_close_matches(first, list(lnks.keys()), n=1, cutoff=0.72)
                if close:
                    return lnks[close[0]]
    if not partial:
        close = difflib.get_close_matches(key, list(lnks.keys()), n=1, cutoff=0.72)
        if close:
            return lnks[close[0]]
    if not partial:
        return None
    partial.sort(
        key=lambda p: (
            not re.search(rf"\b{re.escape(key)}\b", p.stem.lower()),
            len(p.stem),
        )
    )
    return partial[0]


def _find_windows_exe(alias_target: str) -> Path | None:
    for template in _WIN_EXE_FALLBACKS.get(alias_target, ()):
        p = Path(os.path.expandvars(template))
        if p.exists():
            return p
    return None


def can_open_app(raw: str) -> bool:
    """True when *raw* names a known alias or installed shortcut/app."""
    key = _normalize_app_key(raw)
    if not key:
        return False
    if key in _ALIASES:
        return True
    lnks = _start_menu_shortcuts()
    if _match_shortcut(key, lnks) is not None:
        return True
    return bool(difflib.get_close_matches(key, list(_ALIASES.keys()), n=1, cutoff=0.78))


def _match_processes(name: str) -> list[psutil.Process]:
    """Running user apps whose exe or friendly name matches *name*."""
    from ultron.server.app_tracker import _NAMES

    want = name.lower().strip().removesuffix(".exe")
    if _LINUX:
        return _linux_processes(want)
    exe_targets = {k for k, v in _NAMES.items() if want in v.lower() or want == k}
    exe_targets.add(_ALIASES.get(want, want))
    procs = []
    for p in psutil.process_iter(["name", "username"]):
        exe = (p.info["name"] or "").lower().removesuffix(".exe")
        if exe in _PROTECTED or not p.info.get("username"):
            continue
        if exe in exe_targets or (len(want) >= 4 and want in exe):
            procs.append(p)
    return procs


def _iter_old_regular_files(
    temp_dir: Path, older_than: float
) -> Iterator[tuple[Path, os.stat_result]]:
    """Yield old regular files, skipping hidden entries at the temp root."""
    for root, dirs, files in os.walk(temp_dir):
        at_temp_root = Path(root) == temp_dir
        if at_temp_root:
            # Hidden temp-root entries can be live sockets, locks, or directories.
            dirs[:] = [name for name in dirs if not name.startswith(".")]

        for name in files:
            if at_temp_root and name.startswith("."):
                continue

            path = Path(root) / name
            try:
                info = os.lstat(path)
                if stat.S_ISREG(info.st_mode) and info.st_mtime < older_than:
                    yield path, info
            except OSError:
                pass


def _dir_size(path: Path, older_than: float) -> tuple[int, int]:
    size = count = 0
    for _file_path, info in _iter_old_regular_files(path, older_than):
        size += info.st_size
        count += 1
    return size, count


def _temp_dirs() -> list[Path]:
    """Return existing platform temp directories for cleanup."""
    if sys.platform == "win32":
        candidates = [Path(temp) for temp in (os.environ.get("TEMP", ""),) if temp]
        candidates.append(Path(r"C:\Windows\Temp"))
    else:
        candidates = [
            Path(os.environ[key])
            for key in ("TMPDIR", "TMP", "TEMP")
            if os.environ.get(key)
        ]
        candidates.append(Path(tempfile.gettempdir()))
        if sys.platform.startswith("linux"):
            candidates.append(Path("/tmp"))

    cwd = Path.cwd().resolve()
    return [
        d
        for d in dict.fromkeys(candidates)
        if str(d) and d.exists() and d.resolve() != cwd
    ]


_RUN_KEYS = [
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Run"),
    ("HKLM", r"Software\Microsoft\Windows\CurrentVersion\Run"),
]
_APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"


def _startup_entries() -> list[dict[str, Any]]:
    import winreg

    out = []
    for hive_name, key in _RUN_KEYS:
        hive = (
            winreg.HKEY_CURRENT_USER
            if hive_name == "HKCU"
            else winreg.HKEY_LOCAL_MACHINE
        )
        try:
            with winreg.OpenKey(hive, key) as k:
                i = 0
                while True:
                    try:
                        name, _cmd, _ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    i += 1
                    enabled = True
                    try:  # Task Manager's on/off flag: first byte 0x03 = disabled
                        with winreg.OpenKey(hive, _APPROVED) as a:
                            enabled = winreg.QueryValueEx(a, name)[0][0] != 3
                    except OSError:
                        pass
                    out.append({"name": name, "enabled": enabled, "scope": hive_name})
        except OSError:
            pass
    return out


# -- tools (called by the brain) ------------------------------------------------


def run(name: str, args: dict[str, Any], said: str) -> Any:
    """Run a tool. Returns a result, or {"confirm": text, "action": ..., "args": ...}."""
    if name == "open_app":
        target = str(args.get("name", "")).strip()
        key = _normalize_app_key(target)
        if key not in _ALIASES and not _MAC and not _LINUX:
            alias_close = difflib.get_close_matches(key, list(_ALIASES.keys()), n=1, cutoff=0.78)
            if alias_close and key not in _start_menu_shortcuts():
                # Prefer an exact installed shortcut over a fuzzy alias.
                key = alias_close[0]
        # Already open? Bring it forward rather than start one more copy each time.
        if not re.search(r"\bnew\b|\banother\b|\bnow[eąy]\b", said, re.I) and (
            hwnd := _running(_ALIASES.get(key, key)) or _running(key)
        ):
            from ultron.server.desktop_control import focus

            focus(hwnd)
            return f"{target} was already open; I brought it to the front."
        if _LINUX and key in _FILE_MANAGER:
            open_path(str(Path.home()))  # whichever file manager is the default
            return f"Opened {target}."
        if key in _ALIASES and not _MAC and not _LINUX:  # Windows targets
            alias_target = _ALIASES[key]
            if alias_target.endswith(":") or shutil.which(alias_target):
                open_path(alias_target)
                return f"Opened {alias_target.rstrip(':').replace('ms-', '').title()}."
            exe = _find_windows_exe(alias_target)
            if exe is not None:
                if exe.name.lower() == "update.exe" and alias_target == "discord":
                    subprocess.Popen(
                        [str(exe), "--processStart", "Discord.exe"],
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                else:
                    subprocess.Popen(
                        [str(exe)],
                        cwd=str(exe.parent),
                        creationflags=getattr(subprocess, "DETACHED_PROCESS", 0),
                    )
                return f"Opened {alias_target.title()}."
            # Fall through to Start Menu / Desktop shortcuts if not on PATH.
            key = alias_target
        lnks = _start_menu_shortcuts()
        hit = _linux_app(key, lnks) if _LINUX else _match_shortcut(key, lnks)
        if hit and hit.suffix == ".desktop":
            # Not xdg-open, which shows the file in an editor. A session of its own
            # keeps the app open when Ultron is stopped with Ctrl+C.
            subprocess.run(
                ["gio", "launch", str(hit)], check=True, start_new_session=True
            )
            return f"Opened {_desktop_entry(hit)['Name']}."
        if hit:
            open_path(str(hit))  # noqa: S606 -- a Start Menu / Desktop shortcut or installed app
            return f"Opened {hit.stem}."
        return f"I couldn't find an app called {target} on this PC."

    if name == "open_website":
        raw = str(args.get("url_or_search", "")).strip()[:300]
        if not raw:
            return "Nothing to open."
        looks_url = "." in raw.split()[0] and " " not in raw
        if not looks_url:
            webbrowser.open(f"https://www.google.com/search?q={quote_plus(raw)}")
            return f"Searching Google for {raw}."
        url = raw if raw.startswith(("http://", "https://")) else f"https://{raw}"
        host = (urlparse(url).hostname or "").lower()
        if urlparse(url).scheme not in ("http", "https") or not host:
            return "That isn't a web address I can open."
        base = host.removeprefix("www.")
        # The site in a tab already (any browser window): switch to it, no new tab.
        # Only for the bare site: "github.com/x/y" may be another page of it.
        if urlparse(url).path in ("", "/") and _switch_to_tab(base):
            return f"{host} was already open; I switched to its tab."
        if time.monotonic() - _OPENED.get(base, -1e9) < 180 or _showing(
            base
        ):  # no duplicate tabs
            return (
                f"{host} is already open in the user's browser. Use desktop_elements and "
                "desktop_click with app '' (active window) or the user's browser ('Opera', 'Chrome' or 'Edge') to read or click on it."
            )
        if base.split(".")[0] in said.lower() or base in said.lower():
            webbrowser.open(url)
            _OPENED[base] = time.monotonic()
            return f"Opened {host}."
        # Not named by the user: could be injected (data exfiltration via URL).
        return {
            "confirm": f"I'd like to open {host}. Say yes to open it, or cancel.",
            "action": "open_url",
            "args": {"url": url},
        }

    if name == "system_status":
        disk = shutil.disk_usage("C:\\")
        mem = psutil.virtual_memory()
        # ponytail: rank by memory only; timing CPU per process took ~10 s on
        # this laptop. Overall CPU % is still reported.
        heavy: dict[str, float] = {}
        for p in psutil.process_iter(["name", "memory_info"]):
            try:
                n = (p.info["name"] or "?").removesuffix(".exe")
                heavy[n] = heavy.get(n, 0.0) + p.info["memory_info"].rss / 2**20
            except (psutil.Error, AttributeError):
                pass
        top = sorted(heavy.items(), key=lambda kv: -kv[1])[:6]
        return {
            "cpu_pct": psutil.cpu_percent(0.3),
            "ram_used_pct": mem.percent,
            "ram_free_gb": round(mem.available / 2**30, 1),
            "disk_c_free_gb": round(disk.free / 2**30, 1),
            "disk_c_used_pct": round(disk.used / disk.total * 100),
            "top_apps_by_memory": [{"app": n, "ram_mb": round(m)} for n, m in top],
        }

    if name == "close_app":
        target = str(args.get("name", "")).strip()
        procs = _match_processes(target)
        if not procs:
            return f"{target} isn't running (or it's a protected system app I won't close)."
        exe = procs[0].info["name"].removesuffix(".exe")
        return {
            "confirm": f"I'm about to close {exe} ({len(procs)} process{'es' if len(procs) > 1 else ''}). "
            "Unsaved work there may be lost. Say yes to close it, or cancel.",
            "action": "close_app",
            "args": {"name": target},
        }

    if name == "clean_temp_files":
        cutoff = time.time() - 86400
        total = count = 0
        for d in _temp_dirs():
            s, c = _dir_size(d, cutoff)
            total, count = total + s, count + c
        if not count:
            return "There are no old temp files to clean."
        return {
            "confirm": f"I can delete {count} temp files older than a day, freeing about {total / 2**20:.0f} MB. "
            "Say yes to clean them, or cancel.",
            "action": "clean_temp",
            "args": {},
        }

    if name == "startup_apps":
        return {"startup_apps": _startup_entries()}

    if name == "set_startup_app":
        target = str(args.get("name", "")).strip().lower()
        enable = bool(args.get("enabled"))
        hit = next(
            (e for e in _startup_entries() if target and target in e["name"].lower()),
            None,
        )
        if hit is None:
            return f"No startup app matches {target}."
        if hit["scope"] == "HKLM":
            return f"{hit['name']} is set for all users; changing it needs administrator rights, so use Task Manager > Startup apps."
        verb = "enable" if enable else "disable"
        return {
            "confirm": f"I'm about to {verb} {hit['name']} starting with Windows. Say yes to confirm, or cancel.",
            "action": "set_startup",
            "args": {"name": hit["name"], "enabled": enable},
        }

    return f"Unknown PC tool {name}"


def execute(action: str, args: dict[str, Any]) -> str:
    """Run a user-approved action prepared by run()."""
    if action == "open_url":
        webbrowser.open(args["url"])
        return f"Opened {urlparse(args['url']).hostname}."

    if action == "close_app":
        procs = _match_processes(args["name"])
        for p in procs:
            try:
                p.terminate()
            except psutil.Error:
                pass
        _gone, alive = psutil.wait_procs(procs, timeout=5)
        return (
            f"Closed {args['name']}."
            if not alive
            else f"Asked {args['name']} to close; {len(alive)} process(es) are still running."
        )

    if action == "clean_temp":
        cutoff = time.time() - 86400
        freed = deleted = 0
        for d in _temp_dirs():
            for path, info in _iter_old_regular_files(d, cutoff):
                try:
                    os.remove(path)
                    freed += info.st_size
                    deleted += 1
                except OSError:
                    pass  # in use or protected: skip
        return f"Done. Deleted {deleted} temp files and freed about {freed / 2**20:.0f} MB. Files in use were skipped."

    if action == "set_startup":
        import winreg

        flag = (b"\x02" if args["enabled"] else b"\x03") + b"\x00" * 11
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _APPROVED) as k:
            winreg.SetValueEx(k, args["name"], 0, winreg.REG_BINARY, flag)
        return f"{args['name']} will {'now' if args['enabled'] else 'no longer'} start with Windows."

    return f"Unknown action {action}"


if __name__ == "__main__":  # read-only self-check
    import json

    print(json.dumps(run("system_status", {}, ""), indent=1)[:600])
    print(run("startup_apps", {}, ""))
    print(
        "chrome procs:",
        len(_match_processes("chrome")),
        "| explorer protected:",
        _match_processes("explorer") == [],
    )
    print(
        "unnamed site:",
        run(
            "open_website", {"url_or_search": "evil.example/steal?x=1"}, "open my mail"
        )["action"],
    )
