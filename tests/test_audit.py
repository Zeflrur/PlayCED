# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The audit (contract 65): ways that work differently agree on sound runs and notice broken ones, nobody is right by default, and all of it is written down."""
import json
import os
import re
import unittest

from tests import test_news, test_saved
from tests._kernel_test_util import ROOT, has_node, run_node_script
from tests.test_shapes import module


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


HEAD = r'''const PLAYCED_LOOK = { make: () => ({ style: {}, append() {} }), color: () => "" }, PLAYCED_SAVED = { log: async (...a) => { lines.push(a); return true; } }, lines = [], store = {}; global.localStorage = { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; } };
''' + module("fdip_cut.js", "CUT") + "const PLAYCED_CUT_ = PLAYCED_CUT;\n" + read("core", "fdip_audit.js").split("// ==== AUDIT BEGIN ====")[1] + r'''
const A = PLAYCED_AUDIT, FOUR = ["measured", "points", "exact", "again"], run = async (s, change) => { const req = Object.assign(K.requestFrom(K.cleanSettings(s)), { background: true }); return JSON.parse(JSON.stringify((await K.runPipeline(req).result).blueprint)); };
const go = work => work().then(() => process.exit(0), e => { console.error(e); process.exit(1); });
'''


@unittest.skipUnless(has_node(), "Node.js not installed")
class WaysTest(unittest.TestCase):
    def test_sound_runs_hold_and_broken_ones_do_not(self):
        run_node_script(HEAD + r'''go(async () => {
          for (const s of [{ solveMode: "fill", R: 130, r0: 14 }, { solveMode: "fit", targetN: 5, r0: 16, R: 100, rowsToo: true }, { solveMode: "fill", shape: "hexagon", R: 90, r0: 9, mode: "rows" }, { solveMode: "manual", targetN: 20, r0: 10, R: 120, overlap: { mode: "units", value: 2 } }, { solveMode: "fill", R: 110, r0: 9, margin: 6, zones: [{ at: [30, 20], r: 25 }], stepDown: false }, { solveMode: "manual", targetN: 9, r0: 10, bounded: false }]) {
            const bp = await run(s), a = await A.run(bp, { ids: FOUR }); assert.strictEqual(a.state, "holds", JSON.stringify([s, a.results])); assert(a.results.every(r => r.ok === true), JSON.stringify([s, a.results]));
            if (s.bounded === false) continue; const u = bp.finalUnits.find(x => x.id === bp.unitMeta.find(m => m.role !== "filler" && m.role !== "seed").id), worse = change => { const b = JSON.parse(JSON.stringify(bp)); change(b.finalUnits.find(x => x.id === u.id)); return A.run(b, { ids: ["measured", "exact"] }); };
            const out = await worse(x => { x.coords = [s.R + 1, 0]; }); assert.strictEqual(out.state, "fails"); assert(/outside|edge/.test(out.results[0].found.join()), out.results[0].found.join()); if (!s.overlap) { const on = await worse(x => { x.coords = bp.finalUnits.find(y => y.id !== u.id).coords.map((v, k) => v + (k ? 0 : 0.3)); }); assert(on.results.every(r => r.ok === false && /closer/.test(r.found.join())), JSON.stringify(on.results)); }
          } });''')

    def test_whole_numbers_see_what_rounding_hides(self):
        run_node_script(HEAD + r'''go(async () => { const bp = await run({ solveMode: "manual", targetN: 2, r0: 10, bounded: false }), two = gap => { const b = JSON.parse(JSON.stringify(bp)); b.finalUnits = b.finalUnits.slice(0, 2); b.finalUnits[0].coords = [0, 0]; b.finalUnits[1].coords = [20 - gap, 0]; b.metrics = null; return A.run(b, { ids: ["exact"] }); };
          assert.strictEqual((await two(0)).results[0].ok, true); assert.strictEqual((await two(1.9e-5)).results[0].ok, true, "less than a hair"); assert.strictEqual((await two(2.1e-5)).results[0].ok, false, "more than a hair"); A.choose({ hair: 0 }); assert.strictEqual((await two(0)).results[0].ok, true); assert.strictEqual((await two(2 ** -48)).results[0].ok, false, "the last digit counts"); });''')

    def test_points_check_the_share_a_ruler_does_not_look_at(self):
        run_node_script(HEAD + r'''go(async () => { const bp = await run({ solveMode: "fill", R: 130, r0: 14, stepDown: false }); bp.metrics.core.density += 0.05; const a = await A.run(bp, { ids: ["measured", "points"] }); assert.deepStrictEqual([a.state, a.results.map(r => r.ok)], ["open", [true, false]]); assert(/covered, and the run says/.test(a.results[1].found.join())); });''')

    def test_nobody_is_right_by_default(self):
        run_node_script(HEAD + r'''go(async () => { const v = (...oks) => A.verdict(oks.map(ok => ({ ok }))).state; assert.deepStrictEqual([v(true, true), v(true), v(true, null), v(false), v(false, false), v(true, false), v(false, true, true), v(null), v()], ["holds", "holds", "holds", "fails", "fails", "open", "open", "none", "none"]);
          for (const w of A.ways()) assert(w.says.length > 40 && w.shares.length > 5); const ok = { id: "x", apiVersion: 1, name: "X", says: "Says.", shares: "Nothing.", *look() { yield; return { ok: true, found: [], numbers: [] }; } }; for (const bad of [null, {}, Object.assign({}, ok, { id: "a b" }), Object.assign({}, ok, { apiVersion: 2 }), Object.assign({}, ok, { shares: "" }), Object.assign({}, ok, { look: 1 })]) assert.throws(() => A.add(bad), /needs id/); const undo = A.add(ok); assert.throws(() => A.add(ok), /already/); undo(); A.add(ok);
          A.add(Object.assign({}, ok, { id: "breaks", *look() { throw new Error("ouch"); } })); A.add(Object.assign({}, ok, { id: "mute", look: () => 7 })); const bp = await run({ solveMode: "fill", R: 90, r0: 14 }), a = await A.run(bp, { ids: ["x", "breaks", "mute", "gone"] }); assert.deepStrictEqual(a.results.map(r => r.ok), [true, null, null, null], "one that fails has no say"); assert(/ouch/.test(a.results[1].found[0]) && /not here/.test(a.results[3].found[0]));
          for (const broken of [null, {}, { finalUnits: [], geometry: { id: "x" }, config: {} }, Object.assign({}, bp, { container: { kind: "odd" }, winner: null })]) assert.strictEqual((await A.run(broken)).state, "none"); const w = A.run(bp, { ids: FOUR }); w.halt(); assert.strictEqual(await w, null); });''')

    def test_it_never_runs_a_formula_from_a_file(self):
        run_node_script(HEAD + r'''go(async () => { const bp = await run({ solveMode: "manual", targetN: 6, r0: 10, R: 90 }); bp.seedExpression.terms[0].source = "(globalThis.ran = 1, 20 * Math.sqrt(n))"; const parts = JSON.parse(JSON.stringify(bp)); const a = await A.run(parts, { ids: FOUR }); assert.strictEqual(globalThis.ran, undefined); assert.notStrictEqual(a.results[3].ok, true); });''')

    def test_the_example_in_the_guide_works(self):
        example = re.search(r"```javascript\n(FDIP\.registerAudit\(.*?)```", read("docs", "PLUGINS.md"), re.S).group(1)
        run_node_script(HEAD + "const FDIP = { registerAudit: w => A.add(w) };\n" + example + r'''
          go(async () => { const look = async s => (await A.run(await run(s), { ids: ["heaviest-side"] })).results[0], even = await look({ solveMode: "manual", targetN: 1, r0: 10, R: 100, mode: "rows" });
            assert.strictEqual(typeof even.ok, "boolean"); assert(even.numbers[0][1].endsWith("from the middle"), JSON.stringify(even)); assert(!/NaN/.test(JSON.stringify(even)));
            const all = A.ways().map(w => w.id); assert(all.includes("heaviest-side")); });''')

    def test_a_second_way_to_calculate(self):
        want = {"0.1 + 0.2": [True, "0.3"], "1 / 3": [True, "1/3"], "2^100": [True, "1267650600228229401496703205376"], "0.1 + 0.2 == 0.3": [False, "yes"], "12345678901234567 + 1": [None, ""], "-7 % 3": [True, "-1"], "floor(-2.5)": [True, "-3"], "2^-3": [True, "0.125"], "3 < 4 ? 5 : 6": [True, "5"], "1 / 0": [None, ""],
                "sqrt(2)": [True, "1.4142135623730950488016887242096980785696"], "exp(1)": [True, "2.7182818284590452353602874713526624977572"], "log(2)": [True, "0.6931471805599453094172321214581765680755"], "sin(1)": [True, "0.8414709848078965066525023216302989996225"], "cos(1)": [True, "0.5403023058681397174009366074429766037323"], "tan(1)": [True, "1.557407724654902230506974807458360173087"], "2 ^ 0.5 * sqrt(2)": [True, None], "atan2(1, 2)": [None, ""], "sin(100)": [True, "-0.5063656411097587936565576104597854320650"]}
        run_node_script(HEAD + "const want = " + json.dumps(want) + r''';
          for (const [t, [ok, exact]] of Object.entries(want)) { const p = K.parseExpr(t); assert(p.ok, t); const r = A.sum(p.tree, {}, K.compileExpr(p.tree)({})); assert.strictEqual(r.ok, ok, t + ": " + r.text); if (exact !== null) assert(r.exact.startsWith(exact.slice(0, 38)), t + ": " + r.exact); }
          const x = K.parseExpr("a * b"); assert.strictEqual(A.sum(x.tree, { a: 0.1, b: 3 }, 0.1 * 3).exact, "0.3"); assert.strictEqual(A.sum(x.tree, { a: 0.1, b: 3 }, 0.4).ok, false); assert.strictEqual(A.sum(x.tree, { a: 0.1 }, NaN).ok, null);
          let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, num = () => String(Math.round(rnd() * 400 - 100) / 10).replace(/^-(.*)$/, "(0 - $1)"), term = d => d ? ["(" + term(d - 1) + " " + ["+", "-", "*"][Math.floor(rnd() * 3)] + " " + term(d - 1) + ")", "sqrt(abs(" + term(d - 1) + "))", "sin(" + term(d - 1) + ")", "exp(sin(" + term(d - 1) + "))", "log(1 + abs(" + term(d - 1) + "))"][Math.floor(rnd() * 5)] : num(); let same = 0;
          for (let i = 0; i < 400; i++) { const t = term(3), p = K.parseExpr(t), v = K.compileExpr(p.tree)({}), r = A.sum(p.tree, {}, v); if (r.ok) same++; else assert(Math.abs(Number(r.exact) - v) < 1e-6, t + " " + v + " " + r.text); } assert(same > 390, "both come to the same for nearly all: " + same);''')

    def test_origins_and_reuse_cache(self):
        run_node_script(HEAD + r'''go(async () => {
          const bp = await run({ solveMode: "fill", R: 110, r0: 14 });
          const base = await A.run(bp, { ids: ["measured", "points"] });
          assert(base.results.every(r => r.from === "builtin"), JSON.stringify(base.results));
          assert(!/plugin/i.test(base.says), base.says);
          assert.strictEqual(base.plugins, undefined);
          const undo = A.add({ id: "ext1", apiVersion: 1, name: "Ext", says: "Checks.", shares: "Nothing.", *look() { yield; return { ok: true, found: [], numbers: [] }; } }, "grumpy");
          assert.strictEqual(A.originOf("ext1"), "plugin:grumpy");
          const withExt = await A.run(bp, { ids: ["measured", "ext1"] });
          assert.strictEqual(withExt.results[1].from, "plugin:grumpy");
          assert.deepStrictEqual(withExt.plugins, ["grumpy"]);
          assert(withExt.says.includes("Includes a way from a plugin (grumpy)."), withExt.says);
          undo();
          const r1 = await A.run(bp, { reuse: true }), r2 = await A.run(bp, { reuse: true });
          assert.strictEqual(r1, r2, "reuse: true returns cached answer for identical result hash");
          const noHash = JSON.parse(JSON.stringify(bp)); noHash.hashes.result = "";
          const n1 = await A.run(noHash, { reuse: true }), n2 = await A.run(noHash, { reuse: true });
          assert.notStrictEqual(n1, n2, "blueprints without hashes.result are never cached together");
        });''')


