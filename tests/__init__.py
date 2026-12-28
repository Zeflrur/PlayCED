# Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
# SPDX-License-Identifier: AGPL-3.0-or-later

# Keep the tests away from a developer's real list of switched-off plugins, and from what they have saved.
import atexit
import os
import shutil
import tempfile

_ISOLATED = tempfile.mkdtemp(prefix="fdip_tests_")
os.environ["FDIP_DISABLED_FILE"] = os.path.join(_ISOLATED, "disabled.json")
os.environ["FDIP_DATA_DIR"] = os.path.join(_ISOLATED, "data")
atexit.register(shutil.rmtree, _ISOLATED, True)
