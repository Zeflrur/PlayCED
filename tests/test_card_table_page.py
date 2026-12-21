# SPDX-License-Identifier: AGPL-3.0-or-later
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import card_table as ct  # noqa: E402
import card_table_page as page  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


class PageServerTest(unittest.TestCase):
    def setUp(self):
        self.bundles = tempfile.TemporaryDirectory()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), page.make_handler(ROOT, self.bundles.name))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.port = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.bundles.cleanup()

    def call(self, method, path, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request(method, path, headers=headers or {})
        response = conn.getresponse()
        body = response.read()
        conn.close()
        return response.status, body

    def test_state_has_stacks_meter_and_version(self):
        status, body = self.call("GET", "/api/state")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(data["version"], ct.version())
        ids = {c["id"]: c for c in data["cards"]}
        self.assertEqual(ids["T-0001"]["status"], "open")
        self.assertEqual(ids["T-0002"]["status"], "done")
        self.assertIn("README.md", ids["T-0001"]["files"])
        self.assertIn("points", data["meter"])

    def test_bundle_returns_the_prompt_and_files(self):
        status, body = self.call("GET", "/api/bundle/T-0001")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertIn("Change only these files: README.md, FEATURES.md", data["prompt"])
        self.assertTrue(os.path.isfile(os.path.join(data["folder"], "files", "README.md")))

    def test_unknown_and_malformed_ids_are_refused(self):
        self.assertEqual(self.call("GET", "/api/bundle/T-9999")[0], 404)
        self.assertEqual(self.call("GET", "/api/bundle/..%2Fsecret")[0], 404)
        self.assertEqual(self.call("POST", "/api/open/not-a-card")[0], 404)

    def test_requests_from_other_sites_are_refused(self):
        self.assertEqual(self.call("GET", "/api/state", {"Host": "evil.example"})[0], 403)
        self.assertEqual(self.call("GET", "/api/state", {"Host": "127.0.0.1:%d" % self.port, "Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.call("POST", "/api/open/T-0001", {"Host": "rebind.example"})[0], 403)

    def test_open_needs_a_prepared_bundle(self):
        with mock.patch.dict(os.environ, {"FDIP_NO_BROWSER": "1"}):
            self.assertEqual(self.call("POST", "/api/open/T-0001")[0], 404)
            self.call("GET", "/api/bundle/T-0001")
            self.assertEqual(self.call("POST", "/api/open/T-0001")[0], 200)


@unittest.skipIf(sync_playwright is None, "playwright not installed")
class PageScreenTest(unittest.TestCase):
    def test_click_a_card_and_prepare_its_bundle(self):
        with tempfile.TemporaryDirectory() as bundles:
            server = ThreadingHTTPServer(("127.0.0.1", 0), page.make_handler(ROOT, bundles))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch()
                    tab = browser.new_page(viewport={"width": 1100, "height": 800})
                    tab.goto("http://127.0.0.1:%d/" % server.server_address[1])
                    tab.wait_for_selector(".card")
                    self.assertGreaterEqual(tab.locator(".stack").count(), 2)
                    tab.click(".card[data-id='T-0001']")
                    self.assertIn("README.md", tab.inner_text("#detail"))
                    tab.click("#prep")
                    tab.wait_for_selector("#pr")
                    self.assertIn("T-0001", tab.inner_text("#pr"))
                    browser.close()
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
