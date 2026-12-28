# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Saving a run to a file and opening it again: nothing is lost, damaged files get an answer, and no formula runs."""
import io
import json
import socketserver
import threading
import unittest
import zipfile

import fdip_host
from tests._kernel_test_util import begin_with_a_number, has_node, run_node_script

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

SETUP = r'''
const legacy = o => Object.assign({ R: 80, r0: 8, mode: "tangent", bounded: true, topSeedCheck: true, stepDown: true,
  rExpr: "r_step * sqrt(n + offset)", tExpr: "n * tau / (phi ** 2) + offset * tau", rStep: 16, offset: 0 }, o || {});
const run = (cfg, box) => K.runPipeline({ solverMode: "manual", stack: "legacy", container: box === undefined ? K.containerFor("circle", 80, null) : box,
  config: Object.assign({ targetN: 30, maxSteps: 300, totalAttempts: 3, legacy: legacy() }, cfg || {}) }).result.then(r => r.blueprint);
const pick = (bp, keys) => { const o = {}; keys.forEach(k => { o[k] = bp[k]; }); return o; };
const rehash = bp => {
  bp.hashes.recipe = K.hashCanonical(pick(bp, ["space", "geometry", "container", "config", "seedExpression", "constraintStack"]));
  bp.hashes.result = K.hashCanonical(pick(bp, ["status", "attempts", "winner", "finalUnits", "unitMeta", "skipped", "effectiveFit", "metrics"]));
  const l = bp.eventLog;
  if (l && l.events) { const h = { schemaVersion: 1, recipeHash: l.recipeHash, level: l.level, complete: l.complete, events: l.events };
    if (l.attempts !== undefined) h.attempts = l.attempts; bp.hashes.eventLog = K.hashCanonical(h); }
  return bp;
};
const open = text => { const r = K.importBlueprint(text); assert.strictEqual(r.ok, true, JSON.stringify(r.error)); return r.blueprint; };
'''


def node(body):
    run_node_script(SETUP + "(async () => {" + body + "})().catch(e => { console.error(e); process.exit(1); });")


