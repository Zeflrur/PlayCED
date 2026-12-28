# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The pass conditions of the experiment in experiments/systems, written down before it was built."""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "experiments", "systems"))
import logics  # noqa: E402
import miu  # noqa: E402
import record  # noqa: E402
import rock_paper_scissors  # noqa: E402
import run  # noqa: E402
import split_complex  # noqa: E402

EXPECTED = {
    "rps.commutative": "established", "rps.idempotent": "established", "rps.associative": "refuted", "rps.identity": "refuted",
    "split.commutative": "established", "split.associative": "established", "split.no_zero_products": "refuted", "split.size": "notFound",
    "classical.either_or": "established", "classical.explosion": "established", "classical.detach": "established",
    "k3.either_or": "refuted", "k3.explosion": "established", "k3.detach": "established",
    "lp.either_or": "established", "lp.explosion": "refuted", "lp.detach": "refuted",
    "miu.MUI": "established", "miu.MU": "cannotDetermine", "round.eight": "notAttempted", "square.eight": "established",
    "classical-lp.theorems": "established", "classical-lp.reasoning": "refuted", "rps-clock.map": "refuted",
    "miu-count.kept": "established", "miu-count.mu": "established", "miu-count.back": "cannotDetermine",
    "square-round.forward": "established", "square-round.back": "refuted", "split-round.any": "notAttempted",
    "tokens.AA-C": "established", "tokens.A-C": "refuted",               # the outside reviewer's own answers
    "wrapped.seam": "established", "wrapped.farthest": "established", "wrapped-round.forward": "established", "wrapped-round.back": "refuted",
}


def everything(pairs):
    return run.check_inside(pairs) + [c for r in run.check_between(pairs) for c in r["clauses"]]


class SystemsExperiment(unittest.TestCase):
    def test_every_answer_is_the_one_written_down_first(self):
        self.assertEqual({c["id"]: c["outcome"] for c in everything(run.make_systems())}, EXPECTED)

    def test_the_format_is_frozen(self):
        self.assertEqual(record.digest(record.FORMAT), "1bba5fa95152539cf9f07f78518b9f86548d8581835f2021b8b61b07c2823b7c")
        for c in everything(run.make_systems()):
            self.assertEqual(list(c), record.FORMAT["claim"])
        for r in run.check_between(run.make_systems()):
            self.assertEqual(list(r), record.FORMAT["relation"])

    def test_taking_out_a_system_or_all_relations_changes_nothing_else(self):
        pairs = run.make_systems()
        whole = run.check_inside(pairs)
        for gone, _ in pairs:
            left = run.check_inside([p for p in pairs if p[0] is not gone])
            self.assertEqual(left, [c for c in whole if gone["id"] not in c["about"]])
        code = ("import sys; sys.path.insert(0, %r); sys.modules['relations'] = None; import run, record;"
                "print(record.digest(run.check_inside(run.make_systems())))" % os.path.join(ROOT, "experiments", "systems"))
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, record.digest(whole))

    def test_a_partial_check_can_never_be_written_as_a_yes(self):
        s = [rock_paper_scissors.make()]
        for basis in ("sampled", "bounded", "none"):
            with self.assertRaises(record.RecordError):
                record.claim("x", "?", s, "established", basis, "some")
        with self.assertRaises(record.RecordError):
            record.claim("x", "?", s, "refuted", "sampled", "some")
        with self.assertRaises(record.RecordError):
            record.claim("x", "?", s, "notAttempted")
        for c in everything(run.make_systems()):
            if c["outcome"] in ("notFound", "cannotDetermine", "notAttempted"):
                self.assertNotIn("\n  Yes.", record.card(c))

    def test_no_logic_borrows_a_conclusion_from_another(self):
        by_id = {s["id"]: s for s in logics.make()}
        for id, holds in (("classical", True), ("k3", True), ("lp", False)):
            c = logics.follows(by_id[id], "x", "?", ["p", ("not", "p")], "q")
            self.assertEqual(c["outcome"] == "established", holds)
            self.assertEqual(list(c["about"]), [id])

    def test_after_a_change_exactly_the_right_answers_are_marked_old(self):
        pairs = run.make_systems()
        before = {c["id"]: c for c in everything(pairs)}
        changes = {"miu": miu.make([["contains", "I", ""]]), "split": split_complex.make(-1),
                   "rps": rock_paper_scissors.make(((0, 1, 0), (1, 1, 1), (0, 1, 2)))}
        for name, new in changes.items():
            with self.subTest(system=name):
                changed = run.make_systems(**{name: new})
                systems = [s for s, _ in changed] + [{"id": "clock", "hash": before["rps-clock.map"]["about"]["clock"]}]
                after = {c["id"]: c for c in everything(changed)}
                really = {i for i in before if after[i] != before[i]}
                self.assertEqual(record.outdated(before.values(), systems), really)
                self.assertTrue(really and len(really) < len(before))

    def test_a_proof_does_not_carry_over_to_a_changed_system(self):
        found = lambda **ch: {c["id"]: c["outcome"] for c in everything(run.make_systems(**ch))}
        broken = found(miu=miu.make([["contains", "I", ""]]))
        self.assertEqual((broken["miu-count.kept"], broken["miu-count.mu"], broken["miu.MU"]), ("refuted", "cannotDetermine", "established"))
        harmless = found(miu=miu.make([["contains", "UUU", ""]]))          # the count still holds, but nobody has proved it
        self.assertEqual((harmless["miu-count.kept"], harmless["miu-count.mu"]), ("notAttempted", "cannotDetermine"))

    def test_marks_follow_what_a_claim_relies_on(self):
        a, b = record.system("a", "A", {"v": 1}), record.system("b", "B", {})
        done = dict(outcome="established", basis="exhaustive", bound="all")
        claims = [record.claim("one", "?", [a], **done), record.claim("two", "?", [b], uses=["one"], **done), record.claim("three", "?", [b], uses=["two"], **done),
                  record.claim("four", "?", [b], **done)]
        self.assertEqual(record.outdated(claims, [record.system("a", "A", {"v": 2}), b]), {"one", "two", "three"})

    def test_the_program_explains_itself_one_topic_at_a_time(self):
        def out(*words):
            r = subprocess.run([sys.executable, os.path.join(ROOT, "experiments", "systems", "run.py"), *words], capture_output=True, text=True)
            return r.returncode, r.stdout
        code, menu = out()
        self.assertEqual(code, 0)
        self.assertLess(len(menu.splitlines()), 20)
        for word in run.TOPICS:
            self.assertIn("\n  " + word, menu)
            self.assertIn("Why it is here", out(word)[1])
        self.assertIn("MUI (trade III for U)", out("miu")[1])
        self.assertIn("across the seam", out("between")[1])
        self.assertEqual(out("nonsense")[0], 1)

    def test_a_token_game_that_never_ends_is_not_called_settled(self):
        import tokens
        found = {c["id"]: c["outcome"] for c in tokens.claims(tokens.make((("A", "AA"),)), most=50)}
        self.assertEqual(found, {"tokens.AA-C": "cannotDetermine", "tokens.A-C": "cannotDetermine"})

    def test_every_relation_says_where_it_stops(self):
        for r in run.check_between(run.make_systems()):
            self.assertTrue(r["domain"] and r["kind"] and r["clauses"], r["id"])
            self.assertTrue(any(c["outcome"] != "established" for c in r["clauses"]), r["id"])


if __name__ == "__main__":
    unittest.main()
