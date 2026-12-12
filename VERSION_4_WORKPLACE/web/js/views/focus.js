/**
 * ScholasticPulse V4 — Pomodoro Focus Arena
 * Features:
 *  - Large glowing SVG circular progress ring
 *  - +5m / +10m / +15m Dynamic Extensions wired to 10:00 PM Bedtime Guard & Audit Ledger
 *  - Feynman Reflection Logger saving directly to study_routine_data.json
 */

import { callApi, escapeHtml, showToast } from "../api.js";
import { state } from "../state.js";

function formatClock(sec) {
  const s = Math.max(0, Math.floor(sec));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
}

export function renderFocusView(container, callbacks) {
  const t = state.timer;
  const radius = 112;
  const circumference = 2 * Math.PI * radius;
  const progress = t.totalSeconds > 0 ? Math.max(0, Math.min(1, t.remainingSeconds / t.totalSeconds)) : 0;
  const dashOffset = circumference * (1 - progress);

  const now = new Date();
  const minsToCurfew = Math.max(0, 22 * 60 - (now.getHours() * 60 + now.getMinutes()));
  const curfewLabel =
    now.getHours() >= 22
      ? "Curfew Reached (10:00 PM) — Rest & Sleep Protected"
      : `${Math.floor(minsToCurfew / 60)}h ${minsToCurfew % 60}m until 10:00 PM Bedtime Guard`;

  container.innerHTML = `
    <div class="focus-arena">
      <!-- Left: Circular Timer Ring -->
      <section class="card timer-ring-box">
        <span class="pill pill-accent" style="margin-bottom:8px;">${escapeHtml(t.subject)}</span>
        <h2 style="font-size:18px;font-weight:800;max-width:460px;">${escapeHtml(t.slotTitle)}</h2>

        <div class="timer-svg-wrap">
          <svg width="260" height="260" viewBox="0 0 260 260">
            <circle cx="130" cy="130" r="${radius}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="12" />
            <circle
              id="focus-ring-circle"
              cx="130" cy="130" r="${radius}"
              fill="none"
              stroke="var(--accent)"
              stroke-width="12"
              stroke-linecap="round"
              stroke-dasharray="${circumference}"
              stroke-dashoffset="${dashOffset}"
              style="transition: stroke-dashoffset 350ms linear; filter: drop-shadow(0 0 8px var(--accent));"
            />
          </svg>
          <div class="timer-readout">
            <div class="timer-digits mono" id="focus-digits">${formatClock(t.remainingSeconds)}</div>
            <div class="timer-sub">${t.running ? "Chakra Focus Active" : "Ready to Begin"}</div>
          </div>
        </div>

        <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin-bottom:14px;">
          <button class="btn btn-primary" id="btn-timer-toggle" style="min-width:124px;">
            ${t.running ? "⏸ Pause" : "▶ Start Sprint"}
          </button>
          <button class="btn" id="btn-timer-reset">↺ Reset</button>
          <button class="btn" id="btn-timer-voice">🔊 Voice Cue</button>
          <button class="btn" id="btn-timer-zen">⛶ Zen Mode</button>
        </div>

        <div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:center;margin-bottom:12px;">
          <button class="btn btn-sm btn-warn btn-ext" data-mins="5">+5m Extend</button>
          <button class="btn btn-sm btn-warn btn-ext" data-mins="10">+10m Extend</button>
          <button class="btn btn-sm btn-warn btn-ext" data-mins="15">+15m Extend</button>
        </div>

        <div style="font-size:12px;color:var(--text-muted);">
          🌙 ${escapeHtml(curfewLabel)} ${t.extensionsMins > 0 ? `• Extended +${t.extensionsMins}m` : ""}
        </div>
      </section>

      <!-- Right: Quick Presets + Feynman Reflection Logger -->
      <div style="display:flex;flex-direction:column;gap:14px;">
        <section class="card">
          <div class="card-header">
            <div class="card-title">⚡ Quick Focus Presets</div>
          </div>
          <div class="card-body" style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn btn-sm btn-preset" data-mins="15" data-subj="Mathematics" data-title="Maths Sprint (15m)">Maths 15m</button>
            <button class="btn btn-sm btn-preset" data-mins="25" data-subj="Physical Science" data-title="Science Concept Sprint (25m)">Science 25m</button>
            <button class="btn btn-sm btn-preset" data-mins="20" data-subj="Tamil" data-title="Language Clinic (20m)">Language 20m</button>
            <button class="btn btn-sm btn-preset" data-mins="30" data-subj="Mathematics" data-title="Deep Hand-Solving (30m)">Deep 30m</button>
            <button class="btn btn-sm btn-preset" data-mins="5" data-subj="Break" data-title="Chakra Micro-Rest (5m)">Rest 5m</button>
          </div>
        </section>

        <section class="card">
          <div class="card-header">
            <div class="card-title">📝 Feynman Mastery &amp; Completion Log</div>
          </div>
          <div class="card-body" style="display:flex;flex-direction:column;gap:10px;">
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Subject</label>
                <select class="field" id="feynman-subject" style="width:100%;">
                  ${["Mathematics", "Physical Science", "Biological Science", "Social Science", "Tamil", "English", "Hindi"]
                    .map((s) => `<option value="${s}" ${s === t.subject ? "selected" : ""}>${s}</option>`)
                    .join("")}
                </select>
              </div>
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Self-Mastery</label>
                <select class="field" id="feynman-mastery" style="width:100%;">
                  <option value="100%">100% — Can teach it cleanly</option>
                  <option value="85%" selected>85% — Clear, minor review</option>
                  <option value="65%">65% — Needs 1 more revision</option>
                </select>
              </div>
            </div>

            <div>
              <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">
                What did Tharun solve or memorize in this sprint?
              </label>
              <textarea class="field" id="feynman-notes" rows="4" style="width:100%;resize:vertical;"
                placeholder="Example: Solved Ex 2.4 Q1-5 independently without looking at the key."></textarea>
            </div>

            <button class="btn btn-ok" id="btn-log-feynman">✓ Complete &amp; Record Study Effort</button>
          </div>
        </section>
      </div>
    </div>
  `;

  // Live tick helper
  const updateLiveDom = () => {
    const dig = document.getElementById("focus-digits");
    const circ = document.getElementById("focus-ring-circle");
    if (dig) dig.textContent = formatClock(state.timer.remainingSeconds);
    if (circ) {
      const p = state.timer.totalSeconds > 0 ? Math.max(0, state.timer.remainingSeconds / state.timer.totalSeconds) : 0;
      circ.style.strokeDashoffset = String(circumference * (1 - p));
    }
  };

  container.querySelector("#btn-timer-toggle")?.addEventListener("click", () => {
    if (state.timer.running) {
      clearInterval(state.timer.intervalId);
      state.timer.intervalId = null;
      state.timer.running = false;
      callbacks.render();
    } else {
      state.timer.running = true;
      state.timer.intervalId = setInterval(() => {
        if (state.timer.remainingSeconds > 0) {
          state.timer.remainingSeconds -= 1;
          updateLiveDom();
        } else {
          clearInterval(state.timer.intervalId);
          state.timer.intervalId = null;
          state.timer.running = false;
          callbacks.playVoiceQuote();
          showToast("Sprint Complete! Log your Feynman mastery note.", "ok");
          callbacks.render();
        }
      }, 1000);
      callbacks.render();
    }
  });

  container.querySelector("#btn-timer-reset")?.addEventListener("click", () => {
    if (state.timer.intervalId) clearInterval(state.timer.intervalId);
    state.timer.intervalId = null;
    state.timer.running = false;
    state.timer.remainingSeconds = state.timer.totalSeconds;
    callbacks.render();
  });

  container.querySelector("#btn-timer-voice")?.addEventListener("click", callbacks.playVoiceQuote);
  container.querySelector("#btn-timer-zen")?.addEventListener("click", callbacks.toggleZen);

  container.querySelectorAll(".btn-ext").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const mins = Number(btn.dataset.mins || 5);
      state.timer.totalSeconds += mins * 60;
      state.timer.remainingSeconds += mins * 60;
      state.timer.extensionsMins += mins;
      try {
        const res = await callApi("log_time_extension", {
          extra_mins: mins,
          subject: state.timer.subject,
          slot_title: state.timer.slotTitle,
          reason: `Focus timer +${mins}m extension`,
        });
        state.audit = res.audit;
        showToast(`+${mins}m added • ${res.event.cascade_tier}`, "ok");
      } catch (err) {
        showToast(err.message, "err");
      }
      callbacks.render();
    });
  });

  container.querySelectorAll(".btn-preset").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (state.timer.intervalId) clearInterval(state.timer.intervalId);
      state.timer.intervalId = null;
      state.timer.running = false;
      const mins = Number(btn.dataset.mins || 25);
      state.timer.totalSeconds = mins * 60;
      state.timer.remainingSeconds = mins * 60;
      state.timer.subject = btn.dataset.subj || "Mathematics";
      state.timer.slotTitle = btn.dataset.title || "Focus Sprint";
      state.timer.extensionsMins = 0;
      callbacks.render();
    });
  });

  container.querySelector("#btn-log-feynman")?.addEventListener("click", async () => {
    const subj = container.querySelector("#feynman-subject").value;
    const mastery = container.querySelector("#feynman-mastery").value;
    const notes = container.querySelector("#feynman-notes").value.trim() || "Completed focused study sprint.";
    const studiedMins = Math.max(5, Math.round(state.timer.totalSeconds / 60));
    try {
      const res = await callApi("log_focus_session", {
        subject: subj,
        slot_title: state.timer.slotTitle,
        duration_mins: studiedMins,
        mastery,
        notes,
      });
      state.routine = res.routine;
      callbacks.updateHeader();
      showToast(`Recorded ${studiedMins}m for ${subj}! Will of Fire updated.`, "ok");
      container.querySelector("#feynman-notes").value = "";
    } catch (err) {
      showToast(err.message, "err");
    }
  });
}
