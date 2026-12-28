# SPDX-License-Identifier: AGPL-3.0-or-later
"""The tool that finds AI models in chat exports: what it reads, what it never writes, and who may call the record complete."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

from tests._kernel_test_util import ROOT

sys.path.insert(0, os.path.join(ROOT, "tools"))

import check_docs  # noqa: E402
import find_models  # noqa: E402

TREE = [{"title": "Secret title one", "create_time": 1764400000.5, "mapping": {"a": {"message": {"author": {"role": "user"}, "content": {"parts": ["my fdip sandbox"]}, "metadata": {}}},
         "b": {"message": {"author": {"role": "assistant"}, "create_time": 1764500000, "content": {"parts": ["private words"]}, "metadata": {"model_slug": "gpt-5-1"}}}}},
        {"title": "Cooking", "create_time": 1764400000, "mapping": {"b": {"message": {"content": {"parts": ["soup"]}, "metadata": {"model_slug": "gpt-4o"}}}}}]
FLAT = [{"name": "PlayCED plan", "created_at": "2026-11-29T10:00:00Z", "chat_messages": [{"sender": "human", "text": "private words", "created_at": "2026-11-30T10:00:00Z"}]}]
LINES = [{"type": "user", "timestamp": "2026-12-01T09:00:00Z", "message": {"content": "PlayCED"}}, {"type": "assistant", "timestamp": "2026-12-02T09:00:00Z", "message": {"model": "claude-test-1", "content": "private words"}}, {"message": {"model": "<synthetic>"}}]


class FindModelsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root, self.chats = os.path.join(tmp.name, "root"), os.path.join(tmp.name, "chats")
        os.makedirs(os.path.join(self.root, "data"))
        os.makedirs(self.chats)
        shutil.copy(os.path.join(ROOT, "data", "citations.json"), os.path.join(self.root, "data"))
        data = find_models.read(self.root)
        data.update(outside=[], record={"complete": False, "confirmed": None, "missing": ["one", "two"]})
        find_models.write(self.root, data)
        with zipfile.ZipFile(os.path.join(self.chats, "export.zip"), "w") as z:
            z.writestr("conversations.json", json.dumps(TREE))
        for name, text in (("flat.json", json.dumps(FLAT)), ("lines.jsonl", "\n".join(map(json.dumps, LINES)) + "\nbroken"), ("broken.json", "{")):
            with open(os.path.join(self.chats, name), "w", encoding="utf-8") as f:
                f.write(text)

    def run_tool(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            find_models.main(list(argv), self.root)
        return out.getvalue(), find_models.read(self.root)

    def test_it_finds_the_models_and_writes_nothing_else(self):
        out, data = self.run_tool(self.chats)
        self.assertIn("3 chats, 1 of them name no model", out)
        self.assertEqual(data["outside"], [], "looking writes nothing")
        self.assertNotIn("gpt-4o", out, "a chat about something else does not count")
        for _ in range(2):
            out, data = self.run_tool(self.chats, "--add")
        self.assertEqual(data["outside"], [{"model": "claude-test-1", "maker": "Anthropic", "from": "2026-12-01", "to": "2026-12-02", "chats": 1, "how": "read from a chat export"},
                                           {"model": "gpt-5-1", "maker": "OpenAI", "from": "2025-11-29", "to": "2025-11-30", "chats": 1, "how": "read from a chat export"}])
        with open(os.path.join(self.root, "data", "citations.json"), encoding="utf-8") as f:
            text = f.read()
        for private in ("Secret title", "private words", "fdip sandbox"):
            self.assertNotIn(private, text)
        self.assertIn("gpt-4o", self.run_tool(self.chats, "--all")[0])

    def test_only_an_empty_list_of_questions_can_be_complete(self):
        self.assertEqual(len(check_docs.check_record(self.root)), 2)
        with self.assertRaises(SystemExit):
            self.run_tool("--complete")
        self.run_tool("--answered", "1")
        self.assertEqual(self.run_tool("--answered", "1")[1]["record"]["missing"], [])
        self.assertEqual(len(check_docs.check_record(self.root)), 1, "no questions left is not yet a yes")
        self.run_tool("--complete")
        self.assertEqual(check_docs.check_record(self.root), [])
        self.run_tool("--open", "another one")
        self.assertEqual(len(check_docs.check_record(self.root)), 1)

    def test_a_note_of_what_zeflrur_knows(self):
        entry = self.run_tool("--note", "Gemini, version not known", "--did", "First sketches", "--from", "2026-10-01")[1]["outside"][0]
        self.assertEqual((entry["maker"], entry["how"], entry["did"]), ("Google", "said by Zeflrur", "First sketches"))
        for wrong in (("--note", "X"), ("--note", "Gemini", "--did", "x", "--from", "soon"), ("--answered", "9"), ("--nonsense",), ("/not/there",)):
            with self.assertRaises(SystemExit):
                self.run_tool(*wrong)


if __name__ == "__main__":
    unittest.main()
