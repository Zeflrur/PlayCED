# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Textbook (contract 48): every answer is right, every figure agrees with the engine, every "Show me" finds its place, every link leads somewhere."""
import json
import os
import re
import unittest

from tests import test_news
from tests._kernel_test_util import ROOT, enter, has_node, run_node_script
from tests.test_shapes import module


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


BOOK = json.loads(read("data", "textbook.json"))
CHAPTERS = {c["id"]: c for c in BOOK["chapters"]}


def blocks(kind):
    return [(c["id"], b) for c in BOOK["chapters"] for b in c["body"] if isinstance(b, dict) and kind in b]


class TextbookDataTest(unittest.TestCase):
    def test_every_link_leads_somewhere(self):
        home, examples = json.loads(read("faces", "home.json")), {x["id"]: x for x in json.loads(read("data", "projects.json"))["examples"]}
        sides = {s for r in home["rooms"] for s in [r["id"]] + [m["id"] for m in r.get("modes", [])]} | {p["id"] for p in home["pages"]}
        self.assertEqual(len(CHAPTERS), len(BOOK["chapters"]))
        self.assertLessEqual({c["part"] for c in BOOK["chapters"]}, {p["id"] for p in BOOK["parts"]})
        for where, b in blocks("next"):
            for x in b["next"]:
                self.assertIn(x, CHAPTERS, where)
        for where, b in blocks("open"):
            with self.subTest(where, label=b["label"]):
                x = b["open"]
                self.assertIn(x["side"], sides)
                if "example" in x:
                    self.assertEqual(examples[x["example"]]["side"], x["side"])
        for where, b in blocks("steps"):
            for s in b["steps"]:
                self.assertIn(s.get("show", {"side": "home"})["side"], sides | {"home"}, where)
        words = [w["word"].lower() for w in BOOK["words"]]
        self.assertEqual(words, sorted(words))
        self.assertLessEqual({w["see"] for w in BOOK["words"] if "see" in w}, set(CHAPTERS))
        known = read("SOURCES.md")
        for c in BOOK["chapters"]:
            for s in c.get("sources", []):
                self.assertIn(s["url"], known, c["id"])
            for b in c["body"]:
                self.assertTrue(isinstance(b, str) or len({"figure", "steps", "open", "ask", "next"} & set(b)) == 1, c["id"])

    @unittest.skipUnless(has_node(), "Node.js not installed")
    def test_every_answer_is_right(self):
        run_node_script(module("fdip_blocks.js", "BLOCKS") + module("fdip_calc.js", "CALC") + r"""
          const C = PLAYCED_CALC(K, PLAYCED_BLOCKS(K)); assert(PAYLOAD.length > 12); for (const [where, b] of PAYLOAD) { const r = C.read(b.how, {}); assert(r.ok && !r.asks.length, where + ": " + b.how); const v = C.value(r.tree, {}); assert(Math.abs(v - b.answer) <= (b.within || 1e-9), where + ": " + b.how + " is " + v + ", not " + b.answer); assert(b.why.length > 10); }""", blocks("ask"))

    @unittest.skipUnless(has_node(), "Node.js not installed")
    def test_the_figures_agree_with_the_engine(self):
        run_node_script(module("fdip_limits.js", "LIMITS") + module("fdip_figures.js", "FIGURES") + r"""
          (async () => {
          const F = PLAYCED_FIGURES, L = PLAYCED_LIMITS(K, PAYLOAD.best), at = (id, v) => { const f = F.get(id), all = {}; f.inputs.forEach(d => { all[d.key] = v[d.key] === undefined ? d.start : v[d.key]; }); return Object.assign(f.work(all), { says: f.says(all, f.work(all)) }); };
          for (const id of PAYLOAD.used) assert(F.get(id), id); for (const f of F.list) { assert(PAYLOAD.used.includes(f.id), f.id + " is shown somewhere"); for (const d of f.inputs) for (let x = d.min; x <= d.max + 1e-9; x += (d.max - d.min) / 50) { const r = at(f.id, { [d.key]: +x.toFixed(6) }); assert(!/NaN|undefined|Infinity/.test(r.says), f.id + " " + x + ": " + r.says); } }
          assert(Math.abs(at("rows", { lean: 50 }).covered / 100 - L.PLANE.equal) < 1e-12); assert(Math.abs(at("rows", {}).covered - 25 * Math.PI) < 1e-9);
          // The rows of a figure lie inside, apart, and the engine's rows are never worse.
          for (const [w, h, d] of [[300, 200, 25], [300, 200, 25.3], [300, 200, 41], [900, 270, 72], [7.3, 7.3, 1]]) { const r = F.rows(w, h, d); assert.strictEqual(r.at.length, r.count); r.at.forEach(([x, y], i) => { assert(x > d / 2 - 1e-6 && x < w - d / 2 + 1e-6 && y > d / 2 - 1e-6 && y < h - d / 2 + 1e-6); for (let j = 0; j < i; j++) assert(Math.hypot(x - r.at[j][0], y - r.at[j][1]) > d - 1e-6); });
            assert(r.count <= L.mostIn({ corners: [[0, 0], [w, 0], [w, h], [0, h]] }, d / 2, d)); const s = K.cleanSettings({ length: "none", shape: "rectangle", width: w, height: h, r0: d / 2, mode: "rows", solveMode: "fill", attempts: 6, stepDown: false, forces: [] }); s.forces = []; const out = await K.runPipeline(K.requestFrom(s)).result; assert(out.blueprint.finalUnits.length >= r.count, w + " " + h + " " + d + ": " + out.blueprint.finalUnits.length + " against " + r.count); }
          assert.deepStrictEqual([at("jump", { d: 25 }).count, at("jump", { d: 25 }).next], [104, 91]);
          for (let n = 3; n <= 12; n++) { const r = at("ring", { n }); assert(r.best > PAYLOAD.best.ratio[n - 1] - 1e-9); if (n < 10) assert(Math.abs(r.best - PAYLOAD.best.ratio[n - 1]) < 1e-3 || n === 10, "up to nine one of the two is the best: " + n); }
          const g = at("gap", { gap: 0.2 }); assert.deepStrictEqual([g.count, g.plain, g.part], [9, 10, 29.82]); assert.strictEqual(at("gap", { gap: 0.2, part: 29.8 }).count, 10);
          assert.strictEqual(at("turn", { a: 144 }).rays, 5); assert.strictEqual(at("turn", { a: 137.5 }).rays, 0); assert.match(at("turn", { a: 137.5 }).says, /golden/); assert.deepStrictEqual([at("layers", { h: 5.1 }).straight, at("layers", { h: 5.1 }).nested], [5, 6]);
          for (const [w, h] of [[60, 30], [15, 15], [148, 100]]) { const r = at("guess", { w, h }); assert(Math.max(r.lying, r.standing) <= r.never); }
          })().catch(e => { console.error(e); process.exit(1); });""", {"best": json.loads(read("data", "circles_in_circle.json")), "used": [b["figure"] for _, b in blocks("figure")]})


class TextbookPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_reading(self):
        page = self.page
        page.goto(self.root + "/textbook")
        self.assertEqual(page.inner_text("article h2"), BOOK["chapters"][0]["name"])
        for c in BOOK["chapters"]:
            page.click("[data-chapter=%s]" % c["id"])
            self.assertEqual(page.inner_text("article h2"), c["name"])
            self.assertEqual(page.locator("article > *").count(), 3 + len(c["body"]) + ("sources" in c))
            self.assertNotIn("**", page.inner_text("article"))
            page.wait_for_function("() => [...document.querySelectorAll('article canvas')].every(c => c.width !== 300 || c.clientWidth === 300)")     # drawn with the next picture of the page
            for cvs in page.locator("article canvas").all():
                self.assertGreater(cvs.evaluate("c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = new Set(); for (let i = 0; i < d.length; i += 4) s.add(d[i] + ',' + d[i + 1]); return s.size; }"), 3, c["id"])
        page.click("[data-chapter=practice]")
        page.locator(".ask input").first.fill("900 / 72")
        page.locator(".ask input").first.press("Enter")
        self.assertIn("only whole ones count", page.locator(".ask .told").first.inner_text())
        page.click("[data-chapter=jump]")
        page.locator(".figure input").evaluate("e => { e.value = 25.3; e.dispatchEvent(new Event('input')); }")
        self.assertIn("91 discs of 25.3 mm", page.inner_text(".figure .says"))
        page.fill(".ask input", "12")
        page.click(".ask button:has-text('Check')")
        self.assertEqual(page.inner_text(".ask .told"), "Not yet. You are close.")
        page.fill(".ask input", "104 - 91")
        page.press(".ask input", "Enter")
        self.assertIn("Right.", page.inner_text(".ask .told"))
        page.fill("#find", "golden")
        self.assertEqual(page.locator("#list button").all_inner_texts()[0].split("\n")[-1], "One rule places them all")
        page.fill("#find", "xyzzy")
        self.assertTrue(page.is_visible("#none"))
        page.fill("#find", "")
        page.click("[data-chapter=words]")
        self.assertEqual(page.locator("dt").count(), len(BOOK["words"]))
        page.locator("dd:has(button)").nth([w["word"] for w in BOOK["words"] if "see" in w].index("Best known")).locator("button").first.click()
        self.assertEqual(page.inner_text("article h2"), "Proven, best known, found")
        page.reload()
        self.assertEqual((page.inner_text("article h2"), page.locator("#list i[aria-label=read]").count()), ("Proven, best known, found", len(CHAPTERS) + 1), "you go on where you were")
        page.goto(self.root + "/textbook#chapter=cut")
        self.assertEqual(page.inner_text("article h2"), "The cut takes its share")
        page.set_viewport_size({"width": 390, "height": 800})
        page.wait_for_timeout(200)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertFalse(page.is_visible("#find"), "the contents fold up when it is narrow")
        self.assertEqual(self.errors, [])

    def test_show_me_finds_every_place(self):
        """Each walk is done in order, beside the book. A control that was renamed or removed fails here."""
        page = self.page
        page.set_viewport_size({"width": 1400, "height": 860})
        page.goto(self.root + "/home")
        enter(page, "textbook")
        book = page.frame_locator('[data-pane="textbook"] iframe')
        for c in BOOK["chapters"]:
            if not any(isinstance(b, dict) and any("show" in s for s in b.get("steps", [])) for b in c["body"]):
                continue
            book.locator("article h2").wait_for(timeout=30000)
            page.evaluate("id => document.querySelector('[data-pane=textbook] iframe').contentWindow.FDIP.chapter(id)", c["id"])
            for b in c["body"]:
                if isinstance(b, dict) and "open" in b:
                    book.locator(".open button", has_text=b["label"]).click()
                    page.wait_for_function("() => document.querySelectorAll('[data-pane]').length === 2", timeout=30000)
                    page.wait_for_timeout(1500)
                    if b["open"]["side"] == "box":
                        page.wait_for_function("() => { const d = document.querySelector('[data-pane=placer] iframe:not(.asleep)').contentDocument; return !d.getElementById('go').classList.contains('busy') && d.getElementById('verdict').textContent.includes('No overlaps'); }", timeout=60000)
                for i, s in enumerate(b["steps"] if isinstance(b, dict) and "steps" in b else []):
                    if "show" not in s:
                        continue
                    with self.subTest(c["id"], step=s["do"][:50]):
                        if s["show"]["at"] == "#metricsBanner":
                            page.evaluate("() => { const w = document.querySelector('[data-pane=placer] iframe:not(.asleep)').contentWindow; w.document.getElementById('solveModeSelect').value = 'fill'; w.document.getElementById('solveModeSelect').dispatchEvent(new w.Event('change', { bubbles: true })); w.document.getElementById('toggleRunBtn').click(); }")
                            page.wait_for_function("() => { const w = document.querySelector('[data-pane=placer] iframe:not(.asleep)').contentWindow; return !w.eval('running') && w.eval('history_.length && history_[0].packed'); }", timeout=120000)
                            self.assertEqual(page.evaluate("() => document.querySelector('[data-pane=placer] iframe:not(.asleep)').contentWindow.FDIP.kernel.getLastBlueprint().finalUnits.length"), 104, "what the book says")
                        page.evaluate("() => { document.querySelectorAll('iframe').forEach(f => { try { f.contentDocument.querySelectorAll('[data-pointed]').forEach(e => { delete e.dataset.pointed; }); } catch (e) {} }); document.querySelectorAll('[data-pointed]').forEach(e => { delete e.dataset.pointed; }); }")
                        book.locator("ol.walk li", has_text=re.sub(r"\*", "", s["do"])[:40]).get_by_role("button").click()
                        page.wait_for_function("at => [document, ...[...document.querySelectorAll('iframe:not(.asleep)')].map(f => f.contentDocument)].some(d => { const e = d && d.querySelector('[data-pointed]'); return e && e === d.querySelector(at) && e.getClientRects().length; })", arg=s["show"]["at"], timeout=30000)
                        self.assertEqual(book.locator("#say").inner_text(), "")
                        self.assertEqual(page.locator('[data-pane="textbook"]').count(), 1, "the book stays")
        self.assertEqual(self.errors, [])

    def test_a_new_circle_comes_once(self):
        page = self.page
        page.goto(self.root + "/home")
        old = {"doors": ["placer", "calculator", "studio", "playground", "classroom", "plugins"], "start": "last"}
        page.evaluate("k => localStorage.setItem('playced_home_v1', JSON.stringify(k))", old)
        page.reload()
        page.wait_for_selector('.petal[data-room="textbook"]')
        self.assertEqual(page.locator('.petal[data-room="plugins"]').count(), 1)
        page.click('.petal[data-room="textbook"]', button="right")
        page.click("#playcedMenu button[aria-label^='Take its circle away']")
        page.reload()
        page.wait_for_selector('.petal[data-room="placer"]')
        self.assertEqual(page.locator('.petal[data-room="textbook"]').count(), 0, "taken away is taken away")
        self.assertEqual(self.errors, [])
