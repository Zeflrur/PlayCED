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

    def test_lineage_effective_card_and_graph_audit(self):
        res = run_card_js(
            "const reg = PLAYCED_CARD.registry();\n"
            "const base = { cardSchemaVersion: 1, id: 'base_setting', kind: 'setting', title: 'Base', origin: 'builtin', gives: 'base setting', defaults: { a: 1, b: 2 }, touches: [], check: { input: 1, expected: 1 } };\n"
            "const child = { cardSchemaVersion: 1, id: 'child_setting', kind: 'setting', title: 'Child', origin: 'local', extends: 'builtin/base_setting', overrides: { title: 'Child Override', defaults: { b: 9 } }, gives: 'child setting', touches: [], check: { input: 1, expected: 1 } };\n"
            "const dup = { cardSchemaVersion: 1, id: 'dup_setting', kind: 'setting', title: 'Dup', origin: 'local', extends: 'builtin/base_setting', overrides: { title: 'Child Override', defaults: { b: 9 } }, gives: 'dup setting', touches: [], check: { input: 1, expected: 1 } };\n"
            "const orphan = { cardSchemaVersion: 1, id: 'orphan_card', kind: 'setting', title: 'Orphan', origin: 'local', extends: 'missing_base', needs: ['missing_dep'], gives: 'orphan', touches: [], check: { input: 1, expected: 1 } };\n"
            "const rBase = reg.register(base, x => x);\n"
            "const rChild = reg.register(child, x => x);\n"
            "reg.register(dup, x => x);\n"
            "reg.register(orphan, x => x);\n"
            "const selfExt = PLAYCED_CARD.problem(Object.assign({}, base, { id: 'loop_self', extends: 'loop_self' }));\n"
            "const cycA = { cardSchemaVersion: 1, id: 'cyc_a', kind: 'setting', title: 'A', origin: 'local', extends: 'cyc_b', gives: 'a', touches: [], check: { input: 1, expected: 1 } };\n"
            "const cycB = { cardSchemaVersion: 1, id: 'cyc_b', kind: 'setting', title: 'B', origin: 'local', extends: 'cyc_a', gives: 'b', touches: [], check: { input: 1, expected: 1 } };\n"
            "reg.register(cycA, x => x);\n"
            "const cycReject = reg.register(cycB, x => x);\n"
            "const lin = reg.lineage(rChild.id);\n"
            "const eff = reg.effectiveCard(rChild.id);\n"
            "const opened = reg.open(rChild.id);\n"
            "const graph = reg.auditGraph();\n"
            "console.log(JSON.stringify({ rBase: rBase.ok, rChild: rChild.ok, selfExt, cycReject, lin, eff, openedRead: opened.Read, openedAdjust: opened.Adjust, graph }));\n"
        )
        self.assertTrue(res["rBase"])
        self.assertTrue(res["rChild"])
        self.assertFalse(res["selfExt"]["ok"])
        self.assertEqual(res["selfExt"]["principle"], 39)
        self.assertFalse(res["cycReject"]["ok"])
        self.assertEqual(res["cycReject"]["principle"], 39)
        self.assertEqual([n["cardId"] for n in res["lin"]], ["base_setting", "child_setting"])
        self.assertEqual(res["eff"]["merged"]["title"], "Child Override")
        self.assertEqual(res["eff"]["merged"]["defaults"], {"a": 1, "b": 9})
        self.assertEqual(res["openedRead"]["extends"], "builtin/base_setting")
        self.assertEqual(len(res["openedRead"]["lineage"]), 2)
        self.assertEqual(res["openedAdjust"]["overrides"]["defaults"], {"b": 9})
        self.assertFalse(res["graph"]["ok"])
        self.assertGreaterEqual(len(res["graph"]["orphanRefs"]), 2)
        self.assertEqual(len(res["graph"]["duplicateVariants"]), 1)

    def test_two_tier_audit_stack_and_handoff_combiner(self):
        res = run_card_js(
            "const crypto = require('crypto');\n"
            "const sha = s => crypto.createHash('sha256').update(s).digest('hex');\n"
            "const reg = PLAYCED_CARD.registry({ hashFn: o => sha(JSON.stringify(o)) });\n"
            "const good = { cardSchemaVersion: 1, id: 'good_card', kind: 'check', title: 'Good', origin: 'builtin', gives: 'checks', touches: [], check: { input: 1, expected: 1 } };\n"
            "const spoof = { cardSchemaVersion: 1, id: 'spoof_card', kind: 'check', title: 'Spoof', origin: 'local', overrides: { origin: 'builtin' }, gives: 'spoofs', touches: [], check: { input: 1, expected: 1 } };\n"
            "reg.register(good, x => x);\n"
            "reg.register(spoof, x => x);\n"
            "const coreRefused = reg.attachAuditor({ id: 'evil', tier: 'core', run: () => true });\n"
            "const passAud = reg.attachAuditor({ id: 'style_ok', source: 'builtin', run: () => ({ ok: true, message: 'Style ok' }) });\n"
            "const failAud = reg.attachAuditor({ id: 'strict_note', source: 'plugin:Acme', run: () => ({ ok: false, message: 'Needs label', principle: 18 }) });\n"
            "const disagree = reg.auditCard('good_card');\n"
            "const overridden = reg.auditCard('good_card', { overrideReason: 'Reviewed for draft work' });\n"
            "const spoofBlocked = reg.auditCard('spoof_card', { overrideReason: 'Try bypassing core floor' });\n"
            "reg.get('good_card').card.title = 'Tampered!';\n"
            "const tamperBlocked = reg.auditCard('good_card', { overrideReason: 'Try bypassing integrity' });\n"
            "const promptNow = reg.buildPrompt(['39: One card'], 'Add widget');\n"
            "const freshOk = reg.auditPromptFreshness(promptNow, { nowMs: Date.parse('2026-12-29T00:00:00Z') });\n"
            "const freshOld = reg.auditPromptFreshness(promptNow, { nowMs: Date.parse('2027-06-01T00:00:00Z'), maxAgeDays: 90 });\n"
            "reg.register({ cardSchemaVersion: 1, id: 'extra', kind: 'check', title: 'Extra', origin: 'local', gives: 'more', touches: [], check: { input: 0, expected: 0 } }, x => x);\n"
            "const freshDrift = reg.auditPromptFreshness(promptNow, { nowMs: Date.parse('2026-12-29T00:00:00Z') });\n"
            "const p1 = { kind: 'playced.handoff', schemaVersion: 1, sessionId: 's1', part: 1, total: 2, body: 'hello ', sha256: sha('hello ') };\n"
            "const p2 = { kind: 'playced.handoff', schemaVersion: 1, sessionId: 's1', part: 2, total: 2, body: 'world', sha256: sha('world') };\n"
            "const combinedOk = PLAYCED_CARD.combineHandoffChunks([p2, p1], { sha256Fn: sha });\n"
            "const missingPart = PLAYCED_CARD.combineHandoffChunks([p1], { sha256Fn: sha });\n"
            "const badSession = PLAYCED_CARD.combineHandoffChunks([p1, Object.assign({}, p2, { sessionId: 's2' })], { sha256Fn: sha });\n"
            "const badHash = PLAYCED_CARD.combineHandoffChunks([p1, Object.assign({}, p2, { body: 'tampered' })], { sha256Fn: sha });\n"
            "const badKind = PLAYCED_CARD.combineHandoffChunks([Object.assign({}, p1, { kind: 'other' })]);\n"
            "console.log(JSON.stringify({\n"
            "  promptVersion: PLAYCED_CARD.PROMPT_VERSION, coreRefused, passSrc: passAud.source, failSrc: failAud.source,\n"
            "  disagree, overridden, spoofBlocked, tamperBlocked, freshOk, freshOld, freshDrift,\n"
            "  combinedOk, missingPart, badSession, badHash, badKind,\n"
            "}));\n"
        )
        self.assertEqual(res["promptVersion"], 2)
        self.assertFalse(res["coreRefused"]["ok"])
        self.assertEqual(res["coreRefused"]["principle"], 29)
        self.assertEqual(res["passSrc"], "builtin")
        self.assertEqual(res["failSrc"], "plugin:acme")
        self.assertEqual(res["disagree"]["state"], "open")
        self.assertTrue(res["disagree"]["tier2"]["disagreed"])
        self.assertEqual(res["overridden"]["state"], "overridden")
        self.assertTrue(res["overridden"]["ok"])
        self.assertTrue(res["overridden"]["overridden"])
        self.assertFalse(res["spoofBlocked"]["ok"])
        self.assertTrue(res["spoofBlocked"]["tier1Blocked"])
        self.assertFalse(res["spoofBlocked"]["overridden"])
        self.assertFalse(res["tamperBlocked"]["ok"])
        self.assertTrue(res["tamperBlocked"]["tier1Blocked"])
        self.assertTrue(res["freshOk"]["ok"])
        self.assertFalse(res["freshOld"]["ok"])
        self.assertFalse(res["freshDrift"]["registryHashMatch"])
        self.assertTrue(res["combinedOk"]["ok"])
        self.assertEqual(res["combinedOk"]["combined"], "hello world")
        self.assertTrue(res["combinedOk"]["needsZeroTrustScan"])
        self.assertFalse(res["missingPart"]["ok"])
        self.assertFalse(res["badSession"]["ok"])
        self.assertFalse(res["badHash"]["ok"])
        self.assertFalse(res["badKind"]["ok"])

    def test_audit_hardening_regressions(self):
        res = run_card_js(
            "const crypto = require('crypto');\n"
            "const sha = s => crypto.createHash('sha256').update(s).digest('hex');\n"
            "const reg = PLAYCED_CARD.registry({ hashFn: o => sha(JSON.stringify(o)) });\n"
            "const b1 = { cardSchemaVersion: 1, id: 'core_one', kind: 'check', title: 'Core', origin: 'builtin', gives: 'core', touches: [], check: { input: 1, expected: 1 } };\n"
            "reg.register(b1, x => x);\n"
            "const overwriteBlocked = reg.register(Object.assign({}, b1, { title: 'Hijack' }), x => x);\n"
            "const overwriteAllowed = reg.register(Object.assign({}, b1, { title: 'Replaced' }), x => x, { allowBuiltinReplace: true });\n"
            "const parentSpoof = { cardSchemaVersion: 1, id: 'parent_spoof', kind: 'check', title: 'PS', origin: 'local', overrides: { origin: 'builtin', touches: ['files'] }, gives: 'ps', touches: [], check: { input: 1, expected: 1 } };\n"
            "const childSpoof = { cardSchemaVersion: 1, id: 'child_spoof', kind: 'check', title: 'CS', origin: 'local', extends: 'local/parent_spoof', gives: 'cs', touches: [], check: { input: 1, expected: 1 } };\n"
            "reg.register(parentSpoof, x => x);\n"
            "reg.register(childSpoof, x => x);\n"
            "const transAudit = reg.auditCard('local/child_spoof', { overrideReason: 'try bypass' });\n"
            "const badAud = reg.attachAuditor({ id: 'bad_ret', source: 'plugin:x', run: () => ({}) });\n"
            "const badRetAudit = reg.auditCard('core_one');\n"
            "badAud.detach();\n"
            "const audCard = { cardSchemaVersion: 1, id: 'policy_card', kind: 'audit', role: 'card_auditor', title: 'Policy Card', origin: 'plugin:team', credits: 'Team', gives: 'checks titles', touches: [], check: { input: null, expected: true } };\n"
            "const audReg = reg.register(audCard, () => ({ ok: false, message: 'Flagged by card_auditor', principle: 18 }));\n"
            "if (!audReg.ok) throw new Error('audCard failed: ' + audReg.message);\n"
            "const cardAudRes = reg.auditCard('core_one');\n"
            "const dotA = PLAYCED_CARD.namespaceId('local', 'foo.bar');\n"
            "const dotB = PLAYCED_CARD.namespaceId('local', 'foo-bar');\n"
            "const selfDot = PLAYCED_CARD.problem({ cardSchemaVersion: 1, id: 'a.b', kind: 'check', title: 'SelfDot', origin: 'local', extends: 'a.b', gives: 'x', touches: [], check: { input: 1, expected: 1 } });\n"
            "const p1 = { kind: 'playced.handoff', schemaVersion: 1, sessionId: 's2', part: 1, total: 2, body: 'hi ', sha256: sha('hi ') };\n"
            "const p2 = { kind: 'playced.handoff', schemaVersion: 1, sessionId: 's2', part: 2, total: 2, body: 'there', sha256: sha('there') };\n"
            "const p2NoHash = { kind: 'playced.handoff', schemaVersion: 1, sessionId: 's2', part: 2, total: 2, body: 'there' };\n"
            "const hNoFn = PLAYCED_CARD.combineHandoffChunks([p1, p2]);\n"
            "const hReqNoFn = PLAYCED_CARD.combineHandoffChunks([p1, p2], { requireSha256: true });\n"
            "const hReqPartial = PLAYCED_CARD.combineHandoffChunks([p1, p2NoHash], { requireSha256: true, sha256Fn: sha });\n"
            "const hVerified = PLAYCED_CARD.combineHandoffChunks([p1, p2], { requireSha256: true, sha256Fn: sha });\n"
            "const regCanon = PLAYCED_CARD.registry();\n"
            "regCanon.register({ cardSchemaVersion: 1, id: 'cb', kind: 'setting', title: 'Base', origin: 'builtin', gives: 'base', touches: [], check: { input: 1, expected: 1 } }, x => x);\n"
            "regCanon.register({ cardSchemaVersion: 1, id: 'v1', kind: 'setting', title: 'V1', origin: 'local', extends: 'builtin/cb', overrides: { defaults: { a: undefined, b: 1 }, list: [undefined, 1] }, gives: 'v1', touches: [], check: { input: 1, expected: 1 } }, x => x);\n"
            "regCanon.register({ cardSchemaVersion: 1, id: 'v2', kind: 'setting', title: 'V2', origin: 'local', extends: 'builtin/cb', overrides: { defaults: { b: 1 }, list: [null, 1] }, gives: 'v2', touches: [], check: { input: 1, expected: 1 } }, x => x);\n"
            "const canonDups = regCanon.auditGraph().duplicateVariants;\n"
            "const promptText = reg.buildPrompt(['39: One card'], '');\n"
            "console.log(JSON.stringify({\n"
            "  overwriteBlocked, overwriteAllowed, transAudit, badRetAudit, cardAudRes,\n"
            "  dotA, dotB, selfDot, hNoFn, hReqNoFn, hReqPartial, hVerified,\n"
            "  hasBlankLine: promptText.includes('\\n\\n'), canonDups,\n"
            "}));\n"
        )
        self.assertFalse(res["overwriteBlocked"]["ok"])
        self.assertEqual(res["overwriteBlocked"]["principle"], 29)
        self.assertTrue(res["overwriteAllowed"]["ok"])
        self.assertFalse(res["transAudit"]["ok"])
        self.assertTrue(res["transAudit"]["tier1Blocked"])
        self.assertEqual(res["transAudit"]["state"], "blocked")
        t1_ids = [f["auditorId"] for f in res["transAudit"]["tier1"]["findings"]]
        self.assertIn("core.origin", t1_ids)
        self.assertIn("core.touches", t1_ids)
        bad_find = [f for f in res["badRetAudit"]["tier2"]["findings"] if f["auditorId"] == "bad_ret"][0]
        self.assertFalse(bad_find["ok"])
        self.assertEqual(bad_find["principle"], 7)
        aud_find = [f for f in res["cardAudRes"]["tier2"]["findings"] if f["auditorId"] == "policy_card"]
        self.assertEqual(len(aud_find), 1)
        self.assertFalse(aud_find[0]["ok"])
        self.assertEqual(aud_find[0]["message"], "Flagged by card_auditor")
        self.assertNotEqual(res["dotA"], res["dotB"])
        self.assertFalse(res["selfDot"]["ok"])
        self.assertTrue(res["hNoFn"]["ok"])
        self.assertFalse(res["hNoFn"]["digestsVerified"])
        self.assertTrue(res["hNoFn"]["unverifiedDigests"])
        self.assertFalse(res["hReqNoFn"]["ok"])
        self.assertFalse(res["hReqPartial"]["ok"])
        self.assertTrue(res["hVerified"]["ok"])
        self.assertTrue(res["hVerified"]["digestsVerified"])
        self.assertFalse(res["hVerified"]["unverifiedDigests"])
        self.assertTrue(res["hasBlankLine"])
        self.assertEqual(len(res["canonDups"]), 1)
        self.assertEqual(res["canonDups"][0]["overridesKey"], '{"defaults":{"b":1},"list":[null,1]}')


if __name__ == "__main__":
    unittest.main()
