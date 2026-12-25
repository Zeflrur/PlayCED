# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ways out of a run: its positions as a table, its formula as text, its replay as a video."""
import csv
import io
import unittest

from tests import test_run_history
from tests._kernel_test_util import has_node, run_node_script


@unittest.skipUnless(has_node(), "Node.js not installed")
class ExportTextTest(unittest.TestCase):
    def test_the_table_holds_every_position_to_the_last_digit(self):
        run_node_script(r'''
          (async () => {
            const bp = (await K.runPipeline(K.requestFrom({ targetN: 8, attempts: 2 })).result).blueprint, lines = K.positionsTable(bp).split("\r\n"), role = new Map(bp.unitMeta.map(m => [m.id, m]));
            assert.strictEqual(lines[0], "unit,kind,n,x,y,radius,distance_from_middle,angle_degrees");
            assert.strictEqual(lines.length, bp.finalUnits.length + 2);
            bp.finalUnits.forEach((u, i) => {
              const c = lines[i + 1].split(","), small = role.get(u.id).role === "filler";
              assert.strictEqual(c.length, 8); assert.strictEqual(+c[3], u.coords[0]); assert.strictEqual(+c[4], u.coords[1]); assert.strictEqual(+c[5], u.params.r);
              assert.strictEqual(c[1], small ? "small filler" : "full size"); assert.strictEqual(c[2], small ? "" : String(role.get(u.id).n));
              const a = +c[7] * Math.PI / 180; assert(Math.abs(+c[6] * Math.cos(a) - u.coords[0]) < 1e-9 && +c[7] >= 0 && +c[7] < 360);
            });
            const none = (await K.runPipeline(K.requestFrom({ targetN: 1, r0: 500, attempts: 1, stepDown: false })).result).blueprint;
            assert.strictEqual(K.positionsTable(none).split("\r\n").length, 2, "a head and no units");
            assert.throws(() => K.positionsTable({}), e => e.code === "BAD_BLUEPRINT"); assert.throws(() => K.formulaText(null), e => e.code === "BAD_BLUEPRINT");
          })().catch(e => { console.error(e); process.exit(1); });
        ''')

    def test_the_text_explains_the_names_the_formula_uses_and_no_others(self):
        run_node_script(r'''
          (async () => {
            const text = async s => K.formulaText((await K.runPipeline(K.requestFrom(Object.assign({ targetN: 8, attempts: 2 }, s))).result).blueprint);
            let t = await text({});
            for (const part of ["A formula from PlayCED: Swirl", "r(n) = r_step * sqrt(n + offset)", "r_step: 32, ", "offset: ", "tau: ", "phi: ", "in a circle of radius 160", "% covered"]) assert(t.includes(part), part + "\n" + t);
            assert(!/ r0:| R:| pi:/.test(t), t);
            t = await text({ solveMode: "fit", shape: "square", rExpr: "R * 0.1 * sqrt(n) + r0", tExpr: "n * PI" });
            const size = /square with sides of ([\d.]+)/.exec(t)[1];
            assert(t.startsWith("A formula from PlayCED\r\n")); assert(t.includes(" R: " + String(+(size / 2).toPrecision(6)) + ", ") || Math.abs(+/ R: ([\d.]+)/.exec(t)[1] * 2 - size) < 0.01, t);
            assert(t.includes(" r0: 16")); assert(t.includes(" pi: 3.14159")); assert(!/ tau:| phi:| r_step:/.test(t), t);
          })().catch(e => { console.error(e); process.exit(1); });
        ''')


class ExportPageTest(test_run_history.HistoryPageTest):
    def fetch(self, press):
        with self.page.expect_download(timeout=60000) as got:
            press()
        with open(got.value.path(), "rb") as f:
            return got.value.suggested_filename, f.read()

    def test_table_and_text_from_the_results(self):
        page = self.page
        self.small()
        page.evaluate("FDIP.openResults()")
        name, data = self.fetch(lambda: page.click("button:has-text('Save positions as a table')"))
        self.assertTrue(name.endswith("-positions.csv"), name)
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"), newline="")))
        self.assertEqual(len(rows), page.evaluate("FDIP.blueprint.get().finalUnits.length"))
        name, data = self.fetch(lambda: page.click("button:has-text('Save formula as text')"))
        self.assertTrue(name.endswith("-formula.txt"), name)
        self.assertIn("Written by PlayCED " + test_run_history.test_saved_runs.fdip_host.VERSION, data.decode("utf-8"))
        self.assertEqual(self.errors, [])

    def test_the_replay_becomes_a_video(self):
        page = self.page
        self.small()
        page.evaluate("FDIP.openResults('replay')")
        if not page.locator("#replayVideo").count():
            self.skipTest("this browser cannot film")
        page.select_option("#replaySpeed", "35")
        name, data = self.fetch(lambda: page.click("#replayVideo"))
        self.assertEqual(name, "playced-replay.webm")
        self.assertEqual(data[:4], b"\x1a\x45\xdf\xa3")          # how every WebM starts
        self.assertGreater(len(data), 10000)
        size = page.evaluate("""async bytes => { const v = document.createElement("video"); v.muted = true; v.src = URL.createObjectURL(new Blob([new Uint8Array(bytes)], { type: "video/webm" }));
          await v.play(); await new Promise(done => { v.onended = done; }); return [v.videoWidth, v.videoHeight, v.currentTime]; }""", list(data))
        self.assertEqual(size[:2], [1080, 1080])
        self.assertGreater(size[2], 1.5, "the finished layout stays in view for a moment")
        self.assertIn("Saved", page.inner_text("#replayVideo + span"))
        # Stopping, stepping and closing the window all end it without a file, and nothing keeps running.
        downloads = []
        page.on("download", lambda d: downloads.append(d))
        for leave in ("document.getElementById('replayVideo').click()", "document.getElementById('replayStep').click()", "FDIP.closePluginModal()"):
            page.evaluate("FDIP.openResults('replay')")
            page.click("#replayVideo")
            self.assertTrue(page.is_disabled("#replaySpeed"))
            page.wait_for_timeout(300)
            page.evaluate(leave)
            page.wait_for_timeout(300)
            self.assertEqual(downloads, [])
            if "close" not in leave:
                self.assertEqual(page.inner_text("#replayVideo"), "Save as video")
                self.assertFalse(page.is_disabled("#replaySpeed"))
        self.assertEqual(self.errors, [])


# Only the helpers are wanted here, not the tests a second time.
for _name in [n for n in dir(test_run_history.HistoryPageTest) if n.startswith("test_") and n not in ExportPageTest.__dict__]:
    setattr(ExportPageTest, _name, None)

if __name__ == "__main__":
    unittest.main()
