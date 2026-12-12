/**
 * ScholasticPulse V4 — Timetable View
 * Features:
 *  - Collapsible Shinobi Hero Banner (115x115 portrait, large readable text, bottom-right rank badge)
 *  - 1-Click Diary Date Selector + Schedule Mode controls
 *  - Evening & Morning Study Slabs with permanent Done badges and 1-click Focus launch
 *  - 10:00 PM Inviolable Bedtime Guard indicator
 */

import { callApi, escapeHtml, showToast } from "../api.js";
import { getActiveTheme, state } from "../state.js";

function normalizeSlots(rawList) {
  if (!Array.isArray(rawList)) return [];
  return rawList.map((s, idx) => {
    if (typeof s === "string") {
      return { idx, time: "", title: s, subject: "Study", duration: 20, isBreak: false, completed: false, detail: "" };
    }
    const title = s.title || s.task || s.name || s.slot_name || "Study Slot";
    const subject = s.subject || s.category || "General";
    const time = s.time || s.time_range || (s.start && s.end ? `${s.start} - ${s.end}` : "");
    const duration = Number(s.duration_mins || s.duration || s.mins || s.est_mins || 20);
    const lower = `${title} ${s.type || ""}`.toLowerCase();
    const isBreak = lower.includes("break") || lower.includes("rest") || lower.includes("recharge") || lower.includes("wind-down") || s.type === "prep";
    const completed = Boolean(s.is_completed || s.completed || s.done);
    const detail = (s.guidance || s.detail || s.description || s.tip || s.notes || "").split("\n")[0];
    return { idx, time, title, subject, duration, isBreak, completed, detail, diary_index: s.diary_index };
  });
}

