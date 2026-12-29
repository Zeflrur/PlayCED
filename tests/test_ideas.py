# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for the Ideas side of the Playground (U.49, Contract 73) and Home card finder integration."""
import json
import os
import subprocess
import unittest

import fdip_host
from tests import test_news
from tests._kernel_test_util import ROOT, enter


def run_node(script):
    out = subprocess.check_output(["node", "-e", script], cwd=ROOT, text=True)
    return json.loads(out)


class IdeasMathTest(unittest.TestCase):
    def test_core_ideas_math_invariants(self):
        script = r"""
const fs = require("fs"), vm = require("vm");
vm.runInThisContext(fs.readFileSync("core/fdip_ideas.js", "utf8"));
const ratios = JSON.parse(fs.readFileSync("data/circles_in_circle.json", "utf8")).ratio;
const I = PLAYCED_IDEAS;
const p200 = I.primesUpTo(200);
const s1 = I.seriesFor(ratios, "circle1");
const s2 = I.seriesFor(ratios, "radius1");
const s3 = I.seriesFor(ratios, "container1");
const cl = I.coverLine(ratios);
const f10 = I.honeycombFillers(0.10);
const f15 = I.honeycombFillers(0.15);
const f18 = I.honeycombFillers(0.18);
const sieves = {};
for (const k of ["square2d", "honeycomb2d", "cubic3d", "fcc3d", "square4d"]) {
  const s = I.latticeSieve(k, 200);
  sieves[k] = { reached: s.reached.length, total: s.primes.length, missing: s.missing.slice(0, 6), gaps: s.gaps.slice(0, 4) };
}
const fp = I.fakePrimesRun(ratios, 40, 1);
const tied = I.averageRanks([10, 20, 20, 30]);
const rho = I.spearman([1, 2, 2, 4], [1, 2, 2, 4]);
const p100 = I.firstPrimes(100);
const rMa3 = I.pearson(I.detrend(s1.values, "ma3"), I.detrend(p100, "ma3"));
const rMa6 = I.pearson(I.detrend(s1.values, "ma6"), I.detrend(p100, "ma6"));
const rFit = I.pearson(I.detrend(s1.values, "fit"), I.detrend(p100, "fit"));
const p50a = I.primesUpTo(50);
p50a.push(999);
const p50b = I.primesUpTo(50);
const f25a = I.firstPrimes(25);
f25a[0] = -1;
const f25b = I.firstPrimes(25);
console.log(JSON.stringify({
  p200Len: p200.length,
  p100Len: p100.length,
  p50Clean: p50b.length === 15 && p50b[14] === 47,
  f25Clean: f25b.length === 25 && f25b[0] === 2 && f25b[24] === 97,
  zeroSteps: s1.zeroSteps,
  radiusEq: s1.values[99] === s2.values[99],
  invOk: Math.abs(s3.values[99] - 1 / s1.values[99]) < 1e-12,
  rMa3, rMa6, rFit,
  cl: {
    intercept: cl.intercept, slope: cl.slope, r2: cl.r2,
    uncenteredR2: cl.uncenteredR2, centeredR2: cl.centeredR2,
    above: cl.above.map(x => x.n), below: cl.below.map(x => x.n),
  },
  f10: { count: f10.countPerHollow, pairDist: f10.pairDist, cover: f10.cover },
  f15: { count: f15.countPerHollow },
  f18: { count: f18.countPerHollow },
  sieves,
  stacking: I.STACKING.map(r => [r.dim, r.density, r.spacing]),
  rods: I.RODS_3D.rods.density,
  balls: I.RODS_3D.balls.density,
  fp, tied, rho,
}));
"""
        d = run_node(script)
        self.assertEqual(d["p200Len"], 46)
        self.assertEqual(d["p100Len"], 100)
        self.assertTrue(d["p50Clean"])
        self.assertTrue(d["f25Clean"])
        self.assertEqual(d["zeroSteps"], [7, 19])
        self.assertTrue(d["radiusEq"])
        self.assertTrue(d["invOk"])
        self.assertAlmostEqual(d["rMa3"], 0.048, delta=0.02)
        self.assertAlmostEqual(d["rMa6"], 0.007, delta=0.02)
        self.assertGreater(d["rFit"], 0.85)
        self.assertEqual(d["tied"], [1, 2.5, 2.5, 4])
        self.assertAlmostEqual(d["rho"], 1.0, places=6)

        cl = d["cl"]
        self.assertAlmostEqual(cl["intercept"], 0.8582, places=3)
        self.assertAlmostEqual(cl["slope"], -0.4581, places=3)
        self.assertAlmostEqual(cl["r2"], 0.875, places=3)
        self.assertAlmostEqual(cl["uncenteredR2"], 0.493, places=3)
        self.assertAlmostEqual(cl["centeredR2"], 0.532, places=3)
        for n in (19, 37, 61, 85, 55):
            self.assertIn(n, cl["above"])
        for n in (22, 41, 42, 92):
            self.assertIn(n, cl["below"])

        self.assertEqual(d["f10"]["count"], 3)
        self.assertAlmostEqual(d["f10"]["pairDist"], 0.1031, places=3)
        self.assertAlmostEqual(d["f10"]["cover"], 0.9613, places=3)
        self.assertEqual(d["f15"]["count"], 1)
        self.assertEqual(d["f18"]["count"], 0)

        s = d["sieves"]
        self.assertEqual(s["square2d"]["reached"], 22)
        self.assertEqual(s["honeycomb2d"]["reached"], 22)
        self.assertEqual(s["cubic3d"]["reached"], 34)
        self.assertEqual(s["fcc3d"]["reached"], 46)
        self.assertEqual(s["fcc3d"]["gaps"], [14, 30, 46, 56])
        self.assertEqual(s["square4d"]["reached"], 46)
        self.assertEqual(s["square4d"]["gaps"], [])

        dens = [round(row[1] * 100, 2) for row in d["stacking"]]
        self.assertEqual(dens, [100.0, 90.69, 74.05, 55.17, 61.69])
        self.assertAlmostEqual(d["rods"] * 100, 90.69, places=2)
        self.assertAlmostEqual(d["balls"] * 100, 74.05, places=2)

        fp = d["fp"]
        self.assertEqual(fp["trials"], 40)
        self.assertGreater(fp["realBest"]["absR"], 0.85)
        self.assertGreater(fp["fakeMedian"], 0.70)
        self.assertGreaterEqual(fp["beatShare"], 0.0)
        self.assertLessEqual(fp["beatShare"], 1.0)


