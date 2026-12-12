"""
ScholasticPulse V4 — PyWebView Python-JS Bridge API.
Connects the modern HTML5/ES6/CSS3 UI directly to all battle-tested V3 Python
engines (Schedule Balancer, Universal Diary Importer, Study Ledger, Face A
Question Paper Architect, Face B CBSE Evaluator, Error Bank, and Crash Diagnostics).
"""

from __future__ import annotations

import copy
import datetime
import json
import os
import shutil
import sys
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

from auto_updater import AutoUpdationManager
from crash_diagnostics import (
    get_assets_dir,
    get_engines_dir,
    get_logs_dir,
    get_persistent_data_dir,
    log_diagnostic,
    read_recent_logs,
    safe_load_json,
    safe_save_json,
)

# Make V3 domain engines importable
_ENGINES_DIR = str(get_engines_dir())
if _ENGINES_DIR not in sys.path:
    sys.path.insert(0, _ENGINES_DIR)


# ---------------------------------------------------------------------------
# Pure-English Shinobi Theme Definitions (0 CJK characters)
# ---------------------------------------------------------------------------
SHINOBI_THEMES: List[Dict[str, str]] = [
    {
        "id": "naruto_sage",
        "name": "Naruto Sage Mode",
        "character": "Naruto Uzumaki",
        "title": "SAGE OF SIX PATHS — FOCUS SCROLL",
        "jutsu": "Sage Art: Rasenshuriken of Precision",
        "rank": "S-RANK MASTER",
        "quote": "Hard work is worthless for those that don't believe in themselves. Finish every step cleanly.",
        "portrait": "naruto/naruto_sage.jpg",
        "accent": "#f97316",
        "accent2": "#facc15",
        "bg": "#0b1120",
        "surface": "#111a2e",
        "surface2": "#18243f",
    },
    {
        "id": "kakashi_lightning",
        "name": "Kakashi Lightning",
        "character": "Kakashi Hatake",
        "title": "COPY NINJA — TACTICAL DISCIPLINE SCROLL",
        "jutsu": "Lightning Blade: Calm Execution",
        "rank": "ANBU CAPTAIN",
        "quote": "Knowing what it feels like to be in pain is exactly why we try to be sharp and prepared.",
        "portrait": "naruto/kakashi_hatake.jpg",
        "accent": "#38bdf8",
        "accent2": "#818cf8",
        "bg": "#09101d",
        "surface": "#111b2e",
        "surface2": "#192842",
    },
    {
        "id": "sasuke_chidori",
        "name": "Sasuke Chidori",
        "character": "Sasuke Uchiha",
        "title": "SHADOW HOKAGE — RAZOR ACCURACY SCROLL",
        "jutsu": "Chidori Stream: Zero-Error Strike",
        "rank": "SHADOW ELITE",
        "quote": "Focus your chakra into a single point. One clean solution beats ten rushed guesses.",
        "portrait": "naruto/sasuke_chidori.jpg",
        "accent": "#8b5cf6",
        "accent2": "#38bdf8",
        "bg": "#0a0918",
        "surface": "#14122b",
        "surface2": "#1d1a3d",
    },
    {
        "id": "itachi_sharingan",
        "name": "Itachi Sharingan",
        "character": "Itachi Uchiha",
        "title": "UCHIHA PRODIGY — DEEP RECALL SCROLL",
        "jutsu": "Mangekyo Insight: Pattern Mastery",
        "rank": "PRODIGY RANK",
        "quote": "Knowledge and awareness are vague, and perhaps better called illusions—test yourself until certain.",
        "portrait": "naruto/itachi_uchiha.jpg",
        "accent": "#ef4444",
        "accent2": "#f59e0b",
        "bg": "#12090c",
        "surface": "#1e1015",
        "surface2": "#2b161e",
    },
    {
        "id": "minato_flash",
        "name": "Minato Flash",
        "character": "Minato Namikaze",
        "title": "YELLOW FLASH — SPEED & ACCURACY SCROLL",
        "jutsu": "Flying Thunder God: Time Mastery",
        "rank": "FOURTH HOKAGE",
        "quote": "Speed comes from clarity, not panic. Master the formula and every problem falls in seconds.",
        "portrait": "naruto/minato_flash.jpg",
        "accent": "#eab308",
        "accent2": "#38bdf8",
        "bg": "#0c111d",
        "surface": "#141d30",
        "surface2": "#1c2842",
    },
    {
        "id": "leaf_village",
        "name": "Leaf Village Emerald",
        "character": "Hidden Leaf Academy",
        "title": "WILL OF FIRE — DAILY HABIT SCROLL",
        "jutsu": "Will of Fire: Unbroken Consistency",
        "rank": "JONIN MENTOR",
        "quote": "Where the tree leaves dance, one shall find flames. Small daily habits build unshakable mastery.",
        "portrait": "naruto/leaf_village.jpg",
        "accent": "#10b981",
        "accent2": "#f59e0b",
        "bg": "#071412",
        "surface": "#0e221e",
        "surface2": "#15322c",
    },
]


