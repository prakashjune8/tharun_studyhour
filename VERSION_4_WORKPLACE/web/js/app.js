/**
 * ScholasticPulse V4 — Main Application Controller
 * Implements:
 *  - Slim Single-Row Menu Bar with Grouped Popovers (Esc + Outside-Click dismissal)
 *  - Dynamic Single-Month Transposed Chakra Effort Calendar (SUN-SAT x W1-W5)
 *  - Zen Full-Canvas Focus Mode
 *  - Transactional Ctrl+Z / Ctrl+Y Undo & Redo
 */

import { callApi, escapeHtml, showToast, waitForPyWebView } from "./api.js";
import { applyThemeTokens, getActiveTheme, state } from "./state.js";
import { renderAuditView } from "./views/audit.js";
import { renderDiaryView } from "./views/diary.js";
import { renderExamView } from "./views/exam.js";
import { renderFocusView } from "./views/focus.js";
import { renderTimetableView } from "./views/timetable.js";

function closeAllPopovers() {
  document.querySelectorAll(".popover-panel.open").forEach((el) => el.classList.remove("open"));
  document.getElementById("btn-calendar-toggle")?.setAttribute("aria-expanded", "false");
  document.getElementById("btn-tools-toggle")?.setAttribute("aria-expanded", "false");
}

function toggleZenMode(forceVal) {
  state.zenMode = typeof forceVal === "boolean" ? forceVal : !state.zenMode;
  document.body.classList.toggle("zen-mode", state.zenMode);
}

function playVoiceQuote() {
  const audio = document.getElementById("shinobi-audio");
  if (!audio) return;
  const activeChar = (getActiveTheme().character || "").toLowerCase();
  const list = Array.isArray(state.audioQuotes) ? state.audioQuotes : [];
  let matches = list.filter((q) => (q.character || "").toLowerCase().includes(activeChar.split(" ")[0] || ""));
  if (!matches.length) matches = list;

  if (matches.length) {
    const picked = matches[Math.floor(Math.random() * matches.length)];
    const file = picked.file || "quote_01.mp3";
    audio.src = `/assets/naruto_audio/${file}`;
    audio.play().catch(() => {
      showToast("Audio cue ready (click once to enable sound).", "info");
    });
    const text = (picked.quote || "").slice(0, 110);
    showToast(`🔊 ${picked.character || "Shinobi"}: "${text}${picked.quote?.length > 110 ? "..." : ""}"`, "ok");
    return;
  }

  const idx = Math.floor(Math.random() * 24) + 1;
  audio.src = `/assets/naruto_audio/quote_${String(idx).padStart(2, "0")}.mp3`;
  audio.play().catch(() => showToast("Audio cue ready.", "info"));
}

async function rotateTheme() {
  if (!state.themes.length) return;
  state.themeIndex = (state.themeIndex + 1) % state.themes.length;
  applyThemeTokens();
  const t = getActiveTheme();
  try {
    await callApi("save_routine_settings", {
      theme: t.id,
      last_naruto_theme_index: state.themeIndex,
    });
  } catch {
    // Non-fatal
  }
  renderWorkspace();
  renderToolsPopover();
  showToast(`Activated Shinobi Theme: ${t.name}`, "ok");
}

async function refreshSchedule() {
  try {
    state.schedule = await callApi("generate_schedule", {
      target_date: state.selectedDate,
      level: state.level,
      selected_language: state.selectedLanguage,
      exam_mode: state.examMode,
      exam_subject: state.examSubject,
      start_time: state.startTime,
    });
  } catch (err) {
    showToast(err.message, "err");
  }
  updateHeader();
  renderWorkspace();
}

