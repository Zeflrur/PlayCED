// @visualTitle: Into a report
// Plugin: to_report.js — Hands the run you look at to Report, as a picture with its numbers, and keeps it in Saved
// Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
FDIP.registerSkeleton({
  meta: { name: "to_report", version: "1.0.0", api: 1,
    title: "Into a report", summary: "Hands a finished run to Report, with its picture, its numbers and what the audit says.",
    features: ["One press in the results", "The run is kept in Saved, so somebody else can do it again", "Its numbers can be used in every text of the report"],
    requires: ["registerPart", "toReport"] },
  dryRun() { return { ok: true, preview: "A button under the results that hands the run to Report." }; },
  mount(api) {
    api.registerPart({ id: "to-report", apiVersion: 1, name: "Into a report", places: ["results.exports"], order: 5, mount(box, part) {
      if (!part.record) return; const b = document.createElement("button"), says = document.createElement("span"); b.type = "button"; b.id = "toReportGo"; b.textContent = "Into a report"; b.title = "As a picture with its numbers. A copy of the run goes into Saved"; b.style.marginBottom = "8px"; says.setAttribute("role", "status"); says.style.cssText = "margin-left:10px;font-size:13px;color:var(--soft);";
      b.addEventListener("click", async () => { b.disabled = true; says.textContent = "Handing it over..."; const wrong = await api.toReport(); b.disabled = false; says.textContent = wrong || "It is in your report."; }); box.append(b, says);
    } });
  }
});