class IdeasPageTest(unittest.TestCase):
    setUpClass, tearDownClass = (classmethod(getattr(test_news.NewsPageTest, n).__func__) for n in ("setUpClass", "tearDownClass"))
    setUp, tearDown = test_news.NewsPageTest.setUp, test_news.NewsPageTest.tearDown

    def test_ideas_page_is_self_contained_and_interactive(self):
        page, asked = self.page, []
        page.on("request", lambda r: asked.append(r.url))
        page.goto(self.root + "/ideas")
        page.wait_for_selector("#panel-circles")
        self.assertIn("7, 19", page.inner_text("#statZeroSteps"))
        self.assertNotIn("/api/", fdip_host.FACES["/ideas"][0])
        self.assertTrue(all(u.startswith((self.root, "data:")) for u in asked), asked)

        # 3-way unit switch defaults to circle1 and persists user choice (Q11)
        self.assertEqual(page.get_attribute('#unitSwitch button[data-unit="circle1"]', "aria-pressed"), "true")
        for unit in ("radius1", "container1", "circle1"):
            page.click(f'#unitSwitch button[data-unit="{unit}"]')
            self.assertEqual(page.get_attribute(f'#unitSwitch button[data-unit="{unit}"]', "aria-pressed"), "true")
        page.click('#unitSwitch button[data-unit="container1"]')
        page.reload()
        page.wait_for_selector("#panel-circles")
        self.assertEqual(page.evaluate("() => localStorage.getItem('playced_ideas_unit_v1')"), "container1")
        self.assertEqual(page.get_attribute('#unitSwitch button[data-unit="container1"]', "aria-pressed"), "true")
        page.click('#unitSwitch button[data-unit="circle1"]')
        page.click('#detrendSwitch button[data-detrend="ma3"]')
        self.assertAlmostEqual(float(page.inner_text("#statPearson")), 0.048, delta=0.03)
        page.click("#runFakePrimes")
        self.assertIn("Real |r|", page.inner_text("#statFakeResult"))

        # Tab 2: The line & fillers
        page.click("#tab-line")
        self.assertIn("0.8582", page.inner_text("#statLineEq"))
        self.assertIn("3 fillers fit", page.inner_text("#statFillerFit"))
        page.fill("#fillerSlider", "0.18")
        page.dispatch_event("#fillerSlider", "input")
        self.assertIn("0 fillers fit", page.inner_text("#statFillerFit"))

        # Tab 3: Prime sieve of dimensions
        page.click("#tab-sieve")
        for lattice, expected in (("square2d", "22 of 46"), ("honeycomb2d", "22 of 46"), ("cubic3d", "34 of 46"), ("fcc3d", "46 of 46"), ("square4d", "46 of 46")):
            page.click(f'#latticeSwitch button[data-lattice="{lattice}"]')
            self.assertIn(expected, page.inner_text("#statSieveCount"))

        # Tab 4: Stacking 1D to 4D & rods vs balls
        page.click("#tab-stack")
        self.assertIn("100.00%", page.inner_text("#stackRows"))
        self.assertIn("61.69%", page.inner_text("#stackRows"))
        self.assertIn("74.05%", page.inner_text("#statShape3dVal"))
        page.click('#shape3dSwitch button[data-shape="rods"]')
        self.assertIn("90.69%", page.inner_text("#statShape3dVal"))

        # Narrow mobile check across all tabs
        page.set_viewport_size({"width": 390, "height": 800})
        for tab_id in ("tab-circles", "tab-line", "tab-sieve", "tab-stack"):
            page.click(f"#{tab_id}")
            overflow = page.evaluate("() => document.documentElement.scrollWidth")
            self.assertLessEqual(overflow, 390, f"{tab_id} overflowed horizontally: {overflow}")

        self.assertFalse(any("/api/" in u for u in asked), asked)
        self.assertEqual(self.errors, [])

    def test_playground_modes_and_home_card_finder(self):
        page = self.page
        page.goto(self.root + "/home")
        page.wait_for_selector("#flower.open")

        # Home Ctrl+K card finder and 4-side inspector
        page.keyboard.press("Control+k")
        page.wait_for_selector("#tools[open]")
        page.fill("#cardFind", "clock")
        page.wait_for_selector(".cardHit")
        page.locator(".cardHit button:text-is('Inspect')").first.click()
        page.wait_for_selector("#cardInspect[open]")
        inspect_text = page.inner_text("#cardInspect")
        for side in ("Read", "Adjust", "Audit", "Feedback"):
            self.assertIn(side, inspect_text)
        page.click("#cardInspect button:text-is('Close')")
        page.click("#toolsShut")

        # Playground opens Games by default, switches to Ideas mode
        enter(page, "playground")
        page.wait_for_selector('[data-pane="playground"]')
        self.assertEqual(page.get_attribute('[data-pane="playground"]', "data-mode"), "games")
        page.click('[data-pane="playground"] button[data-mode="ideas"]')
        self.assertEqual(page.get_attribute('[data-pane="playground"]', "data-mode"), "ideas")
        page.frame_locator('[data-pane="playground"] iframe').nth(1).locator("#panel-circles").wait_for()
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