function updateHeader() {
  const streak = state.routine?.habit_streak ?? 4;
  const streakEl = document.getElementById("streak-pill");
  if (streakEl) streakEl.textContent = `🔥 Will of Fire: Day ${streak}`;

  const now = new Date();
  const monthLabel = now.toLocaleString("en-US", { month: "long" });
  const calLbl = document.getElementById("cal-month-label");
  if (calLbl) calLbl.textContent = monthLabel;

  document.querySelectorAll(".nav-tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.view === state.view);
  });

  const undoBtn = document.getElementById("btn-undo");
  if (undoBtn) {
    const depth = Number(state.undoDepth || 0);
    undoBtn.disabled = depth <= 0;
    undoBtn.textContent = depth > 0 ? `↶ Undo (${depth})` : "↶ Undo";
    undoBtn.title = depth > 0 ? `Undo last change (${depth} available, Ctrl+Z)` : "Nothing to undo";
  }

  const syncBtn = document.getElementById("btn-sync-badge");
  if (syncBtn && state.autoSync) {
    const t = state.autoSync.last_sync_time;
    syncBtn.textContent = t ? `🟢 ${t}` : "🟢 Auto";
    syncBtn.title = `${state.autoSync.summary || "Auto-Updation Active"} (On Open • Every 3h • On Close). Click to sync now.`;
  }

  renderCalendarPopover();
  renderToolsPopover();
}