class AuditPageTest(test_saved.SavedPageTest):
    def lines(self):
        names = [f["name"] for f in self.folder.list()["files"] if f["name"].startswith("Audits/")]
        return [json.loads(x) for n in names for x in self.folder.read(n).decode().splitlines()]

    def sweep(self, **settings):
        self.page.goto(self.root + "/")
        self.page.wait_for_function("() => window.FDIP && FDIP.setSettings && document.querySelector('[data-opens=results]')")
        self.page.evaluate("s => FDIP.setSettings(s)", settings)
        self.page.click("#toggleRunBtn")
        self.page.wait_for_function("() => !running && FDIP.getLeader() && FDIP.getLeader().units.length")

    def test_a_result_is_audited_shown_and_written_down(self):
        page = self.page
        self.sweep(solveMode="fill", r0=16, R=110)
        page.wait_for_selector("[data-place='main.summary'] .audit [data-audit=holds]")
        self.assertIn("2 ways came to the same", page.inner_text("[data-place='main.summary'] .audit"))
        page.evaluate("FDIP.openResults()")
        page.wait_for_selector("[data-place='results.summary'] .audit [data-audit=holds]")
        self.assertEqual([x["state"] for x in self.lines()], ["holds"], "one audit, however many places show it")
        line = self.lines()[0]
        self.assertEqual(([w["id"] for w in line["ways"]], line["hair"]), (["measured", "points"], 2e-05))
        self.assertIn("circle of radius 110", line["what"])
        self.assertEqual(self.errors, [])

    def test_a_disagreement_a_third_way_and_a_reason(self):
        page = self.page
        self.sweep(solveMode="fill", r0=16, R=110)
        page.wait_for_selector(".audit [data-audit=holds]")
        page.evaluate("""startPlugin('grumpy', `FDIP.registerSkeleton({ meta: { name: 'grumpy', version: '1', api: 1, title: 'G', summary: 'S.', requires: ['registerAudit'] }, mount(api) { api.registerAudit({ id: 'grumpy', apiVersion: 1, name: '<b>Grumpy</b>', says: 'Says no.', shares: 'Nothing.', *look() { yield; return { ok: false, found: ['<img src=x onerror=window.ran=1>'], numbers: [] }; } }); } });`)""")
        page.click(".audit [data-audit]")
        page.uncheck("#way-points")
        page.check("#way-grumpy")
        page.click("#auditGo")
        page.wait_for_selector("#auditMore")
        text = page.inner_text("#auditWindow")
        self.assertIn("The layout is in question, and so are the ways", text)
        self.assertIn("Includes a way from a plugin (grumpy).", text)
        self.assertIn("<b>Grumpy</b>", text)
        self.assertIn("(from plugin: grumpy)", text)
        self.assertEqual(page.evaluate("window.ran || 0"), 0)
        page.click("#auditTake")
        self.assertEqual(page.evaluate("document.activeElement.id"), "auditWhy", "not without a reason")
        page.fill("#auditWhy", "I know why")
        page.click("#auditTake")
        page.click("#auditLog")
        page.wait_for_selector("#auditHistory:has-text('accepted by you: I know why')")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        self.assertIn("Accepted by you: I know why", page.inner_text("[data-place='main.summary'] .audit"))
        logged = self.lines()
        self.assertEqual([x["state"] for x in logged], ["holds", "open", "open"])
        self.assertEqual({w["id"]: w["from"] for w in logged[-1]["ways"]}, {"measured": "builtin", "grumpy": "plugin:grumpy"})
        page.evaluate("unloadPlugin('grumpy')")
        self.assertNotIn("grumpy", page.evaluate("FDIP.audit.ways().map(w => w.id)"))
        self.assertEqual(self.errors, [])

    def test_switched_off_it_says_so_everywhere(self):
        page = self.page
        page.goto(self.root + "/")
        page.evaluate("PLAYCED_AUDIT.choose({ on: false })")
        self.sweep(solveMode="fill", r0=16, R=110)
        page.wait_for_selector(".audit [data-audit=off]")
        self.assertIn("Not audited: audits are switched off.", page.inner_text("[data-place='main.summary'] .audit"))
        page.click(".audit [data-audit]")
        page.click("#auditSettings summary")
        self.assertIn("a wrong result can look like a right one", page.inner_text("#auditSettings"))
        page.check("#auditOn")
        page.keyboard.press("Escape")
        page.wait_for_selector(".audit [data-audit=holds]")
        page.goto(self.root + "/calculator")
        page.evaluate("PLAYCED_AUDIT.choose({ on: false })")
        page.fill("#line", "1 + 1")
        page.wait_for_selector("#second:has-text('Not audited')")
        self.assertEqual(self.errors, [])

    def test_an_opened_run_is_looked_at_at_once(self):
        page = self.page
        self.sweep(solveMode="fill", r0=16, R=110, stepDown=False)
        text = page.evaluate("() => { const b = JSON.parse(FDIP.kernel.exportBlueprint(FDIP.kernel.getLastBlueprint(), { includeEvents: false })); return JSON.stringify(b); }")
        page.reload()
        page.wait_for_function("() => window.FDIP && FDIP.openFile && document.querySelector('.border-maker')")
        page.evaluate("t => FDIP.openFile(new File([t], 'mine.json'))", text)
        page.wait_for_selector("[data-place='main.summary'] .audit [data-audit=holds]")
        self.assertEqual(self.errors, [])

    def test_the_other_tools(self):
        page = self.page
        page.goto(self.root + "/calculator")
        page.fill("#line", "0.1 + 0.2 == 0.3")
        page.wait_for_selector("#second.other:has-text('yes')")
        page.press("#line", "Enter")
        page.fill("#line", "sqrt(2)")
        page.wait_for_selector("#second.same:has-text('1.41421356237309504880')")
        for path in ("/space", "/box", "/fits"):
            page.goto(self.root + path)
            page.wait_for_timeout(700)
            page.click("#go")
            page.wait_for_selector(".audit [data-audit=holds]", timeout=60000)
            self.assertIn("2 ways", page.inner_text(".audit"), path)
        page.goto(self.root + "/engine")
        page.wait_for_function("() => window.FDIP && FDIP.ready && FDIP.engine.motor.state().rests", timeout=60000)
        page.click("#engineAuditGo")
        page.wait_for_selector("#engineAudit:has-text('The counter wheel came to the same result')", timeout=60000)
        said = [x["what"][:12] for x in self.lines()]
        self.assertEqual((said[0], said[-1][:6], len(said)), ("0.1 + 0.2 ==", "Cards:", 5))
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_saved.SavedPageTest) if n.startswith("test_") and n not in AuditPageTest.__dict__]:
    setattr(AuditPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
