"""Contract for GitHub Actions summaries. No real images or credentials."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SecurityReportTests(unittest.TestCase):
    def execute(self, target, event, rows, valid=True):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "input.json"
            summary = Path(tmp) / "summary.md"
            report.write_text(json.dumps({"Results": [
                {"Class": "lang-pkgs", "Vulnerabilities": rows}
            ]} if valid else {}))
            env = dict(os.environ, TARGET=target, GITHUB_EVENT_NAME=event, ARCH="arm64",
                       REVISION="abc", GITHUB_STEP_SUMMARY=str(summary))
            result = subprocess.run([sys.executable, ".github/scripts/report.py", str(report)],
                                    env=env, capture_output=True, text=True)
            return result.returncode, summary.read_text() if summary.exists() else ""

    def test_findings(self):
        finding = dict(Severity="HIGH", VulnerabilityID="example", PkgName="sample",
                       InstalledVersion="1", FixedVersion="2")
        for target, event, expected in [("sorgenti", "pull_request", 1),
                                        ("ui", "push", 0), ("waha", "workflow_dispatch", 0),
                                        ("cloudflared", "schedule", 1)]:
            with self.subTest(target=target):
                status, summary = self.execute(target, event, [finding, finding])
                self.assertEqual(status, expected)
                self.assertIn("Con correzione indicata 1", summary)
                self.assertEqual(summary.count("| HIGH |"), 1)

    def test_no_fix_remains_visible(self):
        status, summary = self.execute("ui", "schedule", [{"Severity": "CRITICAL"}])
        self.assertEqual(status, 0)
        self.assertIn("| CRITICAL |", summary)

    def test_empty_and_missing_inventory(self):
        self.assertEqual(self.execute("ui", "schedule", [])[0], 0)
        self.assertNotEqual(self.execute("ui", "schedule", [], valid=False)[0], 0)
