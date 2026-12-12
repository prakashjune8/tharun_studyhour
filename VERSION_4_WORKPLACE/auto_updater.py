"""
ScholasticPulse V4 — 3-Point Low-RAM Auto-Updation & Sync Engine.
Implements the 2026 Zero-Polling Scheduled Sync standard:
  1. On App Open   : Ingests new files from diary_input/, syncs Study Ledger,
                     and auto-submits End-of-Month Parent Audit if due.
  2. Every 3 Hours : Single 10,800s timer while app remains open (low RAM).
  3. On App Close  : Final clean flush before process exit.
"""

from __future__ import annotations

import calendar
import datetime
import shutil
import threading
import urllib.request
import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from crash_diagnostics import (
    get_persistent_data_dir,
    log_diagnostic,
    safe_load_json,
    safe_save_json,
)

SYNC_INTERVAL_SECONDS = 3 * 60 * 60  # 10,800s (Every 3 hours — zero short-interval polling)
SUPPORTED_DIARY_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".pdf", ".docx", ".txt", ".json"}


class AutoUpdationManager:
    """Thread-safe, single-writer 3-point auto-sync engine for ScholasticPulse V4."""

    def __init__(
        self,
        data_dir: Optional[Path] = None,
        on_sync_complete: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> None:
        self.data_dir: Path = data_dir or get_persistent_data_dir()
        self.inbox_dir: Path = self._resolve_inbox_dir()
        self.on_sync_complete = on_sync_complete

        self._lock = threading.Lock()
        self._timer: Optional[threading.Timer] = None
        self._stopped = False
        self.last_status: Dict[str, Any] = {
            "active": True,
            "interval_hours": 3,
            "last_sync_time": None,
            "last_trigger": "pending",
            "ingested_files": [],
            "skipped_files": [],
            "ledger_synced": False,
            "monthly_audit_auto_submitted": False,
            "inbox_dir": str(self.inbox_dir),
            "summary": "Auto-Updation armed (On Open • Every 3h • On Close)",
        }

    def _resolve_inbox_dir(self) -> Path:
        candidates = [
            self.data_dir.parent / "diary_input",
            self.data_dir / "diary_input",
        ]
        for c in candidates:
            if c.exists() and c.is_dir():
                return c
        candidates[0].mkdir(parents=True, exist_ok=True)
        return candidates[0]

    # ------------------------------------------------------------------
    # Lifecycle Hooks (Open / 3-Hour Timer / Close)
    # ------------------------------------------------------------------
    def start_on_open(self) -> None:
        """Trigger initial startup sync in a daemon thread and arm the 3-hour timer."""
        self._stopped = False
        t = threading.Thread(
            target=self._run_and_arm,
            args=("app_open",),
            name="ScholasticPulseAutoSyncOpen",
            daemon=True,
        )
        t.start()

    def _run_and_arm(self, trigger: str) -> None:
        self.run_sync(trigger=trigger)
        self._arm_next_timer()

    def _arm_next_timer(self) -> None:
        if self._stopped:
            return
        if self._timer is not None:
            try:
                self._timer.cancel()
            except Exception:
                pass
        self._timer = threading.Timer(SYNC_INTERVAL_SECONDS, self._run_and_arm, args=("scheduled_3h",))
        self._timer.daemon = True
        self._timer.name = "ScholasticPulseAutoSync3H"
        self._timer.start()

    def stop_on_close(self) -> Dict[str, Any]:
        """Cancel pending timer and execute a clean final sync before exit."""
        self._stopped = True
        if self._timer is not None:
            try:
                self._timer.cancel()
            except Exception:
                pass
            self._timer = None
        return self.run_sync(trigger="app_close")

    # ------------------------------------------------------------------
    # Core Single-Writer Sync Cycle
    # ------------------------------------------------------------------
    def run_sync(self, trigger: str = "manual") -> Dict[str, Any]:
        """Execute one serialized sync pass: diary inbox -> study ledger -> month-end audit."""
        if not self._lock.acquire(blocking=False):
            return {**self.last_status, "note": "Sync already in progress."}

        try:
            ingested: List[str] = []
            skipped: List[str] = []

            # 1. Scan diary_input/ drop inbox for new files
            processed_dir = self.inbox_dir / "processed"
            skipped_dir = self.inbox_dir / "skipped"
            if self.inbox_dir.exists():
                pending = [
                    p
                    for p in sorted(self.inbox_dir.iterdir())
                    if p.is_file()
                    and p.suffix.lower() in SUPPORTED_DIARY_EXTS
                    and not p.name.startswith("~")
                    and not p.name.lower().startswith("readme")
                ]
                if pending:
                    from diary_importer import UniversalDiaryImporter

                    target_json = str(self.data_dir / "tharun_diary_format.json")
                    for fpath in pending:
                        try:
                            UniversalDiaryImporter.convert_any_file_to_json(str(fpath), target_json)
                            processed_dir.mkdir(parents=True, exist_ok=True)
                            shutil.move(str(fpath), str(processed_dir / fpath.name))
                            ingested.append(fpath.name)
                        except Exception as exc:
                            skipped_dir.mkdir(parents=True, exist_ok=True)
                            try:
                                shutil.move(str(fpath), str(skipped_dir / fpath.name))
                            except OSError:
                                pass
                            skipped.append(fpath.name)
                            log_diagnostic(
                                what_failed=f"Auto-Sync skipped diary file: {fpath.name}",
                                plain_english_reason=f"Could not parse {fpath.name}: {exc}",
                                what_to_check=f"Moved to {skipped_dir}. Check file readability or enter manually.",
                                exc=exc,
                                level="WARNING",
                            )

            # 2. Auto-sync 3-Head Study Ledger
            ledger_ok = False
            try:
                from exam_study_ledger_v3 import SubjectStudyLedger

                SubjectStudyLedger().auto_sync_from_diary_and_portions()
                ledger_ok = True
            except Exception as exc:
                log_diagnostic(
                    what_failed="Auto-Sync Study Ledger refresh",
                    plain_english_reason=str(exc),
                    what_to_check="Verify exam_study_ledger_v3.py and JSON permissions.",
                    exc=exc,
                    level="WARNING",
                )

            # 3. End-of-Month Automatic Parent Audit Report Submission
            month_auto_submitted = self._maybe_submit_month_end_report()

            now_str = datetime.datetime.now().strftime("%H:%M")
            parts = []
            if ingested:
                parts.append(f"+{len(ingested)} diary file(s)")
            if ledger_ok:
                parts.append("Ledger synced")
            if month_auto_submitted:
                parts.append("Month-End Parent Audit submitted")
            summary = f"Synced {now_str}" + (f" ({', '.join(parts)})" if parts else "")

            self.last_status = {
                "active": True,
                "interval_hours": 3,
                "last_sync_time": now_str,
                "last_sync_iso": datetime.datetime.now().isoformat(timespec="seconds"),
                "last_trigger": trigger,
                "ingested_files": ingested,
                "skipped_files": skipped,
                "ledger_synced": ledger_ok,
                "monthly_audit_auto_submitted": month_auto_submitted,
                "inbox_dir": str(self.inbox_dir),
                "summary": summary,
            }

            if self.on_sync_complete is not None and trigger != "app_close":
                try:
                    self.on_sync_complete(self.last_status)
                except Exception:
                    pass

            return self.last_status
        finally:
            self._lock.release()

    def _maybe_submit_month_end_report(self) -> bool:
        """If today is the last calendar day of the month, auto-submit Parent Audit once."""
        today = datetime.date.today()
        last_day = calendar.monthrange(today.year, today.month)[1]
        if today.day != last_day:
            return False

        report_id = f"MONTHLY_PARENT_AUDIT_{today.year:04d}_{today.month:02d}"
        audit = safe_load_json("time_extension_audit.json", lambda: {}, self.data_dir)
        existing = audit.get("monthly_parent_reports", [])
        if any(r.get("report_id") == report_id for r in existing):
            return False

        routine = safe_load_json("study_routine_data.json", lambda: {}, self.data_dir)
        prefix = f"{today.year:04d}-{today.month:02d}-"
        history = routine.get("study_history", {})
        total_mins = sum(int(rec.get("total_minutes", 0)) for d, rec in history.items() if d.startswith(prefix))
        active_days = sum(1 for d, rec in history.items() if d.startswith(prefix) and int(rec.get("total_minutes", 0)) > 0)
        total_slots = sum(int(rec.get("completed_slots", 0)) for d, rec in history.items() if d.startswith(prefix))
        hours = round(total_mins / 60.0, 1)
        rank = "S-RANK MASTER" if hours >= 20 else ("JONIN ELITE" if hours >= 10 else ("CHUNIN RISING" if hours >= 4 else "GENIN INITIATE"))

        report = {
            "report_id": report_id,
            "type": "MONTHLY_PARENT_AUDIT_REPORT",
            "month_label": today.strftime("%B %Y"),
            "submitted_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "auto_submitted": True,
            "active_study_days": active_days,
            "total_study_minutes": total_mins,
            "total_study_hours": hours,
            "completed_slots": total_slots,
            "habit_streak": int(routine.get("habit_streak", 0)),
            "earned_rank": rank,
        }
        existing.insert(0, report)
        audit["monthly_parent_reports"] = existing
        safe_save_json("time_extension_audit.json", audit, self.data_dir)
        return True

    def check_github_updates(self) -> Dict[str, Any]:
        """Offline-safe check against GitHub repo main branch for newer V4 updates."""
        url = "https://api.github.com/repos/prakashjune8/tharun_studyhour/commits/main"
        req = urllib.request.Request(url, headers={"User-Agent": "ScholasticPulse-V4"})
        try:
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                sha = str(data.get("sha", ""))[:7]
                msg = str(data.get("commit", {}).get("message", "")).splitlines()[0]
                date = str(data.get("commit", {}).get("committer", {}).get("date", ""))[:10]
                return {
                    "online": True,
                    "latest_commit": sha,
                    "latest_message": msg,
                    "latest_date": date,
                }
        except Exception as exc:
            return {
                "online": False,
                "message": f"Offline mode active (update check skipped cleanly: {exc.__class__.__name__}).",
            }