export function renderTimetableView(container, callbacks) {
  const theme = getActiveTheme();
  const entries = state.diary?.diary_entries || [];
  const evening = normalizeSlots(state.schedule?.evening || []);
  const morning = normalizeSlots(state.schedule?.morning || []);

  const currentDiaryEntry = entries.find((e) => e.date === state.selectedDate);
  const diaryItems = currentDiaryEntry?.items || [];
  const doneCount = diaryItems.filter((i) => i.completed).length;

  const dateOptions = entries
    .slice()
    .reverse()
    .map(
      (e) =>
        `<option value="${escapeHtml(e.date)}" ${e.date === state.selectedDate ? "selected" : ""}>
          ${escapeHtml(e.display_date || e.date)} (${(e.items || []).length} tasks)
        </option>`
    )
    .join("");

  const heroHtml = state.heroCollapsed
    ? `
      <div class="hero-banner collapsed">
        <div style="display:flex;align-items:center;gap:10px;flex:1;min-width:0;">
          <strong style="color:var(--accent-2);font-size:13px;">${escapeHtml(theme.character)}</strong>
          <span style="color:var(--text-muted);font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escapeHtml(theme.title)}</span>
        </div>
        <div style="display:flex;gap:6px;align-items:center;">
          <span class="hero-rank-badge">${escapeHtml(theme.rank)}</span>
          <button class="btn btn-sm" id="btn-hero-expand">Expand Mentor</button>
        </div>
      </div>`
    : `
      <section class="hero-banner">
        <div class="hero-portrait-wrap">
          <img src="/assets/${escapeHtml(theme.portrait)}" alt="${escapeHtml(theme.character)}" onerror="this.style.opacity='0.2'" />
        </div>
        <div class="hero-details">
          <div class="hero-top">
            <div>
              <div class="hero-scroll-title">${escapeHtml(theme.title)}</div>
              <div class="hero-jutsu">⚡ ${escapeHtml(theme.jutsu)}</div>
            </div>
            <div style="display:flex;gap:6px;flex-shrink:0;">
              <button class="btn btn-sm" id="btn-play-quote" title="Play Shinobi Voice Quote">🔊 Voice</button>
              <button class="btn btn-sm" id="btn-rotate-theme" title="Rotate Shinobi Theme">🍥 Rotate</button>
              <button class="btn btn-sm" id="btn-hero-collapse" title="Collapse banner for more space">▲</button>
            </div>
          </div>
          <div class="hero-bottom">
            <div class="hero-quote">"${escapeHtml(theme.quote)}"</div>
            <span class="hero-rank-badge">RANK: ${escapeHtml(theme.rank)}</span>
          </div>
        </div>
      </section>`;

  const renderSlotList = (slots, emptyMsg) => {
    if (!slots.length) return `<div class="empty-state">${emptyMsg}</div>`;
    return `<div class="slot-list">${slots
      .map(
        (s) => `
        <div class="slot-row ${s.completed ? "done" : ""} ${s.isBreak ? "is-break" : ""}">
          <div class="slot-time mono">${escapeHtml(s.time || `${s.duration}m`)}</div>
          <div class="slot-info">
            <div class="slot-title">${escapeHtml(s.title)}</div>
            <div class="slot-meta">
              <span>${escapeHtml(s.subject)}</span> • <span class="mono">${s.duration}m</span>
              ${s.detail ? ` • ${escapeHtml(s.detail).slice(0, 95)}` : ""}
            </div>
          </div>
          <div class="slot-actions">
            ${
              s.completed
                ? `<span class="pill pill-ok">✓ Done</span>`
                : !s.isBreak
                ? `<button class="btn btn-sm btn-primary btn-launch-focus"
                     data-title="${escapeHtml(s.title)}"
                     data-subject="${escapeHtml(s.subject)}"
                     data-mins="${s.duration}">▶ Focus</button>`
                : `<span class="pill pill-info">Recharge</span>`
            }
          </div>
        </div>`
      )
      .join("")}</div>`;
  };

  container.innerHTML = `
    ${heroHtml}

    <!-- Compact Schedule Control Strip -->
    <div class="card" style="margin-bottom:14px;">
      <div class="card-body" style="padding:10px 14px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <label style="font-size:12px;color:var(--text-muted);font-weight:700;">Diary Date:</label>
          <select class="field" id="sel-diary-date" style="min-width:190px;">${dateOptions || "<option>Today</option>"}</select>

          <label style="font-size:12px;color:var(--text-muted);font-weight:700;margin-left:6px;">Start:</label>
          <select class="field mono" id="sel-start-time">
            <option value="18:30" ${state.startTime === "18:30" ? "selected" : ""}>6:30 PM</option>
            <option value="19:00" ${state.startTime === "19:00" ? "selected" : ""}>7:00 PM</option>
            <option value="19:30" ${state.startTime === "19:30" ? "selected" : ""}>7:30 PM</option>
          </select>

          <button class="btn btn-sm ${state.examMode ? "btn-warn" : ""}" id="btn-toggle-exam-mode">
            ${state.examMode ? "⚡ Exam Sprint: ON" : "📘 Normal Habit Mode"}
          </button>
        </div>

        <div style="display:flex;align-items:center;gap:8px;">
          <span class="pill pill-ok">Homework: ${doneCount}/${diaryItems.length} Done</span>
          <span class="pill pill-warn" title="Sleep at 10:00 PM is strictly protected">🌙 10:00 PM Curfew Guard</span>
        </div>
      </div>
    </div>

    <!-- Evening + Morning Two-Column Timetable -->
    <div class="grid-2">
      <section class="card">
        <div class="card-header">
          <div class="card-title">🌆 Evening Study Slabs <span class="pill pill-accent">Level ${state.level}</span></div>
          <span style="font-size:12px;color:var(--text-muted);">${evening.length} blocks</span>
        </div>
        <div class="card-body">
          ${renderSlotList(evening, "No evening study slots scheduled for this date. Add homework in School Diary.")}
        </div>
      </section>

      <section class="card">
        <div class="card-header">
          <div class="card-title">🌅 Morning Retention &amp; Language Clinic</div>
          <span style="font-size:12px;color:var(--text-muted);">${morning.length} blocks</span>
        </div>
        <div class="card-body">
          ${renderSlotList(morning, "Morning 6:00 AM retention slots will appear here.")}
        </div>
      </section>
    </div>
  `;

  // Wire events
  container.querySelector("#btn-hero-collapse")?.addEventListener("click", () => {
    state.heroCollapsed = true;
    callbacks.render();
  });
  container.querySelector("#btn-hero-expand")?.addEventListener("click", () => {
    state.heroCollapsed = false;
    callbacks.render();
  });
  container.querySelector("#btn-rotate-theme")?.addEventListener("click", callbacks.rotateTheme);
  container.querySelector("#btn-play-quote")?.addEventListener("click", callbacks.playVoiceQuote);

  container.querySelector("#sel-diary-date")?.addEventListener("change", async (e) => {
    state.selectedDate = e.target.value;
    await callbacks.refreshSchedule();
  });
  container.querySelector("#sel-start-time")?.addEventListener("change", async (e) => {
    state.startTime = e.target.value;
    await callbacks.refreshSchedule();
  });
  container.querySelector("#btn-toggle-exam-mode")?.addEventListener("click", async () => {
    state.examMode = !state.examMode;
    await callbacks.refreshSchedule();
  });

  container.querySelectorAll(".btn-launch-focus").forEach((btn) => {
    btn.addEventListener("click", () => {
      const mins = Math.max(5, Number(btn.dataset.mins || 25));
      state.timer.slotTitle = btn.dataset.title || "Focus Sprint";
      state.timer.subject = btn.dataset.subject || "Mathematics";
      state.timer.totalSeconds = mins * 60;
      state.timer.remainingSeconds = mins * 60;
      state.timer.extensionsMins = 0;
      if (state.timer.intervalId) {
        clearInterval(state.timer.intervalId);
        state.timer.intervalId = null;
      }
      state.timer.running = false;
      state.view = "focus";
      callbacks.render();
      showToast(`Loaded "${state.timer.slotTitle}" (${mins}m) into Focus Timer`, "ok");
    });
  });
}
