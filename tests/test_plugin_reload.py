# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Plugins can be updated and taken out while the app runs, and leave nothing behind (roadmap A.3, K3.2)."""
import socketserver
import threading
import unittest

# Counts what a page would otherwise keep silently: timers, observers and listeners on anything still in the page.
COUNT = r"""(() => {
  const timers = new Set(), seen = new Set(), ears = [];
  const si = window.setInterval, ci = window.clearInterval;
  window.setInterval = (...a) => { const id = si(...a); timers.add(id); return id; };
  window.clearInterval = (id) => { timers.delete(id); ci(id); };
  for (const O of [MutationObserver, ResizeObserver]) {
    const ob = O.prototype.observe, di = O.prototype.disconnect;
    O.prototype.observe = function (...a) { seen.add(this); return ob.apply(this, a); };
    O.prototype.disconnect = function () { seen.delete(this); return di.apply(this); };
  }
  const E = EventTarget.prototype, add = E.addEventListener, rem = E.removeEventListener;
  E.addEventListener = function (t, f, o) { add.call(this, t, f, o); if (!ears.some(e => e[0] === this && e[1] === t && e[2] === f)) ears.push([this, t, f]); };
  E.removeEventListener = function (t, f, o) { rem.call(this, t, f, o); const i = ears.findIndex(e => e[0] === this && e[1] === t && e[2] === f); if (i >= 0) ears.splice(i, 1); };
  window.leftovers = () => ({ timers: timers.size, observers: seen.size,
    listeners: ears.filter(([el]) => el === window || el === document || document.contains(el)).length,
    elements: document.querySelectorAll("body *").length,
    hooks: pluginHooks.onSweepComplete.length + pluginHooks.onRunComplete.length,
    stages: Object.values(FDIP.kernel.listStages()).flat().length });
})()"""


class PageCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls.pw = sync_playwright().start()
            cls.browser = cls.pw.chromium.launch()
        except Exception as exc:
            raise unittest.SkipTest("playwright/chromium unavailable: %s" % exc)
        import fdip_host

        class Quiet(fdip_host.ModularHandler):
            def log_message(self, *args):
                pass
        cls.httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Quiet)
        cls.httpd.daemon_threads = True
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/" % cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.browser.close()
        cls.pw.stop()

    def page(self, extra=None, only=None):
        """`extra` maps plugin names to code; change it to change what is "on disk"."""
        pg = self.browser.new_page()
        self.addCleanup(pg.close)
        self.errors = []
        pg.on("pageerror", lambda e: self.errors.append(str(e)))
        pg.add_init_script(COUNT)

        def plugins(route):
            found = [p for p in route.fetch().json() if only is None or p["name"] in only]
            route.fulfill(json=found + [{"name": n, "code": c} for n, c in (extra or {}).items()])
        pg.route("**/api/plugins*", plugins)
        pg.goto(self.url)
        pg.wait_for_timeout(1700)
        return pg


