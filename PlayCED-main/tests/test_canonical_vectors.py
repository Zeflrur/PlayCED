# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import os
import sys
import unittest

from tests._kernel_test_util import has_node, run_node_script

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import canonical  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "canonical_vectors.json"), encoding="utf-8") as _f:
    VECTORS = json.load(_f)["vectors"]


class PythonSideTest(unittest.TestCase):
    def test_python_matches_every_vector(self):
        self.assertGreater(len(VECTORS), 50)
        for vector in VECTORS:
            with self.subTest(vector=vector["name"]):
                value = json.loads(vector["json"])
                if "error" in vector:
                    with self.assertRaises(canonical.CanonicalError) as caught:
                        canonical.canonical_json(value)
                    self.assertEqual(caught.exception.code, vector["error"])
                else:
                    text = canonical.canonical_json(value)
                    self.assertEqual(text, vector["canonical"])
                    self.assertEqual(canonical.sha256_canonical(value), vector["sha256"])

    def test_nan_and_infinity_are_refused(self):
        for bad in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(canonical.CanonicalError):
                canonical.canonical_json(bad)

    def test_key_order_is_utf16_not_code_point(self):
        # U+10000 and above sort before U+E000 to U+FFFF in UTF-16, the reverse of code point order.
        text = canonical.canonical_json({"\uffff": 1, "\U0001F600": 2})
        self.assertEqual(text.index("\U0001F600") < text.index("\uffff"), True)


@unittest.skipUnless(has_node(), "node not installed")
class EngineSideTest(unittest.TestCase):
    def test_engine_matches_every_vector(self):
        run_node_script("""
        for (const v of PAYLOAD) {
          let got;
          try { got = { canonical: K.canonicalJson(JSON.parse(v.json)), sha256: K.hashCanonical(JSON.parse(v.json)) }; }
          catch (e) { got = { error: e.code || String(e) }; }
          assert.deepStrictEqual(got, v.error ? { error: v.error } : { canonical: v.canonical, sha256: v.sha256 }, v.name);
        }
        """, VECTORS)


if __name__ == "__main__":
    unittest.main()
