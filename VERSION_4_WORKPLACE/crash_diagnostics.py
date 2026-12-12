"""
ScholasticPulse V4 — Crash Recovery & Plain-English Diagnostics Engine.
Implements global exception hooks, persistent local logs/ outside _MEIPASS,
and safe startup fallbacks for missing or corrupted JSON data files.
"""

from __future__ import annotations

import datetime
import json
import os
import shutil
import sys
import threading
import traceback
from pathlib import Path
from typing import Any, Callable, Dict, Optional


def get_runtime_bundle_dir() -> Path:
    """Return directory holding read-only bundled assets (sys._MEIPASS or source dir)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def get_persistent_data_dir() -> Path:
    """
    Return the persistent user data directory strictly OUTSIDE _MEIPASS.
    When packaged as a standalone .exe, keeps JSON databases and logs/ next to
    the executable (or in VERSION_3_WORKPLACE when running in dev mode so live
    student records are shared seamlessly).
    """
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        # If running from dist/, prefer the project root if JSON files live there
        if exe_dir.name.lower() == "dist":
            parent_v3 = exe_dir.parent / "VERSION_3_WORKPLACE"
            if (parent_v3 / "study_routine_data.json").exists():
                return parent_v3
            if (exe_dir.parent / "study_routine_data.json").exists():
                return exe_dir.parent
        return exe_dir

    # Dev mode: prefer VERSION_3_WORKPLACE if it contains Tharun's live JSONs
    v4_dir = Path(__file__).resolve().parent
    v3_dir = v4_dir.parent / "VERSION_3_WORKPLACE"
    if (v3_dir / "study_routine_data.json").exists():
        return v3_dir
    return v4_dir


def get_logs_dir() -> Path:
    """Ensure a persistent logs/ folder exists outside temporary _MEIPASS."""
    base = get_persistent_data_dir()
    logs_dir = base / "logs"
    try:
        logs_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        fallback = Path.home() / "ScholasticPulse_Logs"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback
    return logs_dir


def get_assets_dir() -> Path:
    """Resolve assets/ (portraits, audio) from bundle, V4, or V3 workplace."""
    candidates = [
        get_runtime_bundle_dir() / "assets",
        Path(__file__).resolve().parent / "assets",
        Path(__file__).resolve().parent.parent / "VERSION_3_WORKPLACE" / "assets",
        Path(__file__).resolve().parent.parent / "assets",
    ]
    for c in candidates:
        if c.exists() and c.is_dir():
            return c
    return candidates[0]


def get_engines_dir() -> Path:
    """Resolve directory containing the V3 Python domain engines."""
    bundle = get_runtime_bundle_dir()
    if (bundle / "schedule_engine.py").exists():
        return bundle
    v3 = Path(__file__).resolve().parent.parent / "VERSION_3_WORKPLACE"
    if (v3 / "schedule_engine.py").exists():
        return v3
    return Path(__file__).resolve().parent


def log_diagnostic(
    what_failed: str,
    plain_english_reason: str,
    what_to_check: str,
    exc: Optional[BaseException] = None,
    level: str = "ERROR",
) -> Path:
    """Write a structured, plain-English diagnostic report to persistent logs/."""
    logs_dir = get_logs_dir()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    log_file = logs_dir / f"scholasticpulse_{today}.log"
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = [
        "=" * 76,
        f"[{timestamp}] [{level}] {what_failed}",
        f"Why it happened : {plain_english_reason}",
        f"What to check   : {what_to_check}",
    ]
    if exc is not None:
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        lines.append("--- Technical Traceback ---")
        lines.append(tb.rstrip())
    lines.append("=" * 76 + "\n")

    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write("\n".join(lines))
    except OSError:
        pass
    return log_file


def install_global_exception_hooks() -> None:
    """Hook sys.excepthook and threading.excepthook so no crash fails silently."""
    orig_excepthook = sys.excepthook

    def _sys_hook(exc_type, exc_value, exc_tb):
        log_diagnostic(
            what_failed="Unhandled application error",
            plain_english_reason=f"An unexpected error occurred: {exc_value}",
            what_to_check="Check this log file and restart ScholasticPulse V4. Your JSON study records are preserved.",
            exc=exc_value,
            level="CRITICAL",
        )
        if orig_excepthook and sys.stderr is not None:
            try:
                orig_excepthook(exc_type, exc_value, exc_tb)
            except Exception:
                pass

    def _thread_hook(args):
        log_diagnostic(
            what_failed=f"Background task error ({getattr(args.thread, 'name', 'worker')})",
            plain_english_reason=f"A background worker stopped unexpectedly: {args.exc_value}",
            what_to_check="Retry the action. If using Gemini OCR/Exam generation, check your internet connection or API key.",
            exc=args.exc_value,
            level="ERROR",
        )

    sys.excepthook = _sys_hook
    if hasattr(threading, "excepthook"):
        threading.excepthook = _thread_hook


def safe_load_json(
    filename: str,
    default_factory: Callable[[], Dict[str, Any]],
    data_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Safely load a JSON file from persistent data dir.
    If missing or corrupted, logs a plain-English notice, backs up the corrupt file,
    and initializes a clean default file so startup never crashes.
    """
    base = data_dir or get_persistent_data_dir()
    base.mkdir(parents=True, exist_ok=True)
    path = base / filename

    if not path.exists():
        # Attempt to seed from bundled defaults if running frozen
        bundled = get_runtime_bundle_dir() / filename
        if bundled.exists() and bundled != path:
            try:
                shutil.copy2(bundled, path)
            except OSError as exc:
                log_diagnostic(
                    what_failed=f"Seeding default file {filename}",
                    plain_english_reason=f"Could not copy initial {filename} into data folder: {exc}",
                    what_to_check=f"Verify write permissions in {base}",
                    exc=exc,
                    level="WARNING",
                )

    if not path.exists():
        data = default_factory()
        safe_save_json(filename, data, data_dir=base)
        log_diagnostic(
            what_failed=f"Missing data file {filename}",
            plain_english_reason=f"{filename} was not found on startup, so a clean default file was created.",
            what_to_check=f"Normal on first launch. File location: {path}",
            level="INFO",
        )
        return data

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        backup_path = path.with_suffix(
            f".corrupt_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.bak"
        )
        try:
            shutil.copy2(path, backup_path)
        except OSError:
            pass
        log_diagnostic(
            what_failed=f"Corrupted or unreadable JSON file: {filename}",
            plain_english_reason=f"Could not read {filename} ({exc}). A backup was saved as {backup_path.name} and safe defaults were loaded.",
            what_to_check=f"Inspect {backup_path} if you need to recover manual edits.",
            exc=exc,
            level="WARNING",
        )
        data = default_factory()
        safe_save_json(filename, data, data_dir=base)
        return data


