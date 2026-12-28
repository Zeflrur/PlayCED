# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for RFC 8785 JSON Canonicalization and pure-JS SHA-256 in PlayCED."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")


def extract_kernel_js():
    with open(os.path.join(ROOT, "core", "fdip_kernel.js"), "r", encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"// ==== KERNEL v0\.4 BEGIN ====\n(.*?)\n// ==== KERNEL v0\.4 END ====", src, re.S)
    assert m, "Kernel marker block not found in core/fdip_kernel.js"
    return m.group(1)


@unittest.skipUnless(NODE, "Node.js not available")
class TestBlueprintCrypto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kernel_js = extract_kernel_js()

    def run_js(self, script):
        wrapper = (
            "const window = { FDIP: {} };\n"
            + self.kernel_js
            + "\nwindow.FDIP.blueprint = { canonicalize: window.FDIP.kernel.canonicalJson, hash: window.FDIP.kernel.hashCanonical };\n"
            + script
        )
        fd, tmp_path = tempfile.mkstemp(suffix=".js", prefix="fdip_crypto_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tf:
                tf.write(wrapper)
            proc = subprocess.run(
                (NODE, tmp_path),
                capture_output=True,
                text=True,
                check=True,
            )
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        return json.loads(proc.stdout)

    def test_sha256_nist_vectors(self):
        vectors = (
            "",
            "abc",
            "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
            "PlayCED - An FDIP Engine (tau = 2pi) \u03c4 \u221e \U0001f680",
        )
        js_hashes = self.run_js(
            "const inputs = " + json.dumps(vectors) + ";\n"
            "console.log(JSON.stringify(inputs.map(s => window.FDIP.kernel.sha256(s))));"
        )
        for text, got in zip(vectors, js_hashes):
            expected = hashlib.sha256(text.encode("utf-8")).hexdigest()
            self.assertEqual(got, expected)

    def test_rfc8785_canonicalization_and_hash_parity(self):
        script = """
        const sample = {
          z: 1,
          a: -0,
          nested: { b: true, a: null, arr: Array.of(3.5, -0, "hello\\nworld", { y: 2, x: 1 }) },
          "\\u00e9": "acute",
          "e\\u0301": "combining"
        };
        const canon = window.FDIP.blueprint.canonicalize(sample);
        const digest = window.FDIP.blueprint.hash(sample);
        let nonFiniteRejected = false;
        try { window.FDIP.blueprint.canonicalize({ bad: NaN }); } catch (e) { nonFiniteRejected = e.code === "NON_FINITE"; }
        let infRejected = false;
        try { window.FDIP.blueprint.canonicalize({ bad: Infinity }); } catch (e) { infRejected = e.code === "NON_FINITE"; }
        console.log(JSON.stringify({ canon, digest, nonFiniteRejected, infRejected }));
        """
        out = self.run_js(script)
        self.assertTrue(out.get("nonFiniteRejected"))
        self.assertTrue(out.get("infRejected"))
        py_digest = hashlib.sha256(out.get("canon").encode("utf-8")).hexdigest()
        self.assertEqual(out.get("digest"), py_digest)
        self.assertIn('"a":0', out.get("canon"))
        self.assertNotIn("-0", out.get("canon"))


if __name__ == "__main__":
    unittest.main()
