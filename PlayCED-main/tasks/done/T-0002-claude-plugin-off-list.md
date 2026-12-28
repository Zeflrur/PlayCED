# T-0002 Turned-off plugins can come back (KI-12)
Owner: claude
Status: done
Files: fdip_host.py, plugins/version_history.js, tests/test_ui_plugins.py
Tests: tests.test_ui_plugins
Done when: a plugin switched off stays off when the host starts on a different port
Docs: KNOWN_ISSUES.md (delete KI-12), CHANGELOG.md, FEATURES.md

Goal: store the off list with the install, not in one browser address. Reproduce first, then fix.
Must not touch: core/ and the golden record.