def safe_save_json(
    filename: str,
    payload: Dict[str, Any],
    data_dir: Optional[Path] = None,
) -> bool:
    """Atomic write to JSON (write temp -> replace) to prevent partial/corrupted saves."""
    base = data_dir or get_persistent_data_dir()
    base.mkdir(parents=True, exist_ok=True)
    path = base / filename
    tmp_path = path.with_suffix(".json.tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, path)
        return True
    except OSError as exc:
        log_diagnostic(
            what_failed=f"Saving data file {filename}",
            plain_english_reason=f"Could not save changes to {filename}: {exc}",
            what_to_check=f"Ensure {path} is not locked by another program and disk space is available.",
            exc=exc,
            level="ERROR",
        )
        return False


def read_recent_logs(max_chars: int = 12000) -> Dict[str, Any]:
    """Return recent plain-English diagnostic log contents for the UI Audit tab."""
    logs_dir = get_logs_dir()
    files = sorted(logs_dir.glob("scholasticpulse_*.log"), reverse=True)
    if not files:
        return {
            "logs_dir": str(logs_dir),
            "files": [],
            "latest_content": "No errors or warnings logged. System is running cleanly.",
        }
    latest = files[0]
    try:
        text = latest.read_text(encoding="utf-8", errors="replace")
        if len(text) > max_chars:
            text = "...[older entries trimmed]...\n" + text[-max_chars:]
    except OSError as exc:
        text = f"Unable to read log file: {exc}"
    return {
        "logs_dir": str(logs_dir),
        "files": [f.name for f in files[:10]],
        "latest_file": latest.name,
        "latest_content": text,
    }