def _default_routine() -> Dict[str, Any]:
    return {
        "subjects": [
            {"id": "sub_math", "name": "Mathematics", "gravity": 3, "exam_soon": False},
            {"id": "sub_phy_sci", "name": "Physical Science", "gravity": 3, "exam_soon": False},
            {"id": "sub_bio_sci", "name": "Biological Science", "gravity": 3, "exam_soon": False},
            {"id": "sub_soc_sci", "name": "Social Science", "gravity": 2, "exam_soon": False},
            {"id": "sub_tamil", "name": "Tamil", "gravity": 2, "exam_soon": False},
            {"id": "sub_eng", "name": "English", "gravity": 2, "exam_soon": False},
            {"id": "sub_hindi", "name": "Hindi", "gravity": 2, "exam_soon": False},
        ],
        "theme": "naruto_sage",
        "last_naruto_theme_index": 0,
        "tharun_level": 1,
        "selected_language": "English (Language)",
        "habit_streak": 4,
        "study_history": {},
    }


def _default_diary() -> Dict[str, Any]:
    return {
        "student_name": "Tharun",
        "school": "Senthil Public School",
        "format_version": "1.0",
        "diary_entries": [],
    }


def _default_audit() -> Dict[str, Any]:
    return {
        "student_name": "Tharun",
        "school": "Senthil Public School",
        "version": "1.2",
        "subject_occurrence_audit": {"subjects": []},
        "total_variance_records": 0,
        "total_extensions_recorded": 0,
        "extension_events": [],
        "monthly_parent_reports": [],
    }


def _load_normalized_error_bank(data_dir: Path) -> Dict[str, Any]:
    raw = safe_load_json("student_error_bank.json", lambda: [], data_dir)
    if isinstance(raw, list):
        return {"errors": raw, "_raw_is_list": True}
    if isinstance(raw, dict):
        return {"errors": raw.get("errors", []), "_raw_is_list": False}
    return {"errors": [], "_raw_is_list": True}


def _save_normalized_error_bank(data_dir: Path, bank: Dict[str, Any]) -> None:
    if bank.get("_raw_is_list", True):
        safe_save_json("student_error_bank.json", bank.get("errors", []), data_dir)
    else:
        safe_save_json("student_error_bank.json", {"student_name": "Tharun", "errors": bank.get("errors", [])}, data_dir)


def _safe_wrap(action_name: str, fn, *args, **kwargs) -> Dict[str, Any]:
    """Execute an API method with structured plain-English error reporting."""
    try:
        data = fn(*args, **kwargs)
        return {"ok": True, "data": data}
    except Exception as exc:
        log_path = log_diagnostic(
            what_failed=f"API action: {action_name}",
            plain_english_reason=str(exc),
            what_to_check="Check the Diagnostics tab or logs/ folder for full details.",
            exc=exc,
            level="ERROR",
        )
        return {
            "ok": False,
            "error": str(exc),
            "log_file": str(log_path),
            "trace": traceback.format_exc(limit=4),
        }


