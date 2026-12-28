# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The menu of a right-click: it offers what belongs to the spot, works from the keyboard, and leaves the browser's own where that is better."""
import unittest

from tests import test_faces, test_run_history

ENTRIES = "() => Array.from(document.querySelectorAll('#playcedMenu [role^=menuitem]')).map(b => b.getAttribute('aria-label') + (b.disabled ? ' (off)' : ''))"


class MenuPageTest(test_run_history.HistoryPageTest):
    def menu(self, where, **options):
        self.page.click(where, button="right", **options)
        return self.page.evaluate(ENTRIES)

    def pick(self, label):
        self.page.click("#playcedMenu button[aria-label='%s']" % label)
        self.assertEqual(self.page.locator("#playcedMenu").count(), 0, "a choice closes it")

    def test_the_main_screen_and_its_settings(self):
        page = self.page
        self.assertEqual(self.menu(".attempt-canvas"), ["Start Sweep", "Draw the container", "Keep areas free", "Draw a unit", "Open another tool"])
        page.mouse.click(5, 5)
        self.assertEqual(page.locator("#playcedMenu").count(), 0, "a click beside it closes it and does nothing else")
        self.assertEqual(self.menu("#targetNNum"), [], "a text box keeps the browser's own menu")
        self.assertEqual(page.evaluate("() => { const go = (e, o) => !e.dispatchEvent(new MouseEvent('contextmenu', Object.assign({ bubbles: true, cancelable: true, clientX: 600, clientY: 300 }, o))); const c = document.querySelector('.attempt-canvas'), a = [go(c, { shiftKey: true }), go(document.getElementById('fdipAboutLink')), go(c)]; PLAYCED_MENU.close(); return a; }"), [False, False, True], "Shift, and a link, bring the browser's own")
        page.evaluate(test_run_history.SET, ["targetNNum", 12])
        self.assertEqual(self.menu("label[for=targetNNum]"), ["Usual value (55)", "Try several values", "What is \"Unit\"?"], "what it means comes last, contract 61")
        self.pick("Usual value (55)")
        self.assertEqual(page.input_value("#targetNNum"), "55")
        self.assertEqual(self.menu("#outerRSlider"), ["Usual value (160) (off)", "Try several values"])
        self.pick("Try several values")
        self.assertTrue(page.locator("#setModal.open").is_visible())
        self.assertEqual(page.input_value("#setPick1"), "R")
        page.keyboard.press("Escape")
        self.go(targetNNum=9, maxAttemptsNum=1)
        found = self.menu(".attempt-canvas")
        for label in ("See the results", "Watch it being placed", "Save this picture", "Save run", "Clear sweep results"):
            self.assertIn(label, found)
        with page.expect_download() as got:
            self.pick("Save this picture")
        self.assertEqual(got.value.suggested_filename, "playced-layout.png")
        self.menu(".attempt-canvas")
        self.pick("See the results")
        self.assertIn("Save this picture", self.menu("#resultPicture"))
        page.keyboard.press("Escape")
        self.assertTrue(page.locator("#resultsWindow").is_visible(), "Esc closes the menu, not the window under it")
        page.keyboard.press("Escape")
        page.click("#openLogBtn")
        self.assertEqual(self.menu("#historyList [data-run]", position={"x": 220, "y": 8}), ["Give it a star", "Show", "Use settings", "Run it again", "Save to a file", "Take away"])
        self.pick("Give it a star")
        page.wait_for_function("history_[0].star")
        self.assertEqual(self.errors, [])

    def test_the_drawing_window_and_the_keyboard(self):
        page = self.page
        page.click(".border-maker")
        page.wait_for_selector("#boardCanvas")
        page.click("#boardTool-shapes")
        page.click("#boardStart-rectangle")
        page.click("#boardTool-corners")
        page.click("#boardFit")
        page.wait_for_timeout(130)
        box = page.locator("#boardCanvas").bounding_box()
        scale = min((box["width"] - 90) / 320, (box["height"] - 70) / 320)
        spot = lambda x, y: {"x": box["width"] / 2 + (x - 160) * scale, "y": box["height"] / 2 - (y - 160) * scale}
        self.assertEqual(self.menu("#boardCanvas", position=spot(320, 320))[0], "Remove this corner")
        self.pick("Remove this corner")
        self.assertIn("3 corners", (page.wait_for_timeout(130), page.inner_text("#boardAnswer"))[1])
        found = self.menu("#boardCanvas", position=spot(160, 160))         # the long side
        self.assertEqual(found[:2], ["Add a corner here", "Lay this side level"])
        self.pick("Lay this side level")
        self.assertIn("452.548 by 226.274", (page.wait_for_timeout(130), page.inner_text("#boardAnswer"))[1])      # 320 times the root of 2, and half of it
        page.focus("#boardCanvas")
        page.keyboard.press("Control+z")
        page.evaluate("() => document.getElementById('boardCanvas').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }))")      # what the menu key does
        page.keyboard.press("m")
        self.assertEqual(page.evaluate("document.activeElement.getAttribute('aria-label')"), "Mirror left to right")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
        self.assertEqual(page.evaluate("document.activeElement.getAttribute('aria-label')"), "Move, turn and stretch by hand")
        page.keyboard.press("Enter")
        self.assertEqual(page.get_attribute("#boardTool-whole", "aria-pressed"), "true")
        self.assertEqual(page.evaluate("document.activeElement.id"), "boardCanvas", "the keyboard is back where it was")
        self.assertEqual(self.errors, [])

    def test_a_plugin_can_add_entries_and_takes_them_along(self):
        page = self.page
        add = "FDIP.addMenu({ id: 'mine', where: '.attempt-header', items: ({ at }) => { if (window.breaks) throw new Error('no'); return [{ label: 'Mine', on: true, run: () => { window.ran = at.className; } }, null, '-', '-', { label: 'Not now', off: true, run() {} }]; } });"
        page.evaluate("code => startPlugin('menu_test', code)", add)
        self.assertEqual(self.menu(".attempt-header")[:3], ["Mine", "Not now (off)", "Start Sweep"], "the nearest spot first")
        self.pick("Mine")
        self.assertEqual(page.evaluate("window.ran"), "attempt-header")
        page.evaluate("() => { window.breaks = true; }")
        self.assertEqual(self.menu(".attempt-header")[0], "Start Sweep", "one that fails does not take the others along")
        page.keyboard.press("Escape")
        page.evaluate("() => { window.breaks = false; unloadPlugin('menu_test'); }")
        self.assertEqual(self.menu(".attempt-header")[0], "Start Sweep")
        page.keyboard.press("Escape")
        for bad in ("{ id: 'x', where: '((', items() {} }", "{ id: '', where: 'p', items() {} }", "{ id: 'settings', where: 'p', items() {} }"):
            self.assertRaises(Exception, page.evaluate, "() => { FDIP.addMenu(%s); }" % bad)
        self.assertEqual(self.errors, [])


class CalculatorMenuTest(test_faces.FacePageTest):
    PAGE = "fits"

    def test_the_answer_and_the_earlier_ones(self):
        page = self.page
        page.check('input[name="goal"][value="manual"]')
        page.fill("#s-targetN", "7")
        page.click("#go")
        page.wait_for_function("document.querySelectorAll('#rows li').length === 1 && document.getElementById('go').textContent === 'Calculate'")
        page.click("#picture", button="right")
        self.assertEqual(page.evaluate(ENTRIES), ["Save this picture", "Save run", "Unit", "Container", "Whole question"])
        page.keyboard.press("Escape")
        page.click("#rows li strong", button="right")
        self.assertEqual(page.evaluate(ENTRIES), ["Change", "Save run"])
        with page.expect_download():
            page.click("#playcedMenu button[aria-label='Save run']")
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in MenuPageTest.__dict__]:
    setattr(MenuPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
