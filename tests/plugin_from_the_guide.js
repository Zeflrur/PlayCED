// Plugin: cut_length.js - says how long all the cuts are together
// Written with: Claude Opus 5.6, from the text that "Write it with an AI" copies
FDIP.registerSkeleton({
  meta: {
    name: "cut_length", version: "1.0.0", api: 1,
    title: "Length of the cuts", summary: "Says how long all the cuts of a finished run are together, without the border.", features: ["One button after a sweep", "Uses your unit of length"],
    requires: ["getLeader", "openPluginModal", "closePluginModal", "addCompletionAction", "getUnit", "kernel.lengthText"]
  },
  dryRun(mock) { const w = mock.getLeader(); return w && w.units.length ? { ok: true } : { ok: false, reason: "There is no winner to look at." }; },
  mount(api) {
    // Around one unit: a circle, or straight lines between corners. Rounded corners are given as "about".
    const around = u => {
      if (!u.form) return 2 * Math.PI * u.r;
      const c = u.form.corners; return c.reduce((sum, p, i) => { const q = c[(i + 1) % c.length]; return sum + Math.hypot(q[0] - p[0], q[1] - p[1]); }, 0);
    };
    api.addCompletionAction("Length of the cuts", () => {
      const w = api.getLeader(); if (!w) return;
      const total = w.units.reduce((sum, u) => sum + around(u), 0), unit = api.getUnit(), about = w.units.some(u => u.form && u.form.round);
      api.openPluginModal("<h2>Length of the cuts</h2><p id='cutLengthSays'></p><button type='button' onclick='FDIP.closePluginModal()'>Close</button>");
      document.getElementById("cutLengthSays").textContent = w.units.length + " units, " + (about ? "about " : "") + (unit ? api.kernel.lengthText(total, "mm", unit) : total.toFixed(1)) + " of cuts in all, without the border.";
    });
  }
});