class ScholasticPulseAPI:
    """Exposed to JavaScript via window.pywebview.api."""

    def __init__(self) -> None:
        self._window = None
        self.data_dir: Path = get_persistent_data_dir()
        self.assets_dir: Path = get_assets_dir()
        self.exam_vault_dir: Path = self._resolve_exam_vault_dir()
        self._undo_stack: List[Dict[str, Any]] = []
        self._redo_stack: List[Dict[str, Any]] = []
        self.auto_updater = AutoUpdationManager(
            data_dir=self.data_dir,
            on_sync_complete=self._notify_frontend_sync,
        )

    def _notify_frontend_sync(self, status: Dict[str, Any]) -> None:
        """Push a lightweight JS refresh event to the PyWebView window when auto-sync completes."""
        if self._window is None:
            return
        try:
            payload = json.dumps(status, ensure_ascii=False)
            self._window.evaluate_js(f"window.__onScholasticAutoSync && window.__onScholasticAutoSync({payload});")
        except Exception:
            pass

    def attach_window(self, window) -> None:
        self._window = window

    def _resolve_exam_vault_dir(self) -> Path:
        candidates = [
            self.data_dir / "EXAM_SYSTEM_V3",
            Path(__file__).resolve().parent.parent / "EXAM_SYSTEM_V3",
            self.data_dir / "EXAM_SYSTEM_V4",
        ]
        for c in candidates:
            if c.exists():
                return c
        candidates[0].mkdir(parents=True, exist_ok=True)
        return candidates[0]

    # ------------------------------------------------------------------
    # Transactional Undo / Redo (clean-undo-and-rollback-protocol)
    # ------------------------------------------------------------------
    def _capture_snapshot(self, label: str) -> None:
        snap = {
            "label": label,
            "routine": safe_load_json("study_routine_data.json", _default_routine, self.data_dir),
            "diary": safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir),
        }
        self._undo_stack.append(snap)
        if len(self._undo_stack) > 25:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo_last_action(self) -> Dict[str, Any]:
        def _do():
            if not self._undo_stack:
                return {"changed": False, "message": "Nothing to undo."}
            current = {
                "label": "Redo State",
                "routine": safe_load_json("study_routine_data.json", _default_routine, self.data_dir),
                "diary": safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir),
            }
            self._redo_stack.append(current)
            prev = self._undo_stack.pop()
            safe_save_json("study_routine_data.json", prev["routine"], self.data_dir)
            safe_save_json("tharun_diary_format.json", prev["diary"], self.data_dir)
            return {
                "changed": True,
                "label": prev["label"],
                "undo_depth": len(self._undo_stack),
                "redo_depth": len(self._redo_stack),
                "auto_sync": self.auto_updater.last_status,
            }

        return _safe_wrap("undo_last_action", _do)

    def redo_last_action(self) -> Dict[str, Any]:
        def _do():
            if not self._redo_stack:
                return {"changed": False, "message": "Nothing to redo."}
            current = {
                "label": "Undo State",
                "routine": safe_load_json("study_routine_data.json", _default_routine, self.data_dir),
                "diary": safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir),
            }
            self._undo_stack.append(current)
            nxt = self._redo_stack.pop()
            safe_save_json("study_routine_data.json", nxt["routine"], self.data_dir)
            safe_save_json("tharun_diary_format.json", nxt["diary"], self.data_dir)
            return {
                "changed": True,
                "label": nxt["label"],
                "undo_depth": len(self._undo_stack),
                "redo_depth": len(self._redo_stack),
                "auto_sync": self.auto_updater.last_status,
            }

        return _safe_wrap("redo_last_action", _do)

    # ------------------------------------------------------------------
    # Bootstrap & Settings
    # ------------------------------------------------------------------
    def get_bootstrap_state(self) -> Dict[str, Any]:
        def _do():
            routine = safe_load_json("study_routine_data.json", _default_routine, self.data_dir)
            diary = safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir)
            audit = safe_load_json("time_extension_audit.json", _default_audit, self.data_dir)
            error_bank = _load_normalized_error_bank(self.data_dir)
            portions = safe_load_json("tharun_exam_portions.json", lambda: {}, self.data_dir)

            # Audio manifest
            audio_manifest = []
            manifest_path = self.assets_dir / "naruto_audio" / "quotes_manifest.json"
            if manifest_path.exists():
                try:
                    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
                    if isinstance(raw, list):
                        audio_manifest = raw
                    elif isinstance(raw, dict):
                        audio_manifest = raw.get("quotes", [])
                except Exception:
                    audio_manifest = []

            # Auto-select latest diary date
            entries = diary.get("diary_entries", [])
            latest_date = entries[-1]["date"] if entries else datetime.date.today().isoformat()

            # Build initial schedule using V3 engine
            schedule = self._compute_schedule(
                routine=routine,
                diary=diary,
                target_date=latest_date,
                level=int(routine.get("tharun_level", 1)),
                selected_language=routine.get("selected_language", "English (Language)"),
                exam_mode=False,
                exam_subject="Mathematics",
                start_time="19:00",
            )

            return {
                "app_version": "4.0.0",
                "data_dir": str(self.data_dir),
                "exam_vault_dir": str(self.exam_vault_dir),
                "routine": routine,
                "diary": diary,
                "selected_date": latest_date,
                "schedule": schedule,
                "audit": audit,
                "error_bank": error_bank,
                "portions": portions,
                "themes": SHINOBI_THEMES,
                "audio_quotes": audio_manifest[:31],
                "undo_depth": len(self._undo_stack),
                "redo_depth": len(self._redo_stack),
                "auto_sync": self.auto_updater.last_status,
            }

        return _safe_wrap("get_bootstrap_state", _do)

    def _compute_schedule(
        self,
        routine: Dict[str, Any],
        diary: Dict[str, Any],
        target_date: str,
        level: int = 1,
        selected_language: str = "English (Language)",
        exam_mode: bool = False,
        exam_subject: str = "Mathematics",
        start_time: str = "19:00",
        pre_exam_mode: bool = False,
    ) -> Dict[str, Any]:
        """Call V3 TharunScheduleBalancer cleanly, normalizing return structure."""
        entries = diary.get("diary_entries", [])
        diary_items = []
        for entry in entries:
            if entry.get("date") == target_date:
                diary_items = entry.get("items", [])
                break

        try:
            from schedule_engine import TharunScheduleBalancer

            raw = TharunScheduleBalancer.generate_schedule(
                subjects=routine.get("subjects", []),
                diary_items=diary_items,
                current_level=level,
                selected_language=selected_language,
                exam_mode=exam_mode,
                exam_subject=exam_subject,
                start_time_str=start_time,
                pre_exam_mode=pre_exam_mode,
                target_date=target_date,
            )
            if isinstance(raw, dict):
                return raw
            if isinstance(raw, tuple) and len(raw) >= 2:
                return {"evening": raw[0], "morning": raw[1], "meta": raw[2] if len(raw) > 2 else {}}
            return {"evening": raw if isinstance(raw, list) else [], "morning": []}
        except Exception as exc:
            log_diagnostic(
                what_failed="Schedule generation via V3 engine",
                plain_english_reason=f"Fell back to safe local schedule builder because: {exc}",
                what_to_check="Verify schedule_engine.py is intact.",
                exc=exc,
                level="WARNING",
            )
            return self._fallback_schedule(diary_items, start_time)

    def _fallback_schedule(self, diary_items: List[Dict[str, Any]], start_time: str) -> Dict[str, Any]:
        """Zero-crash deterministic fallback schedule if engine ever raises."""
        evening = []
        h, m = 19, 0
        try:
            parts = start_time.split(":")
            h, m = int(parts[0]), int(parts[1])
        except Exception:
            pass
        cur = h * 60 + m
        for idx, item in enumerate(diary_items):
            dur = min(35, max(10, int(item.get("est_mins", 20))))
            if cur + dur > 22 * 60:
                break
            t_start = f"{cur // 60:02d}:{cur % 60:02d}"
            cur += dur
            t_end = f"{cur // 60:02d}:{cur % 60:02d}"
            evening.append(
                {
                    "time": f"{t_start} - {t_end}",
                    "title": f"{item.get('subject', 'Study')}: {item.get('task', '')}",
                    "subject": item.get("subject", "Study"),
                    "duration": dur,
                    "type": item.get("task_type", "written"),
                    "completed": bool(item.get("completed", False)),
                    "diary_index": idx,
                }
            )
            cur += 5
        return {"evening": evening, "morning": [], "fallback": True}

    def generate_schedule(self, params: Dict[str, Any]) -> Dict[str, Any]:
        def _do():
            routine = safe_load_json("study_routine_data.json", _default_routine, self.data_dir)
            diary = safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir)
            return self._compute_schedule(
                routine=routine,
                diary=diary,
                target_date=params.get("target_date", datetime.date.today().isoformat()),
                level=int(params.get("level", routine.get("tharun_level", 1))),
                selected_language=params.get("selected_language", routine.get("selected_language", "English (Language)")),
                exam_mode=bool(params.get("exam_mode", False)),
                exam_subject=params.get("exam_subject", "Mathematics"),
                start_time=params.get("start_time", "19:00"),
                pre_exam_mode=bool(params.get("pre_exam_mode", False)),
            )

        return _safe_wrap("generate_schedule", _do)

    def save_routine_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        def _do():
            self._capture_snapshot("Settings Update")
            routine = safe_load_json("study_routine_data.json", _default_routine, self.data_dir)
            for k, v in updates.items():
                routine[k] = v
            safe_save_json("study_routine_data.json", routine, self.data_dir)
            return {"routine": routine, "undo_depth": len(self._undo_stack)}

        return _safe_wrap("save_routine_settings", _do)

    # ------------------------------------------------------------------
    # Diary Operations & Universal Importer
    # ------------------------------------------------------------------
    def toggle_diary_item_complete(self, date_str: str, item_index: int, completed: bool) -> Dict[str, Any]:
        def _do():
            self._capture_snapshot(f"Toggle diary item {item_index + 1}")
            diary = safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir)
            for entry in diary.get("diary_entries", []):
                if entry.get("date") == date_str:
                    items = entry.get("items", [])
                    if 0 <= item_index < len(items):
                        items[item_index]["completed"] = bool(completed)
                        break
            safe_save_json("tharun_diary_format.json", diary, self.data_dir)
            return {"diary": diary, "undo_depth": len(self._undo_stack)}

        return _safe_wrap("toggle_diary_item_complete", _do)

    def add_diary_item(self, date_str: str, item: Dict[str, Any]) -> Dict[str, Any]:
        def _do():
            self._capture_snapshot("Add diary homework")
            diary = safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir)
            entries = diary.setdefault("diary_entries", [])
            target = next((e for e in entries if e.get("date") == date_str), None)
            if target is None:
                dt = datetime.date.fromisoformat(date_str)
                target = {
                    "date": date_str,
                    "display_date": dt.strftime("%d/%m/%Y"),
                    "efficiency_split_core": True,
                    "items": [],
                }
                entries.append(target)
                entries.sort(key=lambda e: e.get("date", ""))
            clean_item = {
                "subject": str(item.get("subject", "Mathematics")).strip(),
                "code": str(item.get("subject", "Math"))[:4],
                "task": str(item.get("task", "")).strip(),
                "task_type": str(item.get("task_type", "written")),
                "est_mins": max(5, min(60, int(item.get("est_mins", 20)))),
                "completed": False,
            }
            target["items"].append(clean_item)
            safe_save_json("tharun_diary_format.json", diary, self.data_dir)
            return {"diary": diary, "undo_depth": len(self._undo_stack)}

        return _safe_wrap("add_diary_item", _do)

    def delete_diary_item(self, date_str: str, item_index: int) -> Dict[str, Any]:
        def _do():
            self._capture_snapshot("Delete diary homework")
            diary = safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir)
            for entry in diary.get("diary_entries", []):
                if entry.get("date") == date_str:
                    items = entry.get("items", [])
                    if 0 <= item_index < len(items):
                        items.pop(item_index)
                        break
            safe_save_json("tharun_diary_format.json", diary, self.data_dir)
            return {"diary": diary, "undo_depth": len(self._undo_stack)}

        return _safe_wrap("delete_diary_item", _do)

    def import_diary_via_dialog(self) -> Dict[str, Any]:
        def _do():
            if self._window is None:
                raise RuntimeError("Native file dialog is only available inside the desktop app window.")
            import webview

            selected = self._window.create_file_dialog(
                webview.OPEN_DIALOG,
                allow_multiple=False,
                file_types=(
                    "School Diary Files (*.jpg;*.jpeg;*.png;*.pdf;*.docx;*.txt;*.json)",
                    "All Files (*.*)",
                ),
            )
            if not selected:
                return {"cancelled": True}
            file_path = selected[0]
            self._capture_snapshot(f"Import diary {Path(file_path).name}")
            from diary_importer import UniversalDiaryImporter

            target_json = str(self.data_dir / "tharun_diary_format.json")
            res = UniversalDiaryImporter.convert_any_file_to_json(file_path, target_json)
            diary = safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir)
            return {"cancelled": False, "file": Path(file_path).name, "result": res, "diary": diary}

        return _safe_wrap("import_diary_via_dialog", _do)

    def import_diary_raw_text(self, date_str: str, raw_text: str) -> Dict[str, Any]:
        def _do():
            self._capture_snapshot("Paste diary text")
            from diary_importer import UniversalDiaryImporter

            parsed_items = UniversalDiaryImporter.parse_raw_text_to_entries(raw_text)
            diary = safe_load_json("tharun_diary_format.json", _default_diary, self.data_dir)
            entries = diary.setdefault("diary_entries", [])
            target = next((e for e in entries if e.get("date") == date_str), None)
            if target is None:
                dt = datetime.date.fromisoformat(date_str)
                target = {
                    "date": date_str,
                    "display_date": dt.strftime("%d/%m/%Y"),
                    "efficiency_split_core": True,
                    "items": [],
                }
                entries.append(target)
                entries.sort(key=lambda e: e.get("date", ""))
            added = 0
            for it in parsed_items or []:
                if isinstance(it, dict) and it.get("task"):
                    target["items"].append(it)
                    added += 1
            safe_save_json("tharun_diary_format.json", diary, self.data_dir)
            return {"added": added, "diary": diary}

        return _safe_wrap("import_diary_raw_text", _do)

    # ------------------------------------------------------------------
    # Focus Session Logging & 10:00 PM Bedtime Guard Extensions
    # ------------------------------------------------------------------
    def log_focus_session(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        def _do():
            self._capture_snapshot("Log focus session")
            routine = safe_load_json("study_routine_data.json", _default_routine, self.data_dir)
            today = payload.get("date") or datetime.date.today().isoformat()
            mins = max(1, int(payload.get("duration_mins", 25)))
            history = routine.setdefault("study_history", {})
            day_rec = history.setdefault(today, {"total_minutes": 0, "completed_slots": 0, "feynman_notes": []})
            day_rec["total_minutes"] = int(day_rec.get("total_minutes", 0)) + mins
            day_rec["completed_slots"] = int(day_rec.get("completed_slots", 0)) + 1
            day_rec.setdefault("feynman_notes", []).append(
                {
                    "time": datetime.datetime.now().strftime("%I:%M %p"),
                    "subject": payload.get("subject", "Mathematics"),
                    "slot_title": payload.get("slot_title", "Focus Sprint"),
                    "duration_mins": mins,
                    "mastery": payload.get("mastery", "90%"),
                    "notes": payload.get("notes", "Completed focused study block."),
                    "tags": payload.get("tags", ["[Focused Sprint]"]),
                }
            )
            routine["habit_streak"] = max(int(routine.get("habit_streak", 0)), len(history))
            safe_save_json("study_routine_data.json", routine, self.data_dir)
            return {"routine": routine}

        return _safe_wrap("log_focus_session", _do)

    def log_time_extension(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        def _do():
            audit = safe_load_json("time_extension_audit.json", _default_audit, self.data_dir)
            now = datetime.datetime.now()
            extra = int(payload.get("extra_mins", 5))
            # Determine cascade tier against 10:00 PM inviolable bedtime
            cur_mins = now.hour * 60 + now.minute
            if cur_mins >= 21 * 60 + 45:
                tier = "Tier 3 (Morning Deferral - 10:00 PM Bedtime Guard Active)"
            elif extra >= 15:
                tier = "Tier 2 (Secondary Reading Slot Trimmed; Maths Preserved)"
            else:
                tier = "Tier 1 (Break Buffer Compressed to 5m)"

            event = {
                "timestamp": now.isoformat(timespec="seconds"),
                "date": now.date().isoformat(),
                "subject": payload.get("subject", "Mathematics"),
                "slot_title": payload.get("slot_title", "Active Study Slot"),
                "extra_mins": extra,
                "reason": payload.get("reason", "Deep problem-solving extension"),
                "cascade_tier": tier,
            }
            audit.setdefault("extension_events", []).append(event)
            audit["total_extensions_recorded"] = int(audit.get("total_extensions_recorded", 0)) + 1
            audit["total_variance_records"] = int(audit.get("total_variance_records", 0)) + 1
            safe_save_json("time_extension_audit.json", audit, self.data_dir)
            return {"event": event, "audit": audit}

        return _safe_wrap("log_time_extension", _do)

    def submit_monthly_parent_report(self, year: int, month: int) -> Dict[str, Any]:
        def _do():
            routine = safe_load_json("study_routine_data.json", _default_routine, self.data_dir)
            audit = safe_load_json("time_extension_audit.json", _default_audit, self.data_dir)
            prefix = f"{int(year):04d}-{int(month):02d}-"
            history = routine.get("study_history", {})
            total_mins = 0
            active_days = 0
            total_slots = 0
            for d_key, rec in history.items():
                if d_key.startswith(prefix):
                    m = int(rec.get("total_minutes", 0))
                    if m > 0:
                        active_days += 1
                    total_mins += m
                    total_slots += int(rec.get("completed_slots", 0))

            month_name = datetime.date(int(year), int(month), 1).strftime("%B %Y")
            hours = round(total_mins / 60.0, 1)
            rank = "S-RANK MASTER" if hours >= 20 else ("JONIN ELITE" if hours >= 10 else ("CHUNIN RISING" if hours >= 4 else "GENIN INITIATE"))
            report = {
                "report_id": f"MONTHLY_PARENT_AUDIT_{int(year):04d}_{int(month):02d}",
                "type": "MONTHLY_PARENT_AUDIT_REPORT",
                "month_label": month_name,
                "submitted_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                "active_study_days": active_days,
                "total_study_minutes": total_mins,
                "total_study_hours": hours,
                "completed_slots": total_slots,
                "habit_streak": int(routine.get("habit_streak", 0)),
                "earned_rank": rank,
            }
            reports = audit.setdefault("monthly_parent_reports", [])
            # Replace existing report for same month if re-submitted
            reports = [r for r in reports if r.get("report_id") != report["report_id"]]
            reports.insert(0, report)
            audit["monthly_parent_reports"] = reports
            safe_save_json("time_extension_audit.json", audit, self.data_dir)
            return {"report": report, "audit": audit}

        return _safe_wrap("submit_monthly_parent_report", _do)

    # ------------------------------------------------------------------
    # Exam Suite V4 (Study Ledger, Face A, Face B, Error Bank)
    # ------------------------------------------------------------------
    def get_exam_dashboard(self) -> Dict[str, Any]:
        def _do():
            ledger_data: Dict[str, Any] = {"entries": [], "stats": {}}
            weak_summary: Dict[str, Any] = {}
            generated_exams: List[Dict[str, Any]] = []

            try:
                from exam_study_ledger_v3 import SubjectStudyLedger

                ledger_obj = SubjectStudyLedger()
                raw_ledger = ledger_obj.load_ledger()
                if isinstance(raw_ledger, dict):
                    ledger_data["entries"] = raw_ledger.get("entries", [])[-60:]
                    ledger_data["total_entries"] = len(raw_ledger.get("entries", []))
                try:
                    ledger_data["stats"] = ledger_obj.get_week_stats()
                except Exception:
                    ledger_data["stats"] = {}
            except Exception as exc:
                ledger_data["warning"] = str(exc)

            try:
                from exam_weak_subject_engine_v3 import WeakSubjectHealingEngine

                weak_summary = WeakSubjectHealingEngine().analyze_weak_subjects()
            except Exception as exc:
                weak_summary = {"warning": str(exc)}

            qp_dir = self.exam_vault_dir / "03_GENERATED_QUESTION_PAPERS"
            if qp_dir.exists():
                for jf in sorted(qp_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
                    try:
                        meta = json.loads(jf.read_text(encoding="utf-8"))
                        pdf_path = jf.with_suffix(".pdf")
                        ans_pdf = qp_dir / f"{jf.stem}_BLANK_ANSWER_SHEET.pdf"
                        generated_exams.append(
                            {
                                "exam_id": meta.get("exam_id", jf.stem),
                                "subject": meta.get("subject", "General"),
                                "title": meta.get("title", jf.stem),
                                "total_marks": meta.get("total_marks", 15),
                                "duration_mins": meta.get("duration_mins", 20),
                                "json_path": str(jf),
                                "pdf_path": str(pdf_path) if pdf_path.exists() else "",
                                "answer_sheet_pdf": str(ans_pdf) if ans_pdf.exists() else "",
                            }
                        )
                    except Exception:
                        continue

            error_bank = _load_normalized_error_bank(self.data_dir)
            return {
                "ledger": ledger_data,
                "weak_subjects": weak_summary,
                "generated_exams": generated_exams,
                "error_bank": error_bank,
            }

        return _safe_wrap("get_exam_dashboard", _do)

    def sync_study_ledger(self) -> Dict[str, Any]:
        def _do():
            from exam_study_ledger_v3 import SubjectStudyLedger

            ledger = SubjectStudyLedger()
            res = ledger.auto_sync_from_diary_and_portions()
            return {"synced": True, "result": res}

        return _safe_wrap("sync_study_ledger", _do)

    def generate_exam_paper(self, params: Dict[str, Any]) -> Dict[str, Any]:
        def _do():
            from exam_phase_assembler_v3 import ExamSpecAssembler
            from exam_print_studio_v3 import ExamPrintStudio
            from exam_question_architect_v3 import GeminiQuestionArchitect

            subject = params.get("subject", "Mathematics")
            time_mins = int(params.get("time_mins", 20))
            force_offline = bool(params.get("force_offline", True))

            spec = ExamSpecAssembler.assemble_individual_paper_spec(subject=subject)
            paper = GeminiQuestionArchitect.generate_question_paper(
                spec=spec,
                custom_time_mins=time_mins,
                force_offline=force_offline,
            )

            qp_dir = self.exam_vault_dir / "03_GENERATED_QUESTION_PAPERS"
            qp_dir.mkdir(parents=True, exist_ok=True)
            exam_id = paper.get("exam_id") or f"EXAM_{subject[:4].upper()}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
            paper["exam_id"] = exam_id

            json_path = qp_dir / f"{exam_id}.json"
            json_path.write_text(json.dumps(paper, indent=2, ensure_ascii=False), encoding="utf-8")

            qp_pdf = str(qp_dir / f"{exam_id}.pdf")
            ans_pdf = str(qp_dir / f"{exam_id}_BLANK_ANSWER_SHEET.pdf")
            rendered_qp = ExamPrintStudio.render_question_paper_pdf(paper, qp_pdf)
            rendered_ans = ExamPrintStudio.render_blank_answer_sheet_pdf(paper, ans_pdf)

            return {
                "exam_id": exam_id,
                "paper": paper,
                "pdf_path": rendered_qp,
                "answer_sheet_pdf": rendered_ans,
            }

        return _safe_wrap("generate_exam_paper", _do)

    def get_exam_preview_html(self, exam_id: str) -> Dict[str, Any]:
        def _do():
            qp_dir = self.exam_vault_dir / "03_GENERATED_QUESTION_PAPERS"
            json_path = qp_dir / f"{exam_id}.json"
            if not json_path.exists():
                raise FileNotFoundError(f"Question paper JSON not found: {json_path.name}")
            paper = json.loads(json_path.read_text(encoding="utf-8"))
            from exam_print_studio_v3 import ExamPrintStudio

            html = ExamPrintStudio.render_question_paper_html(paper)
            return {"exam_id": exam_id, "title": paper.get("title", exam_id), "html": html}

        return _safe_wrap("get_exam_preview_html", _do)

    def evaluate_exam_via_dialog(self, exam_id: str) -> Dict[str, Any]:
        def _do():
            if self._window is None:
                raise RuntimeError("Native file dialog is only available inside the desktop app window.")
            import webview

            selected = self._window.create_file_dialog(
                webview.OPEN_DIALOG,
                allow_multiple=False,
                file_types=("Handwritten Sheet (*.jpg;*.jpeg;*.png;*.pdf;*.txt)", "All Files (*.*)"),
            )
            if not selected:
                return {"cancelled": True}

            src = Path(selected[0])
            upload_dir = self.exam_vault_dir / "04_STUDENT_HANDWRITTEN_UPLOADS"
            upload_dir.mkdir(parents=True, exist_ok=True)
            dst = upload_dir / f"{exam_id}_{src.name}"
            shutil.copy2(src, dst)

            from exam_evaluator_v3 import CBSEEvaluatorV3

            eval_res = CBSEEvaluatorV3.evaluate_exam(exam_id)
            return {"cancelled": False, "uploaded": str(dst), "evaluation": eval_res}

        return _safe_wrap("evaluate_exam_via_dialog", _do)

    def add_error_bank_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        def _do():
            bank = _load_normalized_error_bank(self.data_dir)
            errors = bank["errors"]
            next_id = max([int(e.get("id", 0)) for e in errors if isinstance(e, dict)] or [0]) + 1
            errors.insert(
                0,
                {
                    "id": next_id,
                    "date": datetime.date.today().isoformat(),
                    "subject": entry.get("subject", "Mathematics"),
                    "error_flag": entry.get("error_flag", "CALCULATION_SLIP"),
                    "category": entry.get("category", "Calculation Slip"),
                    "slip": entry.get("mistake", ""),
                    "mistake": entry.get("mistake", ""),
                    "fix": entry.get("correction", ""),
                    "correction": entry.get("correction", ""),
                    "occurrences": 1,
                    "resolved": False,
                },
            )
            _save_normalized_error_bank(self.data_dir, bank)
            return {"error_bank": bank}

        return _safe_wrap("add_error_bank_entry", _do)

    def toggle_error_resolved(self, index: int) -> Dict[str, Any]:
        def _do():
            bank = _load_normalized_error_bank(self.data_dir)
            errors = bank["errors"]
            if 0 <= index < len(errors):
                errors[index]["resolved"] = not bool(errors[index].get("resolved", False))
            _save_normalized_error_bank(self.data_dir, bank)
            return {"error_bank": bank}

        return _safe_wrap("toggle_error_resolved", _do)

    # ------------------------------------------------------------------
    # Native Shell & Diagnostics
    # ------------------------------------------------------------------
    def open_file_native(self, file_path: str) -> Dict[str, Any]:
        def _do():
            p = Path(file_path)
            if not p.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            os.startfile(str(p))
            return {"opened": str(p)}

        return _safe_wrap("open_file_native", _do)

    def get_diagnostics(self) -> Dict[str, Any]:
        return _safe_wrap("get_diagnostics", read_recent_logs)

    def open_logs_folder(self) -> Dict[str, Any]:
        def _do():
            d = get_logs_dir()
            os.startfile(str(d))
            return {"opened": str(d)}

        return _safe_wrap("open_logs_folder", _do)

    def fit_window_to_screen(self) -> Dict[str, Any]:
        def _do():
            if self._window is None:
                return {"resized": False}
            from desktop_app import _compute_screen_fit_geometry

            geo = _compute_screen_fit_geometry()
            self._window.resize(geo["width"], geo["height"])
            self._window.move(geo["x"], geo["y"])
            return {"resized": True, "geometry": geo}

        return _safe_wrap("fit_window_to_screen", _do)

    def trigger_auto_sync(self) -> Dict[str, Any]:
        return _safe_wrap("trigger_auto_sync", self.auto_updater.run_sync, "manual")

    def get_auto_sync_status(self) -> Dict[str, Any]:
        return _safe_wrap("get_auto_sync_status", lambda: self.auto_updater.last_status)

    def check_github_updates(self) -> Dict[str, Any]:
        return _safe_wrap("check_github_updates", self.auto_updater.check_github_updates)
