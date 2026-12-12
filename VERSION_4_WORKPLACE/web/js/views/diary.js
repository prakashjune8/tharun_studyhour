/**
 * ScholasticPulse V4 — School Diary & Universal Importer View
 */

import { callApi, escapeHtml, showToast } from "../api.js";
import { state } from "../state.js";

export function renderDiaryView(container, callbacks) {
  const entries = state.diary?.diary_entries || [];
  const activeDate = state.selectedDate || new Date().toISOString().slice(0, 10);
  const currentEntry = entries.find((e) => e.date === activeDate);
  const items = currentEntry?.items || [];

  const dateOptions = entries
    .slice()
    .reverse()
    .map(
      (e) =>
        `<option value="${escapeHtml(e.date)}" ${e.date === activeDate ? "selected" : ""}>
          ${escapeHtml(e.display_date || e.date)} (${(e.items || []).length} items)
        </option>`
    )
    .join("");

  container.innerHTML = `
    <div class="grid-2">
      <!-- Left: Homework List for Selected Date -->
      <section class="card">
        <div class="card-header">
          <div class="card-title">📖 Senthil Public School Diary</div>
          <div style="display:flex;gap:6px;align-items:center;">
            <select class="field" id="diary-date-select">${dateOptions || `<option value="${activeDate}">${activeDate}</option>`}</select>
            <button class="btn btn-sm btn-primary" id="btn-import-file">📂 Import Photo / PDF / Doc</button>
          </div>
        </div>
        <div class="card-body">
          ${
            items.length
              ? `<div class="slot-list">${items
                  .map(
                    (it, idx) => `
                    <div class="slot-row ${it.completed ? "done" : ""}">
                      <input type="checkbox" class="diary-chk" data-idx="${idx}" ${it.completed ? "checked" : ""}
                        style="width:17px;height:17px;accent-color:var(--ok);cursor:pointer;" />
                      <div class="slot-info">
                        <div class="slot-title" style="${it.completed ? "text-decoration:line-through;color:var(--text-muted);" : ""}">
                          ${escapeHtml(it.subject)}: ${escapeHtml(it.task)}
                        </div>
                        <div class="slot-meta">
                          Type: <strong>${escapeHtml(it.task_type || "written")}</strong> • Est: <span class="mono">${Number(it.est_mins || 15)}m</span>
                        </div>
                      </div>
                      <div class="slot-actions">
                        ${it.completed ? `<span class="pill pill-ok">✓ Done</span>` : `<span class="pill">Pending</span>`}
                        <button class="btn btn-sm btn-danger btn-del-diary" data-idx="${idx}" title="Remove item">✕</button>
                      </div>
                    </div>`
                  )
                  .join("")}</div>`
              : `<div class="empty-state">No diary homework items for ${escapeHtml(activeDate)}. Add one on the right or import a diary photo/PDF.</div>`
          }
        </div>
      </section>

      <!-- Right: Quick-Add & Smart Text Paste -->
      <div style="display:flex;flex-direction:column;gap:14px;">
        <section class="card">
          <div class="card-header">
            <div class="card-title">➕ Quick-Add Homework Item</div>
          </div>
          <div class="card-body" style="display:flex;flex-direction:column;gap:10px;">
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Date</label>
                <input type="date" class="field" id="qa-date" value="${escapeHtml(activeDate)}" style="width:100%;" />
              </div>
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Subject</label>
                <select class="field" id="qa-subject" style="width:100%;">
                  ${["Mathematics", "Physical Science", "Biological Science", "Social Science", "Tamil", "English", "Hindi"]
                    .map((s) => `<option value="${s}">${s}</option>`)
                    .join("")}
                </select>
              </div>
            </div>

            <div>
              <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Homework Task</label>
              <input type="text" class="field" id="qa-task" style="width:100%;" placeholder="e.g., Ch-7 Ex 7.2 Q1-4 written in classwork" />
            </div>

            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Task Type</label>
                <select class="field" id="qa-type" style="width:100%;">
                  <option value="written">Written</option>
                  <option value="reading">Reading</option>
                  <option value="memorize">Memorize</option>
                  <option value="activity">Diagram / Activity</option>
                  <option value="bag_pack">School Bag Reminder</option>
                </select>
              </div>
              <div>
                <label style="font-size:11px;color:var(--text-muted);display:block;margin-bottom:4px;">Estimated Mins</label>
                <input type="number" class="field mono" id="qa-mins" value="25" min="5" max="60" style="width:100%;" />
              </div>
            </div>

            <button class="btn btn-primary" id="btn-qa-add">Add to Diary &amp; Rebalance Timetable</button>
          </div>
        </section>

        <section class="card">
          <div class="card-header">
            <div class="card-title">📋 Smart Paste Diary Text</div>
          </div>
          <div class="card-body" style="display:flex;flex-direction:column;gap:8px;">
            <textarea class="field" id="raw-diary-text" rows="4" style="width:100%;resize:vertical;"
              placeholder="Math: Ex 4.2 Q1-5&#10;Bio: Draw Neuron diagram&#10;Tamil: Learn Thirukkural 6-10"></textarea>
            <button class="btn" id="btn-parse-raw">Parse &amp; Merge Lines</button>
          </div>
        </section>
      </div>
    </div>
  `;

  container.querySelector("#diary-date-select")?.addEventListener("change", async (e) => {
    state.selectedDate = e.target.value;
    await callbacks.refreshSchedule();
  });

  container.querySelector("#btn-import-file")?.addEventListener("click", async () => {
    try {
      const res = await callApi("import_diary_via_dialog");
      if (res.cancelled) return;
      state.diary = res.diary;
      const latest = state.diary.diary_entries?.at(-1);
      if (latest) state.selectedDate = latest.date;
      await callbacks.refreshSchedule();
      showToast(`Imported diary file "${res.file}" successfully!`, "ok");
    } catch (err) {
      showToast(err.message, "err");
    }
  });

  container.querySelectorAll(".diary-chk").forEach((chk) => {
    chk.addEventListener("change", async () => {
      try {
        const idx = Number(chk.dataset.idx);
        const res = await callApi("toggle_diary_item_complete", activeDate, idx, chk.checked);
        state.diary = res.diary;
        state.undoDepth = res.undo_depth;
        await callbacks.refreshSchedule();
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });

  container.querySelectorAll(".btn-del-diary").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const idx = Number(btn.dataset.idx);
        const res = await callApi("delete_diary_item", activeDate, idx);
        state.diary = res.diary;
        state.undoDepth = res.undo_depth;
        await callbacks.refreshSchedule();
        showToast("Diary item removed (press Undo to restore).", "ok");
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });

  container.querySelector("#btn-qa-add")?.addEventListener("click", async () => {
    const task = container.querySelector("#qa-task").value.trim();
    if (!task) {
      showToast("Please enter a homework task description.", "err");
      return;
    }
    const targetDate = container.querySelector("#qa-date").value || activeDate;
    try {
      const res = await callApi("add_diary_item", targetDate, {
        subject: container.querySelector("#qa-subject").value,
        task,
        task_type: container.querySelector("#qa-type").value,
        est_mins: Number(container.querySelector("#qa-mins").value || 20),
      });
      state.diary = res.diary;
      state.selectedDate = targetDate;
      state.undoDepth = res.undo_depth;
      await callbacks.refreshSchedule();
      showToast("Homework added and timetable rebalanced!", "ok");
    } catch (err) {
      showToast(err.message, "err");
    }
  });

  container.querySelector("#btn-parse-raw")?.addEventListener("click", async () => {
    const raw = container.querySelector("#raw-diary-text").value.trim();
    if (!raw) {
      showToast("Paste at least one line of diary text first.", "err");
      return;
    }
    try {
      const res = await callApi("import_diary_raw_text", activeDate, raw);
      state.diary = res.diary;
      await callbacks.refreshSchedule();
      showToast(`Parsed and merged ${res.added} diary item(s)!`, "ok");
    } catch (err) {
      showToast(err.message, "err");
    }
  });
}
