/**
 * ScholasticPulse V4 — Unified Exam Studio (Study Ledger + Face A + Face B + Error Bank)
 */

import { callApi, escapeHtml, showToast } from "../api.js";
import { state } from "../state.js";

export async function renderExamView(container, callbacks) {
  if (!state.examDashboard) {
    container.innerHTML = `<div class="empty-state">Loading Exam Studio V4...</div>`;
    try {
      state.examDashboard = await callApi("get_exam_dashboard");
    } catch (err) {
      container.innerHTML = `<div class="empty-state">Unable to load Exam Studio: ${escapeHtml(err.message)}</div>`;
      return;
    }
  }

  const dash = state.examDashboard;
  const sub = state.examSubtab || "ledger";
  const exams = dash.generated_exams || [];
  const ledgerEntries = dash.ledger?.entries || [];
  const errors = dash.error_bank?.errors || [];

  let bodyHtml = "";

  if (sub === "ledger") {
    bodyHtml = `
      <section class="card">
        <div class="card-header">
          <div class="card-title">📚 3-Head Cognitive Study Ledger (${dash.ledger?.total_entries || ledgerEntries.length} units)</div>
          <button class="btn btn-sm btn-primary" id="btn-sync-ledger">🔄 Auto-Sync from Diary &amp; Portions</button>
        </div>
        <div class="card-body">
          ${
            ledgerEntries.length
              ? `<div class="slot-list">${ledgerEntries
                  .slice(-20)
                  .reverse()
                  .map(
                    (e) => `
                    <div class="slot-row">
                      <div class="slot-time mono">${escapeHtml(e.date || e.week_key || "Unit")}</div>
                      <div class="slot-info">
                        <div class="slot-title">${escapeHtml(e.subject || "Subject")} — ${escapeHtml(e.topic || e.task || "Studied Topic")}</div>
                        <div class="slot-meta">Head: <strong>${escapeHtml(e.cognitive_head || e.head || "Core")}</strong></div>
                      </div>
                      <span class="pill pill-info">${escapeHtml(e.source || "Diary")}</span>
                    </div>`
                  )
                  .join("")}</div>`
              : `<div class="empty-state">No ledger entries yet. Click Auto-Sync to catalog Tharun's studied units.</div>`
          }
        </div>
      </section>`;
  } else if (sub === "face_a") {
    bodyHtml = `
      <div class="grid-2">
        <section class="card">
          <div class="card-header">
            <div class="card-title">📝 Face A — Question Paper Architect (Smart Time Dial)</div>
          </div>
          <div class="card-body" style="display:flex;flex-direction:column;gap:12px;">
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Subject</label>
                <select class="field" id="fa-subject" style="width:100%;">
                  ${["Mathematics", "Physical Science", "Biological Science", "Social Science", "Tamil", "English", "Hindi"]
                    .map((s) => `<option value="${s}">${s}</option>`)
                    .join("")}
                </select>
              </div>
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Smart Time Dial</label>
                <select class="field" id="fa-time" style="width:100%;">
                  <option value="5">5m Rapid Sprint (5 Marks)</option>
                  <option value="10">10m Express Check (10 Marks)</option>
                  <option value="20" selected>20m Standard Test (15 Marks)</option>
                  <option value="35">35m Full Chapter Exam (25 Marks)</option>
                </select>
              </div>
            </div>

            <label style="display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--text-muted);cursor:pointer;">
              <input type="checkbox" id="fa-offline" checked style="accent-color:var(--accent);" />
              Use Zero-Lag Offline Deterministic Engine (uncheck to use Gemini Flash API)
            </label>

            <button class="btn btn-primary" id="btn-gen-qp">⚡ Generate Printable Question Paper &amp; Answer Booklet PDF</button>
          </div>
        </section>

        <section class="card">
          <div class="card-header">
            <div class="card-title">📄 Generated Question Papers (${exams.length})</div>
          </div>
          <div class="card-body">
            ${
              exams.length
                ? `<div class="slot-list">${exams
                    .map(
                      (ex) => `
                      <div class="slot-row">
                        <div class="slot-info">
                          <div class="slot-title">${escapeHtml(ex.subject)} — ${escapeHtml(ex.title)}</div>
                          <div class="slot-meta mono">${escapeHtml(ex.exam_id)} • ${ex.total_marks}M • ${ex.duration_mins}m</div>
                        </div>
                        <div class="slot-actions">
                          <button class="btn btn-sm btn-preview-qp" data-id="${escapeHtml(ex.exam_id)}">👁 Preview</button>
                          ${ex.pdf_path ? `<button class="btn btn-sm btn-open-pdf" data-path="${escapeHtml(ex.pdf_path)}">QP PDF</button>` : ""}
                          ${ex.answer_sheet_pdf ? `<button class="btn btn-sm btn-open-pdf" data-path="${escapeHtml(ex.answer_sheet_pdf)}">Booklet</button>` : ""}
                        </div>
                      </div>`
                    )
                    .join("")}</div>`
                : `<div class="empty-state">No generated question papers found yet. Generate one on the left!</div>`
            }
          </div>
        </section>
      </div>`;
  } else if (sub === "face_b") {
    bodyHtml = `
      <section class="card">
        <div class="card-header">
          <div class="card-title">🔍 Face B — Handwritten Sheet Ingestion &amp; CBSE 4-Tier Evaluator</div>
        </div>
        <div class="card-body" style="display:flex;flex-direction:column;gap:12px;">
          <p style="font-size:13px;color:var(--text-muted);">
            Select a generated exam below and upload Tharun's handwritten answer sheet photo/PDF to trigger step-wise Method, Accuracy, Formulation, and Unit Box evaluation.
          </p>
          <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
            <select class="field" id="fb-exam-id" style="min-width:300px;">
              ${
                exams.length
                  ? exams.map((ex) => `<option value="${escapeHtml(ex.exam_id)}">${escapeHtml(ex.subject)} — ${escapeHtml(ex.exam_id)}</option>`).join("")
                  : `<option value="">Generate a Question Paper in Face A first</option>`
              }
            </select>
            <button class="btn btn-primary" id="btn-eval-upload" ${exams.length ? "" : "disabled"}>
              📤 Upload Handwritten Sheet &amp; Grade
            </button>
          </div>
          <div id="fb-result-box"></div>
        </div>
      </section>`;
  } else {
    bodyHtml = `
      <div class="grid-2">
        <section class="card">
          <div class="card-header">
            <div class="card-title">🩹 Student Error Bank (${errors.length} logged)</div>
          </div>
          <div class="card-body">
            ${
              errors.length
                ? `<div class="slot-list">${errors
                    .map(
                      (er, idx) => `
                      <div class="slot-row ${er.resolved ? "done" : ""}">
                        <div class="slot-info">
                          <div class="slot-title">
                            ${escapeHtml(er.subject || "General")} • ${escapeHtml(er.category || "Mistake")}
                            ${er.error_flag ? `<span class="pill pill-warn" style="margin-left:6px;font-size:10px;">${escapeHtml(er.error_flag)}</span>` : ""}
                            ${er.trap_word ? `<span style="color:var(--accent-2);font-weight:600;">(${escapeHtml(er.trap_word)})</span>` : ""}
                          </div>
                          <div class="slot-meta">${escapeHtml(er.slip || er.mistake || er.description || "")}</div>
                          ${(er.fix || er.correction) ? `<div class="slot-meta" style="color:#34d399;">Fix: ${escapeHtml(er.fix || er.correction)}</div>` : ""}
                        </div>
                        <button class="btn btn-sm ${er.resolved ? "btn-ok" : ""} btn-toggle-err" data-idx="${idx}">
                          ${er.resolved ? "✓ Healed" : "Mark Healed"}
                        </button>
                      </div>`
                    )
                    .join("")}</div>`
                : `<div class="empty-state">Zero unresolved mistakes in Error Bank!</div>`
            }
          </div>
        </section>

        <section class="card">
          <div class="card-header">
            <div class="card-title">➕ Log New Mistake for Morning Clinic</div>
          </div>
          <div class="card-body" style="display:flex;flex-direction:column;gap:10px;">
            <select class="field" id="eb-subject">
              ${["Mathematics", "Tamil", "English", "Hindi", "Physical Science", "Biological Science", "Social Science"]
                .map((s) => `<option value="${s}">${s}</option>`)
                .join("")}
            </select>
            <select class="field" id="eb-flag">
              <option value="CONCEPTUAL_GAP">CONCEPTUAL_GAP — Formula / Theorem recall gap</option>
              <option value="CALCULATION_SLIP" selected>CALCULATION_SLIP — Arithmetic, sign, or decimal slip</option>
              <option value="FORMAT_OMISSION">FORMAT_OMISSION — Missing units, rough work, or final box</option>
            </select>
            <input class="field" id="eb-category" placeholder="Category (e.g., Tamil Spelling, Sign Flip, Missing Unit)" />
            <textarea class="field" id="eb-mistake" rows="3" placeholder="What mistake happened?"></textarea>
            <input class="field" id="eb-correction" placeholder="Correct rule / formula to drill" />
            <button class="btn btn-primary" id="btn-eb-add">Save to Error Bank</button>
          </div>
        </section>
      </div>`;
  }

  container.innerHTML = `
    <div class="subtabs">
      <button class="subtab ${sub === "ledger" ? "active" : ""}" data-sub="ledger">📚 Study Ledger</button>
      <button class="subtab ${sub === "face_a" ? "active" : ""}" data-sub="face_a">📝 Face A: Question Architect</button>
      <button class="subtab ${sub === "face_b" ? "active" : ""}" data-sub="face_b">🔍 Face B: Evaluator &amp; Binder</button>
      <button class="subtab ${sub === "error_bank" ? "active" : ""}" data-sub="error_bank">🩹 Error Bank (${errors.filter((e) => !e.resolved).length})</button>
    </div>
    ${bodyHtml}
  `;

  container.querySelectorAll(".subtab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.examSubtab = btn.dataset.sub;
      callbacks.render();
    });
  });

  container.querySelector("#btn-sync-ledger")?.addEventListener("click", async () => {
    try {
      await callApi("sync_study_ledger");
      state.examDashboard = await callApi("get_exam_dashboard");
      showToast("Study Ledger synced with Diary & Exam Portions!", "ok");
      callbacks.render();
    } catch (err) {
      showToast(err.message, "err");
    }
  });

  container.querySelector("#btn-gen-qp")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Generating Printable PDFs...";
    try {
      const res = await callApi("generate_exam_paper", {
        subject: container.querySelector("#fa-subject").value,
        time_mins: Number(container.querySelector("#fa-time").value || 20),
        force_offline: container.querySelector("#fa-offline").checked,
      });
      state.examDashboard = await callApi("get_exam_dashboard");
      showToast(`Generated ${res.exam_id} + Printable Answer Booklet!`, "ok");
      callbacks.render();
    } catch (err) {
      showToast(err.message, "err");
      btn.disabled = false;
      btn.textContent = "⚡ Generate Printable Question Paper & Answer Booklet PDF";
    }
  });

  container.querySelectorAll(".btn-preview-qp").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const res = await callApi("get_exam_preview_html", btn.dataset.id);
        const backdrop = document.createElement("div");
        backdrop.className = "modal-backdrop";
        backdrop.innerHTML = `
          <div class="modal-dialog">
            <div class="card-header">
              <div class="card-title">👁 Question Paper Preview — ${escapeHtml(res.title || res.exam_id)}</div>
              <button class="btn btn-sm" id="btn-close-modal">✕ Close (Esc)</button>
            </div>
            <iframe class="modal-iframe" id="qp-preview-frame"></iframe>
          </div>`;
        document.body.appendChild(backdrop);
        backdrop.querySelector("#qp-preview-frame").srcdoc = res.html;
        backdrop.querySelector("#btn-close-modal").addEventListener("click", () => backdrop.remove());
        backdrop.addEventListener("click", (e) => {
          if (e.target === backdrop) backdrop.remove();
        });
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });

  container.querySelectorAll(".btn-open-pdf").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await callApi("open_file_native", btn.dataset.path);
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });

  container.querySelector("#btn-eval-upload")?.addEventListener("click", async () => {
    const examId = container.querySelector("#fb-exam-id").value;
    if (!examId) return;
    try {
      const res = await callApi("evaluate_exam_via_dialog", examId);
      if (res.cancelled) return;
      showToast(`Evaluated ${examId} successfully!`, "ok");
      const box = container.querySelector("#fb-result-box");
      if (box) {
        const ev = res.evaluation || {};
        const scored = ev.total_scored ?? ev.marks_awarded ?? "--";
        const maxM = ev.total_marks ?? ev.max_marks ?? "--";
        const method = ev.method_marks ?? ev.step_summary?.method ?? "Checked";
        const acc = ev.accuracy_marks ?? ev.step_summary?.accuracy ?? "Checked";
        const form = ev.formulation_marks ?? ev.step_summary?.formulation ?? "Checked";
        const unit = ev.unit_box_marks ?? ev.step_summary?.units ?? "Checked";
        box.innerHTML = `
          <div class="card" style="margin-top:8px;padding:12px;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong style="font-size:14px;">CBSE 4-Tier Step-Marking Scorecard</strong>
              <span class="pill pill-ok mono" style="font-size:13px;">Score: ${escapeHtml(scored)} / ${escapeHtml(maxM)}</span>
            </div>
            <div class="rubric-grid">
              <div class="rubric-box"><div class="rubric-val mono">${escapeHtml(method)}</div><div class="rubric-lbl">Method (M)</div></div>
              <div class="rubric-box"><div class="rubric-val mono">${escapeHtml(acc)}</div><div class="rubric-lbl">Accuracy (A)</div></div>
              <div class="rubric-box"><div class="rubric-val mono">${escapeHtml(form)}</div><div class="rubric-lbl">Formulation (F)</div></div>
              <div class="rubric-box"><div class="rubric-val mono">${escapeHtml(unit)}</div><div class="rubric-lbl">Unit Box (U)</div></div>
            </div>
            <details style="margin-top:8px;">
              <summary style="cursor:pointer;font-size:12px;color:var(--text-muted);">View detailed JSON breakdown</summary>
              <pre class="log-pre" style="margin-top:8px;">${escapeHtml(JSON.stringify(ev, null, 2))}</pre>
            </details>
          </div>`;
      }
    } catch (err) {
      showToast(err.message, "err");
    }
  });

  container.querySelector("#btn-eb-add")?.addEventListener("click", async () => {
    const mistake = container.querySelector("#eb-mistake").value.trim();
    if (!mistake) {
      showToast("Describe the mistake before saving.", "err");
      return;
    }
    try {
      const res = await callApi("add_error_bank_entry", {
        subject: container.querySelector("#eb-subject").value,
        error_flag: container.querySelector("#eb-flag").value,
        category: container.querySelector("#eb-category").value.trim() || "General",
        mistake,
        correction: container.querySelector("#eb-correction").value.trim(),
      });
      state.examDashboard.error_bank = res.error_bank;
      showToast("Saved to Student Error Bank!", "ok");
      callbacks.render();
    } catch (err) {
      showToast(err.message, "err");
    }
  });

  container.querySelectorAll(".btn-toggle-err").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const res = await callApi("toggle_error_resolved", Number(btn.dataset.idx));
        state.examDashboard.error_bank = res.error_bank;
        callbacks.render();
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });
}
