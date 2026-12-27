# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What lies at hand in the basket (contract 55): notes that belong to what is open, your projects, and a search through all of it."""
import json
import unittest

from tests import test_news
from tests._kernel_test_util import enter, has_node, run_node_script
from tests.test_shapes import module


@unittest.skipUnless(has_node(), "Node.js not installed")
class HandyTest(unittest.TestCase):
    def test_notes_are_checked_and_find_their_place(self):
        run_node_script("const store = {}; global.localStorage = { getItem: k => k in store ? store[k] : null, setItem: (k, v) => { store[k] = v; } };" + module("fdip_handy.js", "HANDY") + r"""
          const H = PLAYCED_HANDY; for (const bad of [null, 1, {}, { text: "  " }, { text: 5 }]) assert.strictEqual(H.save(bad), null); assert.deepStrictEqual(H.list(), []);
          const a = H.save({ text: " One ", side: "bodies", project: { id: "abcd1", name: "Rocket" }, more: 1 }), b = H.save({ text: "Two", side: "bodies" }), c = H.save({ text: "x".repeat(50000), side: "<b>", id: "../x" }); assert.strictEqual(a.text, "One"); assert(!("more" in a)); assert.deepStrictEqual([c.text.length, c.side], [20000, ""]); assert.deepStrictEqual(H.list().map(n => n.id), [c.id, b.id, a.id]);
          const at = (side, id, name) => ({ side, project: { id: id || "", name: name || "" } }), here = o => H.list().filter(n => H.fits(n, o)).map(n => n.text.slice(0, 3)); assert.deepStrictEqual(here(at("bodies", "abcd1", "Another name")), ["Two", "One"], "a project keeps its notes when it is renamed"); assert.deepStrictEqual(here(at("bodies")), ["Two"]); assert.deepStrictEqual(here(at("box")), []); assert.deepStrictEqual(here(null), []);
          assert(H.holds("chim sam", "Ask Sam about the CHIMNEY") && !H.holds("sam roof", "Ask Sam")); H.save(Object.assign({}, a, { text: "Changed" })); assert.strictEqual(H.list().length, 3); assert.strictEqual(H.list()[0].text, "Changed"); H.drop(b.id); assert.strictEqual(H.list().length, 2); assert(H.asText(H.list(), s => s).includes("Rocket\nChanged"));
          for (const spoiled of ["{", "null", "5", '[1, {"text": 3}, {"text": "good"}]']) { store.playced_notes_v1 = spoiled; assert.deepStrictEqual(H.list().map(n => n.text), spoiled.includes("good") ? ["good"] : []); }""")


class HandyPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_a_note_goes_with_the_project_and_comes_back_with_it(self):
        page = self.page
        page.goto(self.root + "/home")
        enter(page, "bodies")
        room = page.frame_locator('[data-pane="studio"] iframe:not(.asleep)')
        ready = "() => { const w = document.querySelector('[data-pane=studio] iframe:not(.asleep)').contentWindow; return w.FDIP && w.FDIP.ready && w.FDIP.body.motor.state().rests; }"
        page.wait_for_function(ready, timeout=60000)
        page.click('[data-pane="studio"] .keepIt')
        page.fill('[data-pane="studio"] .project input', "Mug for Sam")
        page.keyboard.press("Enter")
        room.locator("#noteIt").click()
        self.assertIn("Noted", page.inner_text("#say"))
        page.click("#sayGo")
        self.assertIn("For Bodies: Mug for Sam", page.inner_text("#basket"))
        self.assertIn("cm\u00b3, 3 parts", page.inner_text("#basket"))
        page.fill("#noteText", "Ask Sam about the handle <b>")
        page.click("#noteKeep")
        self.assertIn("Kept with Bodies: Mug for Sam", page.inner_text("#say"))
        self.assertEqual(page.locator(".note:not(.new)").count(), 2)
        self.assertEqual(page.locator("#basket .note b").count(), 0, "text stays text")
        # Written half and left: nothing is lost while the basket is drawn anew.
        page.fill("#noteText", "Half a")
        page.evaluate("PLAYCED_HOME.keep({ kind: 'fdip.thing', schemaVersion: 1, what: 'unit', name: 'Coin', settings: { r0: 9 } })")
        self.assertEqual(page.input_value("#noteText"), "Half a")
        page.fill("#noteText", "")
        # Another tool: the notes are among the others, and lead back.
        page.click("#dock")
        page.wait_for_timeout(600)
        enter(page, "calculator")
        page.wait_for_timeout(300)
        self.assertIn("Other notes", page.inner_text("#basket"))
        page.locator('[data-pane="studio"] header button', has_text="Close").click()
        page.fill("#handyFind", "sam handle")
        self.assertEqual(page.locator(".note:not(.new)").count(), 1)
        self.assertEqual(page.evaluate("document.activeElement.id"), "handyFind", "one can go on typing")
        page.locator(".note:not(.new) .acts button", has_text="Open").click()
        page.wait_for_function("() => { const f = document.querySelector('[data-pane=studio] iframe:not(.asleep)'); return f && f.contentWindow.FDIP && f.contentWindow.FDIP.ready; }", timeout=30000)
        page.fill("#handyFind", "")
        page.wait_for_function("document.getElementById('basket').innerText.includes('For Bodies: Mug for Sam')", timeout=30000)
        # Change it, take it away, take it back.
        page.locator(".note:not(.new) p").first.click()
        page.locator(".note:not(.new) textarea").fill("The handle is fine")
        page.locator(".note .acts button", has_text="Done").click()
        self.assertIn("The handle is fine", page.inner_text("#basket"))
        page.locator(".note:not(.new) p").first.click()
        page.locator(".note .acts button", has_text="Remove").click()
        self.assertNotIn("The handle is fine", page.inner_text("#basket"))
        page.click("#sayGo")
        self.assertIn("The handle is fine", page.inner_text("#basket"))
        with page.expect_download() as saved:
            page.click("#notesSave")
        self.assertIn("Mug for Sam", saved.value.path().read_text(encoding="utf-8"))
        self.assertEqual(self.errors, [])

    def test_it_speaks_up_once_when_there_is_a_note(self):
        page = self.page
        page.goto(self.root + "/home")
        page.evaluate("PLAYCED_HANDY.save({ text: 'Bring the ruler', side: 'calculate' })")
        enter(page, "calculator")
        page.wait_for_function("document.getElementById('say').textContent.includes('You have a note for this')")
        self.assertTrue(page.evaluate("document.getElementById('bag').classList.contains('has')"))
        page.click("#sayGo")
        self.assertIn("Bring the ruler", page.inner_text("#basket"))
        self.assertIn("A4 sheet", page.inner_text("#basket"), "and what was in the basket before is still there")
        place = page.locator(".thing", has_text="Label").bounding_box()
        self.assertLess(place["y"] + place["height"], 800, "the things you carry stay in sight, also with a note above them")
        page.fill("#handyFind", "round")
        self.assertEqual(page.locator(".thing").count(), 2, "the search looks at the things too: a round tray, and rounded corners")
        page.fill("#handyFind", "nothing like this")
        self.assertIn("Nothing has these words", page.inner_text("#basket"))
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
