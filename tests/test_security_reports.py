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
            if target == "waha":
                self.assertNotIn("::warning::", result.stdout)
            return result.returncode, summary.read_text() if summary.exists() else ""

    def test_findings(self):
        finding = dict(Severity="HIGH", VulnerabilityID="example", PkgName="sample",
                       InstalledVersion="1", FixedVersion="2")
        for target, event, expected in [("sorgenti", "pull_request", 1),
                                        ("ui", "push", 1), ("waha", "workflow_dispatch", 0),
                                        ("cloudflared", "schedule", 1)]:
            with self.subTest(target=target):
                status, summary = self.execute(target, event, [finding, finding])
                self.assertEqual(status, expected)
                self.assertIn("Con correzione indicata 1", summary)
                self.assertEqual(summary.count("| HIGH |"), 1)

    def test_notification_rules(self):
        for event in ("schedule", "workflow_dispatch", "push", "pull_request"):
            for severity in ("HIGH", "CRITICAL"):
                for fix in ("", "2"):
                    finding = dict(Severity=severity, FixedVersion=fix)
                    for target, expected in (("ui-ghcr", 1), ("ui", 1), ("waha", 0),
                                             ("cloudflared", int(bool(fix))),
                                             ("sorgenti", int(bool(fix)))):
                        with self.subTest(event=event, target=target, severity=severity, fix=fix):
                            status, summary = self.execute(target, event, [finding])
                            self.assertEqual(status, expected)
                            self.assertIn(f"| {severity} |", summary)
                            self.assertEqual("Solo report informativo" in summary, target == "waha")

    def test_waha_scan_errors_are_visible(self):
        self.assertNotEqual(self.execute("waha", "schedule", [], valid=False)[0], 0)

    def test_empty_and_missing_inventory(self):
        self.assertEqual(self.execute("ui", "schedule", [])[0], 0)
        self.assertNotEqual(self.execute("ui", "schedule", [], valid=False)[0], 0)
