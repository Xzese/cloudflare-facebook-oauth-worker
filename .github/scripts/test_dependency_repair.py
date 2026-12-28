import json
import os
import unittest
from unittest.mock import patch

from dependency_repair import diagnostics, make_patch


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.sources = {"tsconfig.json": '{"compilerOptions":{"target":"ES2022","strict":true}}\n',
                        ".oxfmtrc.json": '{"printWidth":100,"ignorePatterns":[]}\n'}
        self.edit = {"file": "tsconfig.json", "setting": "target", "value": "ES2024"}

    def test_target_change(self):
        diff = make_patch(self.edit, self.sources)
        self.assertIn("+++ b/tsconfig.json", diff)
        self.assertIn('"target":"ES2024"', diff)

    def test_forbidden_edits(self):
        for changes in ({"file": "src/access.ts"}, {"file": ".github/workflows/ci.yml"},
                        {"setting": "strict", "value": "false"}, {"value": "ES2022"},
                        {"setting": "noCheck", "value": "true"},
                        {"file": ".oxfmtrc.json", "setting": "ignorePatterns", "value": "src"}):
            with self.assertRaises((KeyError, ValueError)):
                make_patch({**self.edit, **changes}, self.sources)

    @patch.dict(os.environ, GITHUB_REPOSITORY="owner/repo")
    @patch("subprocess.check_output")
    def test_diagnostics(self, api):
        jobs = json.dumps({"jobs": [{"name": "ci", "id": 1, "conclusion": "failure"}]})
        api.side_effect = [jobs, "npm error code ECONNRESET", jobs, "noise\nerror TS5023: unknown option"]
        self.assertEqual(diagnostics(10), "")
        self.assertEqual(diagnostics(10), "error TS5023: unknown option")
