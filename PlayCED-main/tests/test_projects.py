# SPDX-License-Identifier: AGPL-3.0-or-later
"""Projects (contract 45): every example opens in its tool and gives an answer, your own are kept, and nothing that was open gets lost."""
import json
import os
import re
import unittest

from tests import test_news
from tests._kernel_test_util import ROOT, enter, has_node, run_node_script, side
from tests.test_shapes import module


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


GIVEN = json.loads(read("data", "projects.json"))


@unittest.skipUnless(has_node(), "Node.js not installed")
class ProjectDataTest(unittest.TestCase):
    def test_what_is_given_is_sound(self):
        home = json.loads(read("faces", "home.json"))
        sides = {s for r in home["rooms"] for s in [r["id"]] + r.get("also", []) + [m["id"] for m in r.get("modes", [])]}
        flat = dict(re.findall(r'registerExample\(\{ id: "(\w+)", apiVersion: 1, name: "([^"]+)"', read("plugins", "examples.js")))
        self.assertEqual(len({x["id"] for x in GIVEN["examples"]}), len(GIVEN["examples"]))
        for x in GIVEN["new"] + GIVEN["examples"]:
            with self.subTest(x["name"]):
                if x.get("planned"):
                    self.assertNotIn("question", x)
                    self.assertRegex(x["says"], r"roadmap K\d")
                    continue
                self.assertIn(x["side"], sides)
                if x["side"] == "flat" and "id" in x:
                    self.assertEqual(flat[x["example"]], x["name"], "the same name as on the main screen")
        self.assertEqual({x["example"] for x in GIVEN["examples"] if x.get("example")}, set(flat), "no example of the main screen is missing here")
        body = module("fdip_shapes.js", "SHAPES") + module("fdip_box.js", "BOX") + module("fdip_space.js", "SPACE") + module("fdip_sheet.js", "SHEET") + "".join(module("fdip_%s.js" % n, n.upper()) for n in ("wheel", "steps", "solid", "air", "lanes", "scene")) + r"""
          const H = PLAYCED_SHAPES(K); H.register(); const T = { box: PLAYCED_BOX(K, H), space: PLAYCED_SPACE(K) };
          for (const x of PAYLOAD) { if (T[x.side]) { const q = T[x.side].clean(x.question); assert.deepStrictEqual(T[x.side].lacking(q), [], x.name); for (const k of Object.keys(x.question)) if (typeof x.question[k] !== "object") assert.strictEqual(q[k], x.question[k], x.name + ": " + k + " is taken as it stands"); }
            else if (x.side === "bodies") { const b = PLAYCED_SOLID.clean(x.question.body); assert(b, x.name); x.question.body.parts.forEach((p, i) => Object.keys(p).forEach(k => { if (k !== "corners") assert.deepStrictEqual(b.parts[i][k], p[k], x.name + ": " + k); })); Object.keys(x.question.cards).forEach(id => assert(PLAYCED_SCENE.CARDS.some(c => c.id === id && x.question.cards[id].degree <= c.degrees.length), id)); }
            else { const r = PLAYCED_SHEET.report(x.question, 0.1); assert(r.ok, x.name); } }"""
        run_node_script(body, [x for x in GIVEN["examples"] if x.get("question")])

    def test_only_a_project_is_read(self):
        run_node_script("const store = {}, localStorage = { getItem: k => store[k] === undefined ? null : store[k], setItem: (k, v) => { store[k] = v; } };" + module("fdip_projects.js", "PROJECTS").replace('"@@PROJECTS@@"', json.dumps(GIVEN)) + r"""
          const P = PLAYCED_PROJECTS, good = { kind: "playced.project", schemaVersion: 1, name: " My  box ", side: "box", question: { a: 1 } }, but = o => P.read(Object.assign({}, good, o)); assert.strictEqual(but({}).name, "My box"); assert.deepStrictEqual(Object.keys(but({ extra: 1 })).sort(), ["at", "id", "kind", "name", "question", "schemaVersion", "side"]);
          for (const o of [{ kind: "x" }, { schemaVersion: 2 }, { side: "../x" }, { side: 5 }, { question: null }, { question: [] }, { question: { a: "x".repeat(400001) } }]) assert.strictEqual(but(o), null); for (const s of ["", "{", "null", "[]", 5, null]) assert.strictEqual(P.read(s), null);
          const a = P.save(good), b = P.save(Object.assign({}, good, { name: "Two" })); assert.notStrictEqual(a.id, b.id); assert.deepStrictEqual(P.list().map(x => x.name), ["Two", "My box"]); P.save(Object.assign({}, a, { question: { a: 2 } })); assert.deepStrictEqual(P.list().map(x => [x.name, x.question.a]), [["My box", 2], ["Two", 1]], "the same one, and first"); P.drop(a.id); assert.strictEqual(P.list().length, 1); assert.strictEqual(P.get(a.id), null);""")


class ProjectPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def mode(self, name):
        self.page.wait_for_function("n => document.querySelector('[data-pane=\"placer\"]').dataset.mode === n", arg=name, timeout=30000)

    def test_every_example_opens_and_gives_an_answer(self):
        page = self.page
        page.goto(self.root + "/home")
        page.click('.petal[data-room="placer"]')
        inside = page.frame_locator('[data-pane="placer"] iframe:not(.asleep)')
        for x in GIVEN["examples"]:
            if x.get("planned"):
                continue
            with self.subTest(x["name"]):
                if page.locator('[data-pane="placer"]').get_attribute("data-mode") != "projects":
                    page.click('[data-pane="placer"] [data-mode=projects]')
                card = inside.locator("#example-" + x["id"])
                card.evaluate("e => e.scrollIntoView({ block: 'center' })")      # away from the words at the bottom, which have a button of their own
                card.click()
                if x["side"] == "sheet":
                    sheet = page.frame_locator('[data-pane="calculator"] iframe:not(.asleep)')
                    sheet.locator("#name:text-is('%s')" % x["name"]).wait_for(timeout=30000)
                    self.assertRegex(sheet.locator("#headline").inner_text(), r"= ")
                    continue
                if x["side"] == "bodies":
                    page.wait_for_function("n => { const p = document.querySelector('[data-pane=studio]'), f = p && p.querySelector('iframe:not(.asleep)'), w = f && f.contentWindow.FDIP; return p && p.querySelector('.project').textContent === n && w && w.ready && w.body.motor.state().rests && w.body.motor.state().cards.every(c => ['done', 'off'].includes(c.state)); }", arg=x["name"], timeout=90000)
                    page.locator('[data-pane="studio"] header button', has_text="Close").click()
                    continue
                self.mode(x["side"])
                page.wait_for_function("n => document.querySelector('.project').textContent.endsWith(n)", arg=": " + x["name"], timeout=30000)
                if x["side"] == "flat":
                    inside.locator("#exampleBar:visible").wait_for(timeout=30000)
                    page.wait_for_function("() => { const w = document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentWindow; return !w.eval('running') && w.eval('history_.length && history_[0].packed'); }", timeout=120000)
                else:
                    page.wait_for_function("() => { const d = document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentDocument; return !d.getElementById('go').classList.contains('busy') && d.getElementById('verdict').textContent.includes('No overlaps'); }", timeout=60000)
        self.assertEqual(self.errors, [])

    def test_keeping_going_on_and_going_back(self):
        page = self.page
        page.goto(self.root + "/home")
        page.click('.petal[data-room="placer"]')
        inside = page.frame_locator('[data-pane="placer"] iframe:not(.asleep)')
        self.assertTrue(inside.locator("#goOn").is_hidden(), "nothing was open yet")
        inside.locator("#example-gift-box").click()
        inside.locator("#headline:has-text('holds all 6')").wait_for(timeout=60000)
        inside.locator("[data-item='0'] summary").click()
        inside.locator("#s-0-amount").fill("4")
        page.click(".keepIt")
        page.fill(".project input", "Birthday")
        page.keyboard.press("Enter")
        self.assertEqual((page.inner_text(".project"), page.inner_text(".keepIt")), ("Packing box: Birthday", "Keep changes"))
        inside.locator("#s-0-amount").fill("5")
        page.click(".keepIt")
        # A new one takes its place, and one press brings the other back.
        page.click('[data-pane="placer"] [data-mode=projects]')
        self.assertEqual(inside.locator("[data-go=box]").inner_text().split("\n")[-1].strip(), "Birthday")
        inside.locator("#new-box").click()
        inside.locator("#headline:has-text('Say what goes in')").wait_for(timeout=30000)
        self.assertEqual(inside.locator(".thing").count(), 0)
        page.click("#sayGo")
        page.wait_for_function("() => document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentDocument.querySelectorAll('.thing').length === 3")
        self.assertEqual(page.inner_text(".project"), "Packing box: Birthday")
        # It is there after a reload, as a file, and again after it was removed.
        page.reload()
        inside.locator("#things").wait_for(timeout=30000)
        self.assertEqual(page.inner_text(".project"), "Packing box: Birthday")
        page.click('[data-pane="placer"] [data-mode=projects]')
        with page.expect_download() as got:
            inside.locator("[data-project] button:text-is('Save')").click()
        text = got.value.path().read_text(encoding="utf-8")
        self.assertEqual((got.value.suggested_filename, json.loads(text)["question"]["items"][0]["amount"]), ("birthday.playced-project.json", 5))
        inside.locator("[data-project] button:text-is('Remove')").click()
        self.assertEqual(inside.locator("[data-project]").count(), 0)
        inside.locator("#say button").click()
        self.assertEqual(inside.locator("[data-project]").count(), 1)
        inside.locator("#new-space").click()
        self.mode("space")
        page.set_input_files("#bring", files=[{"name": "b.json", "mimeType": "application/json", "buffer": text.encode()}])
        self.mode("box")
        inside.locator("#headline:has-text('holds all 8')").wait_for(timeout=60000)
        self.assertEqual(self.errors, [])

    def test_another_kind_of_unit_goes_on_in_the_packing_box(self):
        page = self.page
        page.goto(self.root + "/home")
        enter(page, "placer")
        inside = page.frame_locator('[data-pane="placer"] iframe:not(.asleep)')
        inside.locator("#fdipSidebarToggleHandle").wait_for(state="attached", timeout=30000)
        page.wait_for_timeout(500)
        page.evaluate("() => document.querySelector('[data-pane=\"placer\"] iframe').contentWindow.FDIP.setSettings({ length: 'mm', shape: 'rectangle', width: 250, height: 180, r0: 15 })")
        inside.locator("#anotherBtn").click()
        self.mode("box")
        page.wait_for_function("() => document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentDocument.querySelectorAll('.thing').length === 1")
        self.assertEqual((inside.locator("#s-width").input_value(), inside.locator("#s-depth").input_value(), inside.locator("#s-0-w").input_value()), ("250", "180", "30"))
        side(page, "flat")
        self.assertEqual(page.evaluate("() => document.querySelector('[data-pane=\"placer\"] iframe:not(.asleep)').contentWindow.FDIP.getSettings().width"), 250, "the flat question is as it was")
        self.assertEqual(self.errors, [])

    def test_alone_in_a_window_it_goes_home_with_the_choice(self):
        page = self.page
        page.goto(self.root + "/projects")
        page.click("#example-oranges")
        page.frame_locator('[data-pane="placer"] iframe:not(.asleep)').locator("#headline:has-text('balls fit')").wait_for(timeout=60000)
        self.assertEqual(page.inner_text(".project"), "Space: Oranges in a crate")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