class TestPluginReload(PageCase):
    def test_every_plugin_reloads_five_times_and_leaves_nothing_behind(self):
        pg = self.page()
        names = pg.evaluate("[...loadedPlugins.keys()]")
        self.assertGreaterEqual(len(names), 9)
        for name in names:
            with self.subTest(plugin=name):
                before = pg.evaluate("leftovers()")
                pg.evaluate("""async (n) => { for (let i = 0; i < 5; i++) { loadPlugin(n, loadedPlugins.get(n).code); await new Promise(r => setTimeout(r, 20)); } }""", name)
                pg.wait_for_timeout(1100)
                self.assertEqual(pg.evaluate("leftovers()"), before)
        self.assertEqual(self.errors, [])

    def test_a_plugin_taken_out_leaves_the_page_as_it_was(self):
        names = [n for n in self.page().evaluate("[...loadedPlugins.keys()]") if n != "version_history"]
        pg = self.page(only=[])
        clean = pg.evaluate("leftovers()")
        codes = {p["name"]: p["code"] for p in pg.request.get(self.url + "api/plugins").json()}
        for name in names:
            with self.subTest(plugin=name):
                self.assertTrue(pg.evaluate("([n, c]) => loadPlugin(n, c)", [name, codes[name]]))
                pg.wait_for_timeout(1100)
                pg.evaluate("(n) => unloadPlugin(n)", name)
                self.assertEqual(pg.evaluate("leftovers()"), clean)
        self.assertEqual(self.errors, [])

    def test_hidden_controls_come_back_when_their_plugin_goes(self):
        pg = self.page()
        pg.click("#fdipSidebarToggleHandle")
        self.assertFalse(pg.is_visible("#sidebar"))
        pg.evaluate("unloadPlugin('core_ui_layout')")
        self.assertTrue(pg.is_visible("#sidebar"))
        self.assertTrue(pg.is_visible("#pluginToolbar button:has-text('Screen Parts')"))
        self.assertTrue(pg.is_visible("#pluginToolbar button:has-text('Tolerance & Clumping')"))
        pg.keyboard.press("h")                                # nobody answers the key now
        self.assertTrue(pg.is_visible("#sidebar"))

    DEMO = """window.ran = window.ran || [];
      FDIP.onSweepComplete(() => { ran.push("hook %(v)s"); });
      FDIP.addToolbarButton("Graph demo", () => { ran.push("button %(v)s"); }, { group: "results" });
      FDIP.registerStage("adjust", () => null, { id: "demo_%(v)s", scope: "settle" });"""

    def test_an_update_applies_at_once_and_replaces_the_old_version(self):
        disk = {"zz_demo": self.DEMO % {"v": "one"}}
        pg = self.page(disk)
        disk["zz_demo"] = self.DEMO % {"v": "two"}
        self.assertEqual(pg.evaluate("FDIP.syncPlugins()"), {"changed": 1, "failed": []})
        pg.evaluate("pluginHooks.onSweepComplete.forEach(f => f(null, []))")
        pg.click("#pluginToolbar button:has-text('Results')")
        pg.click("#pluginModalBody button:has-text('Graph demo')")
        self.assertEqual(pg.evaluate("ran"), ["hook two", "button two"])
        ids = pg.evaluate("FDIP.kernel.listStages().adjust.map(s => s.id)")
        self.assertIn("demo_two", ids)
        self.assertNotIn("demo_one", ids)
        self.assertEqual(pg.evaluate("FDIP.syncPlugins()"), {"changed": 0, "failed": []})
        del disk["zz_demo"]                                   # removed from the folder
        pg.evaluate("FDIP.syncPlugins()")
        self.assertNotIn("demo_two", pg.evaluate("FDIP.kernel.listStages().adjust.map(s => s.id)"))
        self.assertEqual(pg.evaluate("[...document.querySelectorAll('button')].filter(b => /demo/.test(b.textContent) && b.closest('#pluginToolbar')).length"), 0)

    def test_a_broken_update_keeps_the_version_that_worked(self):
        disk = {"zz_demo": self.DEMO % {"v": "one"}}
        pg = self.page(disk)
        before = pg.evaluate("leftovers()")
        disk["zz_demo"] = self.DEMO % {"v": "two"} + " throw new Error('broken');"
        self.assertEqual(pg.evaluate("FDIP.syncPlugins()"), {"changed": 0, "failed": ["zz_demo"]})
        self.assertIn("Could not start: zz_demo", pg.evaluate("document.getElementById('updaterStatus').textContent"))
        self.assertEqual(pg.evaluate("leftovers()"), before)
        pg.evaluate("pluginHooks.onSweepComplete.forEach(f => f(null, []))")
        self.assertEqual(pg.evaluate("ran.at(-1)"), "hook one")
        self.assertEqual(pg.evaluate("FDIP.syncPlugins()"), {"changed": 0, "failed": []})   # not retried until it changes

    def test_no_plugin_can_take_the_place_of_another_by_accident(self):
        """Roadmap W.2: one owner for each button, stage, formula and result button."""
        adds = {"stage": "FDIP.registerStage('adjust', () => null, { id: 'shared', scope: 'settle', order: %d });", "button": "FDIP.addToolbarButton('Shared', () => { ran = %d; });",
                "formula": "FDIP.registerFormula('shared', 'Shared', 'n', 'n * %d');", "result button": "FDIP.addCompletionAction('Shared', () => { ran = %d; });", "energy term": "FDIP.registerConstraintTerm({ id: 'shared', apiVersion: 1, kind: 'soft', optIn: true, weight: %d, unitEnergy: () => 0, unitGradient: () => [0, 0] });"}
        for kind, code in adds.items():
            with self.subTest(kind):
                pg = self.page({"zz_a": code % 1, "zz_b": code % 2})
                self.assertEqual(pg.evaluate("['zz_a', 'zz_b'].map(n => loadedPlugins.has(n))"), [True, False])
                self.assertRegex(pg.evaluate("pluginErrors.get('zz_b')"), "^The " + kind + ".* belongs to the plugin zz_a")
                pg.evaluate("unloadPlugin('zz_a')")
                self.assertTrue(pg.evaluate("c => loadPlugin('zz_b', c)", code % 2))       # free again
                self.assertTrue(pg.evaluate("c => loadPlugin('zz_b', c)", code % 3))       # a new version of the same plugin takes its own place
                pg.evaluate("unloadPlugin('zz_b')")
                self.assertFalse(pg.evaluate("'shared' in PRESETS || FDIP.kernel.listStages().adjust.some(s => s.id === 'shared') || [...document.querySelectorAll('button, option')].some(b => b.textContent === 'Shared')"))
                self.assertEqual(self.errors, [])
        pg = self.page({"zz_c": "FDIP.registerStage('adjust', () => null, { id: 'legacy_circle_snap' });", "zz_d": "FDIP.registerFormula('swirl', 'x', 'n', 'n');"})
        self.assertIn("belongs to the app itself", pg.evaluate("pluginErrors.get('zz_c')"))
        self.assertIn("belongs to the app itself", pg.evaluate("pluginErrors.get('zz_d')"))
        hook = "FDIP.onSweepComplete(() => { window.hooked = (window.hooked || 0) + 1; });"                      # the same text in two plugins: both are called
        pg = self.page({"zz_a": hook, "zz_b": hook})
        pg.evaluate("pluginHooks.onSweepComplete.forEach(f => f(null, []))")
        self.assertEqual(pg.evaluate("window.hooked"), 2)

    def test_buttons_go_where_their_group_has_a_home(self):
        extra = {"zz_x": "FDIP.addToolbarButton('Mine', () => {}, { group: 'system', state: () => 'fine' }); FDIP.addToolbarButton('Lonely', () => {}, { group: 'nobody' }); FDIP.addToolbarButton('Old style', () => {}, 'amber');"
                         "FDIP.addToolbarButton('Card', () => { window.ran = 1; }, { group: 'sidebar', state: () => 'Set to 5' });"}
        pg = self.page(extra)
        shown = "[...document.querySelectorAll('#pluginToolbar button')].filter(b => b.offsetParent).map(b => b.textContent)"
        self.assertEqual(pg.evaluate(shown), ["Results", "System & Settings", "Lonely", "Old style"])
        pg.click("#pluginToolbar button:has-text('System & Settings')")
        self.assertIn("Mine", pg.inner_text("#menuBody"))
        pg.evaluate("FDIP.closePluginModal()")
        self.assertIn("Set to 5", pg.inner_text("#sidebarPluginCards"))
        pg.click("#sidebarPluginCards button[aria-label='Change Card']")
        self.assertEqual(pg.evaluate("window.ran"), 1)
        pg.evaluate("unloadPlugin('zz_x')")
        self.assertNotIn("Set to 5", pg.inner_text("#sidebarPluginCards"))
        pg.evaluate("unloadPlugin('core_ui_layout')")                        # no menus: everything is on the bar again
        self.assertIn("History & Health", pg.evaluate(shown))
        self.assertIn("Tolerance & Clumping", pg.evaluate(shown))
        self.assertEqual(self.errors, [])

    def test_the_sidebar_card_says_how_clumping_stands(self):
        pg = self.page()
        self.assertIn("Clumping 65%", pg.inner_text("#sidebarPluginCards"))
        pg.click("#sidebarPluginCards button")
        pg.wait_for_selector("#tcTolRange")
        pg.wait_for_timeout(60)
        pg.evaluate("() => { for (const [id, v] of [['tcTolRange', -0.3], ['tcClumpRange', 0]]) { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); } }")
        pg.click("#pluginModalBody button:has-text('Close')")
        self.assertIn("No clumping", pg.inner_text("#sidebarPluginCards"))
        self.assertEqual(pg.evaluate("() => [FDIP.getSettings().overlap, document.getElementById('strictOverlap').checked, document.getElementById('overlapNum').value]"), [{"mode": "ratio", "value": -0.3}, False, "-0.3"], "one gap, said in both places")

    def test_what_a_plugin_adds_later_is_taken_out_too(self):
        pg = self.page({"zz_late": "setTimeout(() => { FDIP.addToolbarButton('Late one', () => {}); const t = setInterval(() => {}, 1000); FDIP.onCleanup(() => clearInterval(t)); }, 50);"})
        n = pg.evaluate("leftovers()")["timers"]
        self.assertEqual(pg.locator("#pluginToolbar button:text-is('Late one')").count(), 1)
        pg.evaluate("unloadPlugin('zz_late')")
        self.assertEqual(pg.locator("#pluginToolbar button:text-is('Late one')").count(), 0)
        self.assertEqual(pg.evaluate("leftovers()")["timers"], n - 1)


