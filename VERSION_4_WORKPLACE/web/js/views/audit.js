/**
 * ScholasticPulse V4 — Parent Audit, Monthly Reports & Crash Diagnostics View
 */

import { callApi, escapeHtml, showToast } from "../api.js";
import { state } from "../state.js";

export async function renderAuditView(container, callbacks) {
  const audit = state.audit || {};
  const subjects = audit.subject_occurrence_audit?.subjects || [];
  const reports = audit.monthly_parent_reports || [];
  const events = audit.extension_events || [];

  if (!state.diagnostics) {
    try {
      state.diagnostics = await callApi("get_diagnostics");
    } catch {
      state.diagnostics = { logs_dir: "", latest_content: "Diagnostics unavailable." };
    }
  }

  const now = new Date();
  const monthName = now.toLocaleString("en-US", { month: "long", year: "numeric" });

  container.innerHTML = `
    <div class="grid-2" style="margin-bottom:16px;">
      <!-- Left: 7-Subject Weekly Coverage Loop -->
      <section class="card">
        <div class="card-header">
          <div class="card-title">📊 Official 7-Subject Coverage Loop</div>
          <span class="pill pill-ok">Daily Maths Rule Verified</span>
        </div>
        <div class="card-body" style="display:flex;flex-direction:column;gap:12px;">
          ${
            subjects.length
              ? subjects
                  .map((s) => {
                    const pct = Math.min(100, parseInt(String(s.occurrence_rate || "0"), 10) || 0);
                    return `
                      <div>
                        <div style="display:flex;justify-content:space-between;font-size:12.5px;margin-bottom:4px;">
                          <strong>${escapeHtml(s.subject)} <span style="color:var(--text-muted);font-weight:500;">(${escapeHtml(s.category)})</span></strong>
                          <span class="mono" style="color:var(--accent-2);">${escapeHtml(s.occurrence_rate)} • ${s.total_minutes_logged || 0}m</span>
                        </div>
                        <div class="bar-track"><div class="bar-fill" style="width:${pct}%;"></div></div>
                        <div style="font-size:11px;color:var(--text-muted);margin-top:3px;">${escapeHtml(s.rotation_status || "")}</div>
                      </div>`;
                  })
                  .join("")
              : `<div class="empty-state">No subject loop records yet.</div>`
          }
        </div>
      </section>

      <!-- Right: Monthly Parent Audit Reports -->
      <section class="card">
        <div class="card-header">
          <div class="card-title">🏅 Monthly Parent Audit Reports</div>
          <button class="btn btn-sm btn-primary" id="btn-submit-month-audit">Submit ${escapeHtml(monthName)} Report</button>
        </div>
        <div class="card-body">
          ${
            reports.length
              ? `<div class="slot-list">${reports
                  .map(
                    (r) => `
                    <div class="slot-row done">
                      <div class="slot-info">
                        <div class="slot-title">${escapeHtml(r.month_label || r.report_id)} — ${escapeHtml(r.earned_rank || "RANKED")}</div>
                        <div class="slot-meta">
                          Active Days: <strong>${r.active_study_days ?? 0}</strong> •
                          Total: <strong class="mono">${r.total_study_hours ?? 0} hrs</strong> •
                          Streak: <strong>${r.habit_streak ?? 0}d</strong>
                        </div>
                      </div>
                      <span class="pill pill-ok">Submitted</span>
                    </div>`
                  )
                  .join("")}</div>`
              : `<div class="empty-state">No monthly parent audit reports submitted yet. Click above to generate one for parents review.</div>`
          }

          <h4 style="font-size:12px;text-transform:uppercase;color:var(--text-dim);margin:14px 0 8px;">Recent Time Extensions &amp; Bedtime Guard Events</h4>
          ${
            events.length
              ? `<div class="slot-list">${events
                  .slice(-6)
                  .reverse()
                  .map(
                    (ev) => `
                    <div class="slot-row">
                      <div class="slot-time mono">+${ev.extra_mins}m</div>
                      <div class="slot-info">
                        <div class="slot-title">${escapeHtml(ev.subject)} — ${escapeHtml(ev.slot_title)}</div>
                        <div class="slot-meta">${escapeHtml(ev.cascade_tier || ev.reason || "")}</div>
                      </div>
                    </div>`
                  )
                  .join("")}</div>`
              : `<div style="font-size:12px;color:var(--text-muted);">No time extension overruns recorded.</div>`
          }
        </div>
      </section>
    </div>

    <!-- Bottom: Plain-English Crash Diagnostics & Local Logs -->
    <section class="card">
      <div class="card-header">
        <div class="card-title">🛡️ Crash Recovery &amp; Plain-English Diagnostics</div>
        <div style="display:flex;gap:6px;">
          <button class="btn btn-sm" id="btn-refresh-logs">🔄 Refresh Logs</button>
          <button class="btn btn-sm" id="btn-open-logs">📂 Open logs/ Folder</button>
        </div>
      </div>
      <div class="card-body">
        <div style="font-size:11.5px;color:var(--text-muted);margin-bottom:8px;">
          Persistent Data Dir: <span class="mono">${escapeHtml(state.dataDir)}</span> •
          Logs Dir: <span class="mono">${escapeHtml(state.diagnostics?.logs_dir || "")}</span>
        </div>
        <pre class="log-pre">${escapeHtml(state.diagnostics?.latest_content || "No logs yet.")}</pre>
      </div>
    </section>
  `;

  container.querySelector("#btn-submit-month-audit")?.addEventListener("click", async () => {
    try {
      const res = await callApi("submit_monthly_parent_report", now.getFullYear(), now.getMonth() + 1);
      state.audit = res.audit;
      showToast(`Submitted ${res.report.month_label} Parent Audit Report!`, "ok");
      callbacks.render();
    } catch (err) {
      showToast(err.message, "err");
    }
  });

  container.querySelector("#btn-refresh-logs")?.addEventListener("click", async () => {
    try {
      state.diagnostics = await callApi("get_diagnostics");
      callbacks.render();
      showToast("Diagnostics refreshed.", "ok");
    } catch (err) {
      showToast(err.message, "err");
    }
  });

  container.querySelector("#btn-open-logs")?.addEventListener("click", async () => {
    try {
      await callApi("open_logs_folder");
    } catch (err) {
      showToast(err.message, "err");
    }
  });
}