function renderCalendarPopover() {
  const pop = document.getElementById("popover-calendar");
  if (!pop) return;

  const now = new Date();
  const year = now.getFullYear();
  const month = now.getMonth(); // 0-indexed
  const monthName = now.toLocaleString("en-US", { month: "long" });
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const firstDow = new Date(year, month, 1).getDay(); // 0=Sun
  const history = state.routine?.study_history || {};

  // Build 7 rows (SUN..SAT) x 5 columns (W1..W5)
  const dayNames = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];
  const matrix = Array.from({ length: 7 }, () => Array(5).fill(null));
  let totalMins = 0;

  for (let d = 1; d <= daysInMonth; d++) {
    const slot = firstDow + (d - 1);
    const col = Math.min(4, Math.floor(slot / 7));
    const row = slot % 7;
    const iso = `${year}-${String(month + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    const mins = Number(history[iso]?.total_minutes || 0);
    totalMins += mins;
    matrix[row][col] = { day: d, iso, mins, isToday: d === now.getDate() };
  }

  const levelClass = (m) => (m >= 75 ? "lvl-4" : m >= 51 ? "lvl-3" : m >= 26 ? "lvl-2" : m >= 1 ? "lvl-1" : "");
  const hours = (totalMins / 60).toFixed(1);
  const streak = state.routine?.habit_streak ?? 0;
  const rank = hours >= 20 ? "S-RANK" : hours >= 10 ? "JONIN" : hours >= 4 ? "CHUNIN" : "GENIN";

  let gridHtml = `<div class="cal-head-cell"></div>${["W1", "W2", "W3", "W4", "W5"]
    .map((w) => `<div class="cal-head-cell">${w}</div>`)
    .join("")}`;

  for (let r = 0; r < 7; r++) {
    gridHtml += `<div class="cal-day-label">${dayNames[r]}</div>`;
    for (let c = 0; c < 5; c++) {
      const cell = matrix[r][c];
      if (!cell) {
        gridHtml += `<div class="cal-cell empty"></div>`;
      } else {
        gridHtml += `<button class="cal-cell ${levelClass(cell.mins)} ${cell.isToday ? "today" : ""}"
          title="${cell.iso}: ${cell.mins} mins studied" data-iso="${cell.iso}">${cell.day}</button>`;
      }
    }
  }

  pop.innerHTML = `
    <div class="cal-header">
      <strong style="font-size:13px;">📅 ${escapeHtml(monthName)} ${year} • Effort Map</strong>
      <span style="font-size:11px;color:var(--text-muted);">Click day</span>
    </div>
    <div class="cal-grid">${gridHtml}</div>
    <div class="cal-summary">
      <div><div class="cal-summary-val">${streak}d</div><div class="cal-summary-lbl">Streak</div></div>
      <div><div class="cal-summary-val mono">${hours}h</div><div class="cal-summary-lbl">Study Hr</div></div>
      <div><div class="cal-summary-val">${rank}</div><div class="cal-summary-lbl">Rank</div></div>
    </div>
    <button class="btn btn-primary" id="btn-pop-submit-month" style="width:100%;">
      🏅 Submit ${escapeHtml(monthName)} Report to Parent Audit
    </button>
    <div id="cal-day-detail-box"></div>
  `;

  pop.querySelectorAll(".cal-cell[data-iso]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const iso = btn.dataset.iso;
      const rec = history[iso];
      const box = pop.querySelector("#cal-day-detail-box");
      if (!box) return;
      if (!rec) {
        box.innerHTML = `<div class="cal-day-detail"><strong>${escapeHtml(iso)}</strong>: No study sprints logged on this date.</div>`;
        return;
      }
      const notes = (rec.feynman_notes || [])
        .map((n) => `<div style="margin-top:4px;">• <strong>${escapeHtml(n.subject)}</strong> (${n.duration_mins}m, ${escapeHtml(n.mastery || "")}): ${escapeHtml(n.notes || "")}</div>`)
        .join("");
      box.innerHTML = `
        <div class="cal-day-detail">
          <strong style="color:var(--accent-2);">${escapeHtml(iso)}</strong> — <span class="mono">${rec.total_minutes || 0}m</span> (${rec.completed_slots || 0} slots)
          ${notes || "<div style='color:var(--text-muted);margin-top:4px;'>Effort logged.</div>"}
        </div>`;
    });
  });

  pop.querySelector("#btn-pop-submit-month")?.addEventListener("click", async () => {
    try {
      const res = await callApi("submit_monthly_parent_report", year, month + 1);
      state.audit = res.audit;
      closeAllPopovers();
      showToast(`Submitted ${res.report.month_label} report to Parent Audit!`, "ok");
      if (state.view === "audit") renderWorkspace();
    } catch (err) {
      showToast(err.message, "err");
    }
  });
}

function renderToolsPopover() {
  const pop = document.getElementById("popover-tools");
  if (!pop) return;

  pop.innerHTML = `
    <div class="tools-section">
      <div class="tools-label">Habit Progression Level</div>
      <div class="tools-row">
        ${[1, 2, 3]
          .map(
            (lvl) =>
              `<button class="btn btn-sm ${state.level === lvl ? "btn-primary" : ""} btn-set-lvl" data-lvl="${lvl}">
                L${lvl} ${lvl === 1 ? "Genin" : lvl === 2 ? "Chunin" : "Jonin"}
              </button>`
          )
          .join("")}
      </div>
    </div>

    <div class="tools-section">
      <div class="tools-label">Shinobi Theme (${escapeHtml(getActiveTheme().name)})</div>
      <div class="tools-row">
        <button class="btn btn-sm" id="tool-rotate-theme">🍥 Next Theme</button>
        <button class="btn btn-sm" id="tool-play-voice">🔊 Voice Quote</button>
      </div>
    </div>

    <div class="tools-section">
      <div class="tools-label">Display Scale &amp; Frame Fit</div>
      <div class="tools-row">
        ${[90, 100, 110, 120]
          .map(
            (pct) =>
              `<button class="btn btn-sm ${(Number(state.routine?.ui_scale_pct || 100) === pct) ? "btn-primary" : ""} btn-set-scale" data-scale="${pct}">${pct}%</button>`
          )
          .join("")}
        <button class="btn btn-sm" id="tool-fit-screen" title="Resize & center window cleanly inside display frame">🖥 Fit</button>
      </div>
    </div>

    <div class="tools-section">
      <div class="tools-label">Auto-Updation (Open • 3h • Close)</div>
      <div class="tools-row">
        <button class="btn btn-sm btn-ok" id="tool-sync-now">🔄 Sync Now</button>
        <button class="btn btn-sm" id="tool-check-update">☁ Check Updates</button>
      </div>
    </div>

    <div class="tools-section">
      <div class="tools-label">History &amp; Diagnostics</div>
      <div class="tools-row">
        <button class="btn btn-sm" id="tool-undo">↶ Undo (Ctrl+Z)</button>
        <button class="btn btn-sm" id="tool-redo">↷ Redo (Ctrl+Y)</button>
        <button class="btn btn-sm" id="tool-open-logs">🛡️ Logs</button>
      </div>
    </div>
  `;

  pop.querySelectorAll(".btn-set-lvl").forEach((btn) => {
    btn.addEventListener("click", async () => {
      state.level = Number(btn.dataset.lvl);
      await callApi("save_routine_settings", { tharun_level: state.level });
      closeAllPopovers();
      await refreshSchedule();
      showToast(`Switched to Level ${state.level} routine.`, "ok");
    });
  });

  pop.querySelector("#tool-rotate-theme")?.addEventListener("click", rotateTheme);
  pop.querySelector("#tool-play-voice")?.addEventListener("click", playVoiceQuote);
  pop.querySelectorAll(".btn-set-scale").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const pct = Number(btn.dataset.scale || 100);
      document.documentElement.style.zoom = `${pct}%`;
      if (state.routine) state.routine.ui_scale_pct = pct;
      try {
        await callApi("save_routine_settings", { ui_scale_pct: pct });
      } catch {
        // Non-fatal
      }
      renderToolsPopover();
      showToast(`Display scale set to ${pct}%`, "ok");
    });
  });
  pop.querySelector("#tool-fit-screen")?.addEventListener("click", async () => {
    try {
      const res = await callApi("fit_window_to_screen");
      closeAllPopovers();
      if (res.resized) {
        showToast(`Fitted window (${res.geometry.width}×${res.geometry.height}) cleanly inside display frame!`, "ok");
      }
    } catch (err) {
      showToast(err.message, "err");
    }
  });
  pop.querySelector("#tool-sync-now")?.addEventListener("click", handleManualSync);
  pop.querySelector("#tool-check-update")?.addEventListener("click", async () => {
    try {
      const res = await callApi("check_github_updates");
      closeAllPopovers();
      if (res.online) {
        showToast(`Latest GitHub main: ${res.latest_commit} (${res.latest_date}) — ${res.latest_message}`, "ok");
      } else {
        showToast(res.message || "Offline mode active.", "info");
      }
    } catch (err) {
      showToast(err.message, "err");
    }
  });
  pop.querySelector("#tool-undo")?.addEventListener("click", handleUndo);
  pop.querySelector("#tool-redo")?.addEventListener("click", handleRedo);
  pop.querySelector("#tool-open-logs")?.addEventListener("click", () => {
    closeAllPopovers();
    state.view = "audit";
    updateHeader();
    renderWorkspace();
  });
}

async function handleManualSync() {
  try {
    const status = await callApi("trigger_auto_sync");
    state.autoSync = status;
    closeAllPopovers();
    if ((status.ingested_files || []).length || status.monthly_audit_auto_submitted) {
      await bootstrapApp(false);
    } else {
      updateHeader();
    }
    showToast(status.summary || "Auto-Sync completed.", "ok");
  } catch (err) {
    showToast(err.message, "err");
  }
}

window.__onScholasticAutoSync = async (status) => {
  state.autoSync = status;
  updateHeader();
  if ((status.ingested_files || []).length || status.monthly_audit_auto_submitted) {
    await bootstrapApp(false);
    showToast(status.summary, "ok");
  }
};

async function handleUndo() {
  try {
    const res = await callApi("undo_last_action");
    if (!res.changed) {
      showToast("Nothing to undo.", "info");
      return;
    }
    await bootstrapApp(false);
    showToast(`Undid: ${res.label}`, "ok");
  } catch (err) {
    showToast(err.message, "err");
  }
}

async function handleRedo() {
  try {
    const res = await callApi("redo_last_action");
    if (!res.changed) {
      showToast("Nothing to redo.", "info");
      return;
    }
    await bootstrapApp(false);
    showToast(`Redid: ${res.label}`, "ok");
  } catch (err) {
    showToast(err.message, "err");
  }
}

const callbacks = {
  render: () => {
    updateHeader();
    renderWorkspace();
  },
  updateHeader,
  refreshSchedule,
  rotateTheme,
  playVoiceQuote,
  toggleZen: () => toggleZenMode(),
};

function renderWorkspace() {
  const ws = document.getElementById("workspace");
  if (!ws) return;
  if (state.view === "timetable") renderTimetableView(ws, callbacks);
  else if (state.view === "focus") renderFocusView(ws, callbacks);
  else if (state.view === "diary") renderDiaryView(ws, callbacks);
  else if (state.view === "exam") renderExamView(ws, callbacks);
  else if (state.view === "audit") renderAuditView(ws, callbacks);
}

async function bootstrapApp(autoRotateTheme = true) {
  const ready = await waitForPyWebView(3500);
  if (!ready) {
    document.getElementById("workspace").innerHTML = `
      <div class="empty-state">
        ScholasticPulse V4 Desktop Bridge not detected. Launch via <strong>ScholasticPulse_V4.exe</strong> or <code>python desktop_app.py</code>.
      </div>`;
    return;
  }

  try {
    const data = await callApi("get_bootstrap_state");
    state.appVersion = data.app_version;
    state.dataDir = data.data_dir;
    state.routine = data.routine;
    state.diary = data.diary;
    state.selectedDate = data.selected_date;
    state.schedule = data.schedule;
    state.audit = data.audit;
    state.errorBank = data.error_bank;
    state.portions = data.portions;
    state.themes = data.themes || [];
    state.audioQuotes = data.audio_quotes || [];
    state.level = Number(data.routine?.tharun_level || 1);
    state.selectedLanguage = data.routine?.selected_language || "English (Language)";
    state.undoDepth = data.undo_depth || 0;
    state.redoDepth = data.redo_depth || 0;
    state.autoSync = data.auto_sync || null;

    const savedIdx = Number(data.routine?.last_naruto_theme_index ?? 0);
    state.themeIndex = autoRotateTheme && state.themes.length ? (savedIdx + 1) % state.themes.length : savedIdx;
    const savedScale = Number(data.routine?.ui_scale_pct || 100);
    document.documentElement.style.zoom = `${savedScale}%`;
    applyThemeTokens();
    updateHeader();
    renderWorkspace();
  } catch (err) {
    showToast(err.message, "err");
  }
}

function wireGlobalChrome() {
  document.querySelectorAll(".nav-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      closeAllPopovers();
      state.view = tab.dataset.view;
      updateHeader();
      renderWorkspace();
    });
  });

  document.getElementById("btn-calendar-toggle")?.addEventListener("click", (e) => {
    e.stopPropagation();
    const pop = document.getElementById("popover-calendar");
    const wasOpen = pop.classList.contains("open");
    closeAllPopovers();
    if (!wasOpen) {
      pop.classList.add("open");
      e.currentTarget.setAttribute("aria-expanded", "true");
    }
  });

  document.getElementById("btn-tools-toggle")?.addEventListener("click", (e) => {
    e.stopPropagation();
    const pop = document.getElementById("popover-tools");
    const wasOpen = pop.classList.contains("open");
    closeAllPopovers();
    if (!wasOpen) {
      pop.classList.add("open");
      e.currentTarget.setAttribute("aria-expanded", "true");
    }
  });

  document.getElementById("btn-sync-badge")?.addEventListener("click", handleManualSync);
  document.getElementById("btn-undo")?.addEventListener("click", handleUndo);
  document.getElementById("btn-zen-toggle")?.addEventListener("click", () => {
    closeAllPopovers();
    toggleZenMode(true);
  });
  document.getElementById("btn-exit-zen")?.addEventListener("click", () => toggleZenMode(false));

  // Outside click dismisses popovers
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".popover-anchor")) closeAllPopovers();
  });

  // Keyboard shortcuts: Esc closes modals/popovers or exits Zen; Ctrl+Z / Ctrl+Y undo/redo
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const modal = document.querySelector(".modal-backdrop");
      if (modal) {
        modal.remove();
      } else if (document.querySelector(".popover-panel.open")) {
        closeAllPopovers();
      } else if (state.zenMode) {
        toggleZenMode(false);
      }
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !e.shiftKey) {
      if (!["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        handleUndo();
      }
    } else if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === "y" || (e.shiftKey && e.key.toLowerCase() === "z"))) {
      if (!["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        handleRedo();
      }
    }
  });
}

wireGlobalChrome();
bootstrapApp(true);