class TestSmallestCircle(PageCase):
    """The dashed ring is a limit no layout can beat (roadmap 2.2)."""
    # Best known circle radius over unit radius, 1 to 20 circles (Wikipedia, "Circle packing in a circle", cut to 3 digits).
    BEST = [1, 2, 2.154, 2.414, 2.701, 3, 3, 3.304, 3.613, 3.813, 3.923, 4.029, 4.236, 4.328, 4.521, 4.615, 4.792, 4.863, 4.863, 5.122]

    def test_limit_is_never_above_the_best_known_packing(self):
        got = self.page().evaluate("Array.from({ length: 20 }, (_, i) => FDIP.theoreticalMinRadius(i + 1, 1))")
        proven = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 19}
        for n, (limit, best) in enumerate(zip(got, self.BEST), 1):
            self.assertLessEqual(limit, best + 0.001, n)
            if n in proven:
                self.assertGreaterEqual(limit, best - 0.001, n)
        self.assertEqual(got, sorted(got))

    def test_hexagonal_patches_never_beat_the_limit(self):
        worst = self.page().evaluate("""() => {
          const pts = [];
          for (let i = -40; i <= 40; i++) for (let j = -40; j <= 40; j++) pts.push([2 * i + j, j * Math.sqrt(3)]);
          let worst = 9;
          for (const [cx, cy] of [[0, 0], [1, 0], [1, 1 / Math.sqrt(3)], [0.3, 0.2]]) {
            const d = pts.map(p => Math.hypot(p[0] - cx, p[1] - cy)).sort((a, b) => a - b);
            for (let n = 1; n <= 2000; n++) worst = Math.min(worst, (d[n - 1] + 1) / FDIP.theoreticalMinRadius(n, 1));
          }
          return worst;
        }""")
        self.assertGreaterEqual(worst, 1 - 1e-12)
        self.assertLess(worst, 1.0001)                        # seven circles reach it

    def test_overlap_and_fillers_are_handled(self):
        got = self.page().evaluate("""() => {
          const ring = (s) => [{ x: 0, y: 0, r: 1 }].concat([0, 1, 2, 3, 4, 5].map(k => ({ x: s * Math.cos(k * Math.PI / 3), y: s * Math.sin(k * Math.PI / 3), r: 1 })));
          return [FDIP.theoreticalRadiusFor(ring(2)), FDIP.theoreticalRadiusFor(ring(1.5)), FDIP.theoreticalRadiusFor(ring(3)),
            FDIP.theoreticalRadiusFor(ring(2).concat([{ x: 1.1, y: 0.6, r: 0.1 }])), FDIP.theoreticalRadiusFor([])];
        }""")
        for value, want in zip(got, [3, 2.5, 3, 3, 0]):
            self.assertAlmostEqual(value, want, places=9)

    def test_circle_around_the_units_is_the_smallest(self):
        """Against trying every pair and triple, which is slow but plainly right."""
        bad = self.page().evaluate("""() => {
          let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
          for (let t = 0; t < 300; t++) {
            const n = 1 + t % 9, p = Array.from({ length: n }, () => ({ x: Math.round(rnd() * 8), y: Math.round(rnd() * 8), r: 1 }));
            const got = FDIP.fullSizeCircle(p), holds = (x, y, r) => p.every(q => Math.hypot(q.x - x, q.y - y) <= r + 1e-9);
            let best = n === 1 || holds(p[0].x, p[0].y, 0) ? 0 : Infinity;
            for (const a of p) for (const b of p) {
              const x = (a.x + b.x) / 2, y = (a.y + b.y) / 2, r = Math.hypot(a.x - b.x, a.y - b.y) / 2;
              if (r < best && holds(x, y, r)) best = r;
              for (const c of p) {
                const d = 2 * ((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)); if (!d) continue;
                const B = (b.x - a.x) ** 2 + (b.y - a.y) ** 2, C = (c.x - a.x) ** 2 + (c.y - a.y) ** 2;
                const u = ((c.y - a.y) * B - (b.y - a.y) * C) / d, v = ((b.x - a.x) * C - (c.x - a.x) * B) / d, s = Math.hypot(u, v);
                if (s < best && holds(a.x + u, a.y + v, s)) best = s;
              }
            }
            if (Math.abs(got.radius - 1 - best) > 1e-9 || !holds(got.x, got.y, got.radius - 1)) return [t, got.radius - 1, best];
          }
          return null;
        }""")
        self.assertIsNone(bad)


if __name__ == "__main__":
    unittest.main()