@unittest.skipUnless(has_node(), "Node.js not installed")
class SavedRunFileTest(unittest.TestCase):
    def test_full_and_winner_only_files_pass_the_replay_check(self):
        node(r'''
          const bp = await run(), all = open(K.exportBlueprint(bp)), won = open(K.exportBlueprint(bp, { attempts: "winner" }));
          assert.strictEqual(K.exportBlueprint(all), K.exportBlueprint(bp));
          let v = K.verifyBlueprint(all);
          assert.strictEqual(v.ok, true); assert.deepStrictEqual(v.checked, { attempts: 3, of: 3 }); assert.strictEqual(v.hashMatches.eventLog, true);
          v = K.verifyBlueprint(won);
          assert.strictEqual(v.ok, true); assert.deepStrictEqual(v.checked, { attempts: 1, of: 3 }); assert.deepStrictEqual(v.warnings, ["PARTIAL_EVENT_LOG"]);
          assert.strictEqual(won.attempts.length, 3); assert.deepStrictEqual(won.eventLog.attempts, [bp.winner.attemptIndex]);
          assert.strictEqual(won.hashes.recipe, bp.hashes.recipe); assert.strictEqual(won.hashes.result, bp.hashes.result);
          assert.strictEqual(K.exportBlueprint(won), K.exportBlueprint(bp, { attempts: "winner" }));
          assert.strictEqual(K.verifyBlueprint(won, { mode: "recompute", allowSeedCode: true }).ok, true);
          assert.strictEqual(K.verifyBlueprint(bp).ok, true, "exporting leaves the original alone");
          const none = open(K.exportBlueprint(bp, { includeEvents: false }));
          v = K.verifyBlueprint(none); assert.strictEqual(v.ok, null); assert.strictEqual(v.firstMismatch.reason, "MISSING_EVENT_LOG");
          assert.throws(() => K.exportBlueprint(null), /no finished run/); assert.throws(() => K.exportBlueprint(bp, { attempts: "some" }), /attempts must be/);
          won.eventLog.attempts = [1, 2, 3]; assert.strictEqual(K.verifyBlueprint(won).ok, false);
          assert.strictEqual(K.verifyBlueprint(rehash(won)).ok, false, "a file cannot claim steps it does not hold");
        ''')

    def test_a_false_efficiency_fails_the_replay_check(self):
        node(r'''
          const bp = JSON.parse(K.exportBlueprint(await run())); bp.attempts.find(a => a.index !== bp.winner.attemptIndex).metrics.eta = 0.99;
          const v = K.verifyBlueprint(rehash(bp)); assert.strictEqual(v.ok, false); assert.strictEqual(v.firstMismatch.path, "attempts.metrics.eta");
        ''')

    def test_every_single_field_corruption_gets_an_answer(self):
        node(r'''
          const text = K.exportBlueprint(await run({ targetN: 12, totalAttempts: 2, legacy: legacy({ stepDown: false }) })), paths = [];
          (function walk(o, p) { for (const k of Object.keys(o)) { if (Array.isArray(o) && +k > 2) break; paths.push([...p, k]); if (o[k] && typeof o[k] === "object") walk(o[k], [...p, k]); } })(JSON.parse(text), []);
          let tried = 0, passed = []; const same = K.canonicalJson(JSON.parse(text));
          for (const p of paths) for (const bad of [undefined, null, "x", -1, 1e300, {}, []]) for (const hashed of [false, true]) {
            const c = JSON.parse(text); let o = c; for (const k of p.slice(0, -1)) o = o[k];
            if (bad === undefined) delete o[p[p.length - 1]]; else o[p[p.length - 1]] = bad;
            if (K.canonicalJson(c) === same) continue;
            if (hashed) { try { rehash(c); } catch (e) { continue; } }
            tried++;
            const got = K.importBlueprint(JSON.stringify(c)), v = K.verifyBlueprint(c, { mode: "fold" });
            assert.ok(v.ok === true || v.ok === false || v.ok === null);
            if (!got.ok) assert.strictEqual(v.ok, false, p.join("."));
            if (v.ok === true && !hashed) passed.push(p[0] + "." + p[1]);
          }
          assert.ok(tried > 3000, String(tried));
          // Without new hashes only fields that no hash covers may change and still pass.
          const free = new Set(["stamp", "diagnostics", "ext", "hashes.engine", "eventLog.count", "eventLog.recipeHash", "eventLog.level", "eventLog.schemaVersion", "eventLog.embedded", "eventLog.attempts"]);
          assert.deepStrictEqual([...new Set(passed)].filter(x => !free.has(x) && !free.has(x.split(".")[0])), []);
        ''')

    def test_hostile_files_are_refused_quickly(self):
        node(r'''
          const text = K.exportBlueprint(await run({ targetN: 8, totalAttempts: 1 })), reason = t => { const r = K.importBlueprint(t); return r.ok ? "opened" : r.error.reason; };
          assert.strictEqual(reason("hello"), "NOT_JSON"); assert.strictEqual(reason(null), "NOT_TEXT"); assert.strictEqual(reason("[]"), "INVALID_BLUEPRINT"); assert.strictEqual(reason("null"), "INVALID_BLUEPRINT");
          assert.strictEqual(reason(text.slice(0, -40)), "NOT_JSON"); assert.strictEqual(reason("\uFEFF" + text), "opened");
          assert.strictEqual(reason(text.replace('"schemaVersion":1', '"schemaVersion":2')), "NEWER_VERSION");
          assert.strictEqual(reason('{"id":"BP-1","rExpr":"n","units":[]}'), "SAVED_LAYOUT");
          assert.strictEqual(reason(text.replace('"ext":{}', '"ext":{"a":' + "[".repeat(20000) + "]".repeat(20000) + "}")), "TOO_DEEP");
          assert.strictEqual(reason(text.replace('"ext":{}', '"ext":{"a":"' + "x".repeat(2e6) + '"}')), "TEXT_TOO_LONG");
          assert.strictEqual(reason(text.replace('"ext":{}', '"ext":{"__proto__":{"p":1}}')), "FORBIDDEN_KEY"); assert.strictEqual(({}).p, undefined);
          const kept = open(text.replace(/}$/, ',"later":{"a":1}}')); assert.deepStrictEqual(kept.ext, { later: { a: 1 } }); assert.strictEqual(kept.later, undefined); assert.strictEqual(K.verifyBlueprint(kept).ok, true);
          const loop = JSON.parse(text); loop.ext = { loop }; assert.strictEqual(K.verifyBlueprint(loop).firstMismatch.reason, "TOO_DEEP");
          const many = JSON.parse(text); many.finalUnits = Array.from({ length: 20000 }, (_, i) => ({ id: i, coords: [i * 20, 0], orientation: null, shape: "disk", params: { r: 1 } }));
          many.unitMeta = []; many.container = null; many.winner.container = null; many.attempts.forEach(a => { a.spec.container = null; }); rehash(many);
          const t = Date.now(); K.verifyBlueprint(many); assert.ok(Date.now() - t < 5000);
        ''')

    def test_opening_never_runs_the_formula(self):
        node(r'''
          globalThis.ran = 0; const bp = await run({ legacy: legacy({ rExpr: "(globalThis.ran = 1, r_step * sqrt(n + offset))" }) });
          assert.strictEqual(globalThis.ran, 1); globalThis.ran = 0;
          const back = open(K.exportBlueprint(bp));
          assert.strictEqual(K.verifyBlueprint(back).ok, true);
          const v = K.verifyBlueprint(back, { mode: "recompute" }); assert.strictEqual(v.ok, null); assert.deepStrictEqual(v.warnings, ["SEED_CODE_NOT_CONFIRMED"]);
          assert.strictEqual(globalThis.ran, 0);
        ''')

    def test_a_missing_plugin_is_not_called_a_mismatch(self):
        node(r'''
          const base = K.exportBlueprint(await run());
          for (const [path, set] of [["geometry.id", b => { b.geometry.id = "gone"; }], ["config.solveMode.id", b => { b.config.solveMode.id = "gone"; }], ["constraintStack", b => { b.constraintStack[0].id = "gone"; }]]) {
            const b = JSON.parse(base); set(b); rehash(b); b.eventLog.recipeHash = b.hashes.recipe; rehash(b);
            const v = K.verifyBlueprint(b, { mode: "recompute", allowSeedCode: true });
            assert.strictEqual(v.ok, null); assert.deepStrictEqual([v.firstMismatch.path, v.firstMismatch.reason, v.firstMismatch.id], [path, "PLUGIN_MISSING", "gone"]);
          }
        ''')

    def test_very_steep_formulas_do_not_hang_the_engine(self):
        node(r'''
          const bp = await run({ targetN: 40, totalAttempts: 1, legacy: legacy({ mode: "raw", bounded: false, stepDown: false, rExpr: "exp(3 * n)", tExpr: "n" }) }, null);
          assert.ok(Math.abs(bp.finalUnits[39].coords[0]) > 1e40); assert.strictEqual(K.verifyBlueprint(bp).ok, true);
        ''')


