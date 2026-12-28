# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for core/fdip_card.js: U.39 card schema v1, unified registry, single door, integrity and U.44 prompt builder."""
import json
import os
import subprocess
import unittest

from tests._kernel_test_util import ROOT, has_node

CARD_JS = os.path.join(ROOT, "core", "fdip_card.js")
STEPS_JS = os.path.join(ROOT, "core", "fdip_steps.js")


def run_card_js(snippet, extra_files=()):
    chunks = []
    for p in extra_files:
        with open(p, encoding="utf-8") as f:
            chunks.append(f.read())
    extras = "\n".join(chunks)
    harness = (
        "const fs = require('fs');\n"
        + extras + "\n"
        "const code = fs.readFileSync(process.argv[1], 'utf8');\n"
        "const PLAYCED_CARD = new Function(code + '\\nreturn PLAYCED_CARD;')();\n"
        + snippet
    )
    out = subprocess.check_output(("node", "-e", harness, CARD_JS), text=True)
    return json.loads(out)


@unittest.skipUnless(has_node(), "Node.js not installed")
class CardSchemaTest(unittest.TestCase):
    def test_example_pairs_pass_self_check_and_swap_test(self):
        data = run_card_js(
            "const runners = {\n"
            "  half_full: inp => inp.covered < 50,\n"
            "  nearly_full: inp => inp.covered >= 80,\n"
            "  text_size: inp => Math.min(1.6, Math.max(0.8, inp.scale)),\n"
            "  less_movement: inp => Boolean(inp.calm),\n"
            "  count_points: inp => inp.units.length,\n"
            "  whole_numbers: inp => inp.units.length,\n"
            "  dark_look: inp => inp.look,\n"
            "  contrast_look: inp => inp.look,\n"
            "};\n"
            "const reg = PLAYCED_CARD.registry();\n"
            "const rows = PLAYCED_CARD.EXAMPLES.map(c => {\n"
            "  const r = reg.register(c, runners[c.id]);\n"
            "  return {\n"
            "    id: c.id,\n"
            "    kind: c.kind,\n"
            "    regOk: r.ok,\n"
            "    problem: PLAYCED_CARD.problem(c),\n"
            "    verify: PLAYCED_CARD.verifyCheck(c, runners[c.id]),\n"
            "    sides: Object.keys(reg.open(r.id)),\n"
            "  };\n"
            "});\n"
            "const swapCheck = reg.swapTest('check', { covered: 40 }, v => typeof v === 'boolean');\n"
            "const swapAudit = reg.swapTest('audit', { units: [1, 2, 3, 4] }, v => v === 4);\n"
            "const singleRes = reg.register({\n"
            "  cardSchemaVersion: 1, id: 'solo_tool', kind: 'tool', title: 'Solo', origin: 'builtin',\n"
            "  gives: 'one tool', touches: [], check: { input: 1, expected: 1 },\n"
            "}, x => x);\n"
            "const swapFail = reg.swapTest('tool', 1, v => v === 1);\n"
            "console.log(JSON.stringify({ rows, swapCheck, swapAudit, singleOk: singleRes.ok, swapFail }));\n"
        )
        self.assertEqual(len(data["rows"]), 8)
        self.assertEqual(len({d["kind"] for d in data["rows"]}), 4)
        for item in data["rows"]:
            self.assertTrue(item["regOk"], item)
            self.assertTrue(item["problem"]["ok"], item)
            self.assertTrue(item["verify"]["ok"], item)
            self.assertEqual(item["sides"], ["Read", "Adjust", "Audit", "Feedback"])
        self.assertTrue(data["swapCheck"]["ok"], data["swapCheck"])
        self.assertTrue(data["swapAudit"]["ok"], data["swapAudit"])
        self.assertTrue(data["singleOk"])
        self.assertFalse(data["swapFail"]["ok"])
        self.assertEqual(data["swapFail"]["principle"], 16)

    def test_gate_returns_one_sentence_and_principle_number(self):
        cases = run_card_js(
            "const base = PLAYCED_CARD.EXAMPLES[0];\n"
            "const bad = {\n"
            "  not_obj: null,\n"
            "  bad_ver: Object.assign({}, base, { cardSchemaVersion: 99 }),\n"
            "  bad_id: Object.assign({}, base, { id: 'Bad ID!' }),\n"
            "  bad_kind: Object.assign({}, base, { kind: 'mystery' }),\n"
            "  no_title: Object.assign({}, base, { title: '  ' }),\n"
            "  no_gives: Object.assign({}, base, { gives: '' }),\n"
            "  bad_touch: Object.assign({}, base, { touches: ['root'] }),\n"
            "  no_check: Object.assign({}, base, { check: null }),\n"
            "  ext_no_credit: Object.assign({}, base, { origin: 'alice', title: 'Custom' }),\n"
            "  impersonate: Object.assign({}, base, { origin: 'alice', title: 'PIaycer', credits: 'Alice' }),\n"
            "};\n"
            "const out = {};\n"
            "for (const [k, v] of Object.entries(bad)) out[k] = PLAYCED_CARD.problem(v, { builtinNames: ['Playcer'] });\n"
            "console.log(JSON.stringify(out));\n"
        )
        expected_principles = {
            "not_obj": 39,
            "bad_ver": 39,
            "bad_id": 17,
            "bad_kind": 39,
            "no_title": 18,
            "no_gives": 8,
            "bad_touch": 29,
            "no_check": 7,
            "ext_no_credit": 33,
            "impersonate": 33,
        }
        for key, want_principle in expected_principles.items():
            with self.subTest(case=key):
                res = cases[key]
                self.assertFalse(res["ok"], res)
                self.assertEqual(res["principle"], want_principle, res)
                self.assertTrue(res["message"].endswith("."), res["message"])

    def test_namespace_isolation_and_no_dom(self):
        res = run_card_js(
            "console.log(JSON.stringify({\n"
            "  builtin: PLAYCED_CARD.namespaceId('builtin', 'Half Full'),\n"
            "  local: PLAYCED_CARD.namespaceId('local', 'My Tool'),\n"
            "  plugin: PLAYCED_CARD.namespaceId('Alice/Co', 'My Tool'),\n"
            "  hasDoc: typeof document !== 'undefined',\n"
            "  wrongCheck: PLAYCED_CARD.verifyCheck(PLAYCED_CARD.EXAMPLES[0], () => false),\n"
            "}));\n"
        )
        self.assertEqual(res["builtin"], "builtin/half-full")
        self.assertEqual(res["local"], "local/my-tool")
        self.assertEqual(res["plugin"], "plugin/alice-co/my-tool")
        self.assertFalse(res["hasDoc"])
        self.assertFalse(res["wrongCheck"]["ok"])
        self.assertEqual(res["wrongCheck"]["principle"], 7)

    def test_touches_diff_and_silent_upgrade_blocked(self):
        res = run_card_js(
            "const reg = PLAYCED_CARD.registry();\n"
            "const v1 = { cardSchemaVersion: 1, id: 'helper', kind: 'tool', title: 'Helper', origin: 'local', gives: 'counts', touches: ['saved'], check: { input: 1, expected: 1 } };\n"
            "const v2 = Object.assign({}, v1, { touches: ['saved', 'files'] });\n"
            "const r1 = reg.register(v1, x => x);\n"
            "const diff = PLAYCED_CARD.touchesDiff(v1, v2);\n"
            "const blocked = reg.register(v2, x => x);\n"
            "const allowed = reg.register(v2, x => x, { allowNewTouches: true });\n"
            "console.log(JSON.stringify({ r1: r1.ok, diff, blocked, allowed: allowed.ok }));\n"
        )
        self.assertTrue(res["r1"])
        self.assertEqual(res["diff"], {"added": ["files"], "removed": []})
        self.assertFalse(res["blocked"]["ok"])
        self.assertEqual(res["blocked"]["principle"], 29)
        self.assertEqual(res["blocked"]["addedTouches"], ["files"])
        self.assertTrue(res["allowed"])

    def test_values_measured_not_claimed_and_rehearse_and_deps(self):
        res = run_card_js(
            "const reg = PLAYCED_CARD.registry();\n"
            "const claimed = Object.assign({}, PLAYCED_CARD.EXAMPLES[0], { values: { runs: 9999, ops: 9999, weight: 999 } });\n"
            "const r0 = reg.register(claimed, inp => inp.covered < 50);\n"
            "const beforeRun = reg.get(r0.id);\n"
            "const ran1 = reg.run(r0.id, { covered: 30 }, { ops: 5 });\n"
            "const ran2 = reg.run(r0.id, { covered: 70 }, { ops: 2 });\n"
            "const feedback = reg.open(r0.id).Feedback;\n"
            "const dep = { cardSchemaVersion: 1, id: 'summary_line', kind: 'writer', title: 'Summary', origin: 'builtin', gives: 'reads half full', needs: ['half_full'], touches: [], check: { input: 1, expected: 1 } };\n"
            "reg.register(dep, x => x);\n"
            "const deps = reg.whatDependsOn('half_full').map(e => e.card.id);\n"
            "const weightAfter = reg.get('half_full').values.weight;\n"
            "const cleanCand = { cardSchemaVersion: 1, id: 'temp_check', kind: 'check', title: 'Temp', origin: 'local', gives: 'temp', touches: [], check: { input: 2, expected: 4 } };\n"
            "const riskyCand = Object.assign({}, cleanCand, { id: 'risky', touches: ['files'] });\n"
            "const rehOk = reg.rehearse(cleanCand, x => x * 2, 5);\n"
            "const rehStillAbsent = reg.get('temp_check') === null;\n"
            "const rehBlocked = reg.rehearse(riskyCand, x => x * 2, 5);\n"
            "console.log(JSON.stringify({ hasClaimed: 'values' in beforeRun.card, beforeVals: beforeRun.values, ran1, ran2, feedback, deps, weightAfter, rehOk, rehStillAbsent, rehBlocked }));\n"
        )
        self.assertFalse(res["hasClaimed"])
        self.assertEqual(res["beforeVals"]["runs"], 0)
        self.assertEqual(res["beforeVals"]["ops"], 0)
        self.assertEqual(res["ran1"]["value"], True)
        self.assertEqual(res["ran2"]["value"], False)
        self.assertEqual(res["ran2"]["values"]["runs"], 2)
        self.assertEqual(res["ran2"]["values"]["ops"], 7)
        self.assertEqual(res["feedback"]["lastChange"], {"before": True, "after": False, "ops": 2})
        self.assertEqual(res["deps"], ["summary_line"])
        self.assertEqual(res["weightAfter"], 1)
        self.assertTrue(res["rehOk"]["ok"])
        self.assertEqual(res["rehOk"]["output"], 10)
        self.assertTrue(res["rehStillAbsent"])
        self.assertFalse(res["rehBlocked"]["ok"])
        self.assertEqual(res["rehBlocked"]["principle"], 29)

    def test_search_similarity_prompt_and_builtin_integrity(self):
        res = run_card_js(
            "const reg = PLAYCED_CARD.registry({ hashFn: o => 'sha:' + JSON.stringify(o).length + ':' + o.title });\n"
            "const c1 = { cardSchemaVersion: 1, id: 'add_one', kind: 'check', title: 'Add one', origin: 'builtin', gives: 'adds one to x', touches: [], check: { input: 1, expected: 2 }, tree: { op: 'add', args: [{ op: 'name', name: 'x' }, { op: 'const', value: 1 }] } };\n"
            "const c2 = { cardSchemaVersion: 1, id: 'add_two', kind: 'check', title: 'Add two', origin: 'local', gives: 'adds two to x', touches: [], check: { input: 1, expected: 3 }, tree: { op: 'add', args: [{ op: 'name', name: 'x' }, { op: 'const', value: 2 }] } };\n"
            "const c3 = { cardSchemaVersion: 1, id: 'loud_set', kind: 'setting', title: 'Sound level', origin: 'builtin', gives: 'how loud sounds are', touches: ['audio'], check: { input: 0, expected: 0 } };\n"
            "reg.register(c1, x => x + 1);\n"
            "reg.register(c3, x => x);\n"
            "const found = reg.list({ query: 'how loud' }).map(e => e.card.id);\n"
            "const similar = reg.findSimilar(c2, PLAYCED_STEPS);\n"
            "const prompt = reg.buildPrompt(['39: One card, one way'], 'Show a badge when half empty');\n"
            "const cleanVerify = reg.verifyBuiltins();\n"
            "reg.get('add_one').card.title = 'Tampered!';\n"
            "const badVerify = reg.verifyBuiltins();\n"
            "console.log(JSON.stringify({ hashKind: reg.hashKind, found, similar, prompt, cleanVerify, badVerify }));\n",
            extra_files=(STEPS_JS,),
        )
        self.assertEqual(res["hashKind"], "sha256")
        self.assertEqual(res["found"], ["loud_set"])
        self.assertEqual(len(res["similar"]), 1)
        self.assertEqual(res["similar"][0]["id"], "builtin/add_one")
        self.assertEqual(res["similar"][0]["diff"], 0)
        self.assertIn("add_one", res["prompt"])
        self.assertIn("loud_set", res["prompt"])
        self.assertIn("Show a badge when half empty", res["prompt"])
        self.assertIn("audio", res["prompt"])
        self.assertTrue(res["cleanVerify"]["ok"])
        self.assertFalse(res["badVerify"]["ok"])
        self.assertEqual(res["badVerify"]["changed"], ["builtin/add_one"])


if __name__ == "__main__":
    unittest.main()
