# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fit monotonicity fallback (contract 6.3), driven through runPipeline.

Each job packs two tiny units, which fit at every allowed scale unless the test's
oracle stops the attempt after the seed unit. solve() asserts that this makes the
oracle the true feasibility function.
"""
import socketserver
import threading
import unittest
from tests._kernel_test_util import has_node, run_node_script

HELPERS = r'''
const fit = K.getSolverMode("fit");
async function solve(oracle, extra, limits) {
  const mode = Object.assign({}, fit, {
    shouldContinue(progress, ctx) {
      if (!oracle(ctx.config.overrides.scale)) return { continue: false, reason: "oracle" };
      return fit.shouldContinue(progress, ctx);
    }
  });
  const config = Object.assign({ targetN: 2, maxSteps: 50, fitTolerance: 0.05,
    legacy: { R: 100, r0: 0.01, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: false,
      rExpr: "r_step * sqrt(n + offset)", tExpr: "n", rStep: 0.05, offset: 0 } }, extra || {});
  const res = await K.runPipeline({ solverMode: mode, stack: "legacy", config, limits,
    container: K.containerFor("circle", 100, null) }).result;
  const scales = res.attempts.map(a => a.spec.overrides.scale);
  for (const a of res.attempts) {
    const s = a.spec.overrides.scale;
    assert.strictEqual(a.count >= 2, !!oracle(s), "harness: feasibility differs from oracle at s=" + s);
  }
  const win = res.attempts.find(a => a.index === res.winner.winnerId).spec.overrides.scale;
  return { res, scales, win };
}
const within = (s, a, b) => s >= a && s <= b;
const noticed = (out) => out.res.blueprint.diagnostics.warnings.includes("MONOTONE_VIOLATED");
'''


@unittest.skipUnless(has_node(), "Node.js not installed")
class TestFitMonotone(unittest.TestCase):
    def run_js(self, body):
        run_node_script(HELPERS + "(async () => {" + body + "})();")

    def test_monotone_jobs_are_not_flagged_or_scanned(self):
        self.run_js(r'''
          // [threshold, attempts 0.6.1.3 used]; the deeper check may add exactly one.
          for (const [t, before] of [[0.0137, 13], [0.07, 11], [0.2, 9], [0.3, 8], [0.33, 8], [0.61, 7], [0.97, 7], [1.7, 7], [5.3, 9]]) {
            const out = await solve(s => s >= t);
            assert.strictEqual(out.res.winner.monotone, "ok", "t=" + t);
            assert(!noticed(out), "no warning expected, t=" + t);
            assert(out.win >= t && out.win <= t / 0.95 + 1e-9, "t=" + t + " win=" + out.win);
            assert(out.scales.length <= before + 1, "t=" + t + " attempts=" + out.scales.length);
          }
        ''')

    def test_deeper_check_finds_a_smaller_feasible_pocket(self):
        self.run_js(r'''
          const out = await solve(s => s >= 0.3 || within(s, 0.255, 0.279));
          assert.strictEqual(out.res.winner.monotone, "violated");
          assert(noticed(out), "diagnostics.warnings must record the violation");
          assert(out.win < 0.27, "win=" + out.win);
        ''')

    def test_scan_steps_down_far_enough_to_find_a_second_pocket(self):
        self.run_js(r'''
          const out = await solve(s => s >= 0.3 || within(s, 0.270, 0.279) || within(s, 0.220, 0.232));
          assert.strictEqual(out.res.winner.monotone, "violated");
          assert(out.win <= 0.232, "win=" + out.win);
        ''')

    def test_iteration_budget_is_never_exceeded(self):
        self.run_js(r'''
          for (let max = 1; max <= 24; max++) {
            const out = await solve(s => s >= 0.3 || within(s, 0.255, 0.279), { maxFitIters: max });
            assert(out.scales.length <= max, "max=" + max + " attempts=" + out.scales.length);
          }
        ''')

    def test_probes_stay_inside_the_scale_limit(self):
        self.run_js(r'''
          const limits = { maxScaleFactor: 4 };
          const out = await solve(s => s >= 0.26, {}, limits);
          assert(out.scales.every(s => s >= 0.25 - 1e-12), out.scales.join(","));
          assert(out.win >= 0.26);
        ''')


# Swaps in a forced result so the page's wording is tested apart from the solver.
FORCE = """(value) => { const k = window.FDIP.kernel, real = k.runPipeline;
  k.runPipeline = (req) => { const h = real(req);
    h.result = h.result.then(res => { res.winner.monotone = value; return res; }); return h; };
  const set = (id, v) => { const e = document.getElementById(id); e.value = v;
    e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event('change')); };
  set('solveModeSelect', 'fit'); set('maxAttemptsNum', 1); set('targetNNum', 16);
  document.getElementById('toggleRunBtn').click(); }"""


class TestFitMonotoneNotice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls.pw = sync_playwright().start()
            cls.browser = cls.pw.chromium.launch()
        except Exception as exc:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % exc)
        import fdip_host
        cls.httpd = socketserver.TCPServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/" % cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.browser.close()
        cls.pw.stop()

    def summary(self, value):
        page = self.browser.new_page()
        page.goto(self.url)
        page.wait_for_timeout(1200)
        page.evaluate(FORCE, value)
        page.wait_for_selector("#completionPrompt.show", timeout=120000)
        text = page.inner_text("#metricsBanner")
        page.close()
        return text

    def test_summary_mentions_a_violation(self):
        self.assertIn("not monotone", self.summary("violated"))

    def test_summary_is_quiet_otherwise(self):
        text = self.summary("ok")
        self.assertIn("Sizes tried", text)
        self.assertNotIn("not monotone", text)


if __name__ == "__main__":
    unittest.main()