SET = "([id, v]) => { const e = document.getElementById(id); if (e.type === 'checkbox') e.checked = v; else e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }"


@unittest.skipUnless(sync_playwright, "Playwright not installed")
class SavedRunPageTest(unittest.TestCase):
    NUMBER = True                      # begins with a set number of units; False: as a new person sees it

    def setUp(self):
        if self.NUMBER:
            begin_with_a_number(self)
        self.server = socketserver.TCPServer(("127.0.0.1", 0), fdip_host.ModularHandler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        play = sync_playwright().start()
        self.addCleanup(play.stop)
        browser = play.chromium.launch()
        self.addCleanup(browser.close)
        self.page = browser.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto("http://127.0.0.1:%d/" % self.server.server_address[1])
        self.page.wait_for_selector('#pluginToolbar [data-fdip-label="Tolerance & Clumping"]', state="attached")

    def sweep(self, **fields):
        for key, value in fields.items():
            self.page.evaluate(SET, [key, value])
        self.page.click("#toggleRunBtn")
        self.page.wait_for_function("FDIP.blueprint.get() !== null && !running", timeout=90000)

    def save(self, which="all", plain=False):
        self.page.click("#saveRunBtn")
        if self.page.locator("#saveRunChoices").is_visible():
            self.page.check('input[name="saveRunWhich"][value="%s"]' % which)
        if plain:
            self.page.check("#saveRunPlain")
        with self.page.expect_download() as got:
            self.page.click("#saveRunGo")
        with open(got.value.path(), "rb") as f:
            return got.value.suggested_filename, f.read()

    def give(self, name, data):
        self.page.set_input_files("#openRunFile", {"name": name, "mimeType": "application/octet-stream", "buffer": data})

    def wait(self, text):
        self.page.wait_for_function("t => !fileCheck && document.getElementById('statusBanner').textContent.includes(t)", arg=text, timeout=60000)

    def refused(self, name, data):
        self.page.evaluate("() => { document.getElementById('statusBanner').textContent = ''; }")
        self.give(name, data)
        self.wait("Not opened.")
        return self.page.inner_text("#askText")

    def test_a_run_goes_out_and_comes_back_the_same(self):
        page = self.page
        self.assertFalse(page.locator("#saveRunBtn").is_visible())
        self.sweep(targetNNum=20, maxAttemptsNum=3, innerRNum=20)
        kept = page.evaluate("FDIP.kernel.exportBlueprint(FDIP.blueprint.get())")
        units = page.evaluate("JSON.stringify(sessions.map(s => [s.id, s.units.length, s.eta]).sort())")
        name, data = self.save()
        self.assertTrue(name.endswith(".json"))
        self.assertEqual(data.decode("utf-8"), kept)
        page.click("#clearResultsBtn")
        page.evaluate(SET, ["outerRNum", 90])                                # the opened run keeps its own container
        self.give(name, data)
        self.wait("replayed and checked")
        self.assertEqual(page.evaluate("FDIP.kernel.exportBlueprint(FDIP.blueprint.get())"), kept)
        self.assertEqual(page.evaluate("JSON.stringify(sessions.map(s => [s.id, s.units.length, s.eta]).sort())"), units)
        self.assertEqual(page.evaluate("FDIP.getContainerOutline().R"), 160)
        self.assertIn("Opened " + name, page.inner_text("#staleNote"))
        self.assertFalse(page.locator("#askBar").is_visible())
        page.click("#rerunCheckBtn")                                         # plain arithmetic: nothing to ask
        self.wait("Rerun matches")
        self.assertEqual(page.inner_text("#toggleRunBtn"), "Start Sweep")
        page.click("#clearResultsBtn")
        self.assertFalse(page.locator("#saveRunBtn").is_visible())
        self.assertEqual(self.errors, [])

    def test_an_overlap_run_passes_its_own_check(self):
        page = self.page
        for overlap in (0.2, -0.2):
            page.evaluate("() => { clearResults(); document.getElementById('strictOverlap').checked = false; }")
            self.sweep(innerRNum=20, targetNNum=25, maxAttemptsNum=1, overlapNum=overlap)
            self.assertIs(page.evaluate("FDIP.blueprint.verify().ok"), True, overlap)     # fillers keep 15% of the overlap or gap

    def test_a_large_run_is_zipped_and_the_zip_opens(self):
        page = self.page
        page.evaluate("() => { document.getElementById('hardwarePreset').value = 'workstation'; }")
        self.sweep(targetNNum=300, innerRNum=8, maxAttemptsNum=6)
        self.assertGreater(page.evaluate("FDIP.kernel.exportBlueprint(FDIP.blueprint.get()).length"), 5e6)
        name, data = self.save()
        self.assertTrue(name.endswith(".zip"))
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), [name[:-4] + ".json", "README.txt"])
            text = z.read(z.namelist()[0])
        plain_name, plain = self.save(plain=True)
        self.assertTrue(plain_name.endswith(".json"))
        self.assertEqual(plain, text)
        won_name, won = self.save("winner", plain=False)
        self.assertLess(len(won), len(plain) / 2)
        self.give(name, data)
        self.wait("Opened " + name + ": replayed and checked.")
        self.assertEqual(page.evaluate("sessions.length"), 6)
        self.give(won_name, won)
        self.wait("the winner only")
        self.assertEqual(page.evaluate("sessions.length"), 1)
        # A zip made elsewhere, with a hidden Mac copy first, opens too; one that lies about its size does not.
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("__MACOSX/._run.json", "x")
            z.writestr("folder/run.json", won if won_name.endswith(".json") else zipfile.ZipFile(io.BytesIO(won)).read(won_name[:-4] + ".json"))
        self.give("again.zip", out.getvalue())
        self.wait("Opened again.zip")
        bomb = io.BytesIO()
        with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("run.json", " " * 30000000)
        raw = bytearray(bomb.getvalue())
        at = raw.rindex(b"PK\x01\x02")
        raw[at + 24:at + 28] = (1000).to_bytes(4, "little")
        self.assertIn("damaged", self.refused("bomb.zip", bytes(raw)))
        self.assertIn("damaged", self.refused("cut.zip", data[:-3000]))
        flipped = bytearray(data)
        flipped[len(data) // 2] ^= 1
        self.assertIn("damaged", self.refused("flipped.zip", bytes(flipped)))
        self.assertEqual(self.errors, [])

    def test_bad_files_say_why_and_leave_the_screen_alone(self):
        page = self.page
        self.sweep(targetNNum=12, maxAttemptsNum=2, innerRNum=20)
        before = page.evaluate("FDIP.blueprint.get().hashes.result")
        text = page.evaluate("FDIP.kernel.exportBlueprint(FDIP.blueprint.get())")
        self.assertIn("not readable JSON", self.refused("a.json", b"hello"))
        self.assertIn("not text", self.refused("a.json", b"\xff\xfe\x00\x01"))
        self.assertIn("older version", self.refused("a.json", b'{"rExpr":"n","units":[]}'))
        empty = io.BytesIO()
        with zipfile.ZipFile(empty, "w") as z:
            z.writestr("notes.txt", "x")
        self.assertIn("no saved run", self.refused("a.zip", empty.getvalue()))
        self.assertEqual(page.evaluate("FDIP.blueprint.get().hashes.result"), before)
        self.assertEqual(page.evaluate("sessions.length"), 2)
        moved = json.loads(text)
        moved["finalUnits"][3]["coords"][0] += 0.5
        self.give("moved.json", json.dumps(moved).encode())
        self.wait("check failed")
        self.assertIn("does not match its own checksum", page.inner_text("#askText"))
        self.assertEqual(self.errors, [])

    def test_a_formula_in_a_file_is_text_everywhere(self):
        page = self.page
        page.evaluate("() => { window.ran = 0; }")
        self.sweep(targetNNum=12, maxAttemptsNum=1, innerRNum=20)
        text = page.evaluate("""() => {
          const K = FDIP.kernel, bp = JSON.parse(K.exportBlueprint(FDIP.blueprint.get()));
          const evil = "(window.ran = 1, n) /* <img src=x onerror='window.ran = 2'> */";
          bp.config.legacy.rExpr = bp.config.legacy.tExpr = evil; bp.seedExpression.terms.forEach(t => { t.source = evil; });
          const pick = keys => Object.fromEntries(keys.map(k => [k, bp[k]]));
          bp.hashes.recipe = K.hashCanonical(pick(["space", "geometry", "container", "config", "seedExpression", "constraintStack"]));
          const l = bp.eventLog;
          bp.hashes.eventLog = K.hashCanonical({ schemaVersion: 1, recipeHash: l.recipeHash, level: l.level, complete: l.complete, events: l.events });
          return JSON.stringify(bp);
        }""")
        self.give("evil.json", text.encode())
        self.wait("replayed and checked")
        for view in ("replay", "graph", "finished"):
            page.evaluate("v => FDIP.openResults(v)", view)
            page.click("#replayPlay") if view == "replay" else None
            page.wait_for_timeout(200)
            self.assertEqual(page.evaluate("document.querySelectorAll('#pluginModalBody img').length"), 0)
        page.evaluate("() => { FDIP.closePluginModal(); [...document.querySelectorAll('#promptActions button')][0].click(); }")
        page.wait_for_timeout(200)
        self.assertEqual(page.evaluate("[window.ran, document.querySelectorAll('#pluginModalBody img').length]"), [0, 0])


if __name__ == "__main__":
    unittest.main()
