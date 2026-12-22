"""Offline regression tests. No real credentials, volumes or Docker context."""
import contextlib
import io
import json
import re
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import assisted as ai


class AssistedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        with patch.object(sys, "argv", ["install.py", "--local"]):
            self.w = SimpleNamespace(**runpy.run_path("install.py"))
        self.w.CONFIG = self.root / ".env.local"
        self.w.ROOT = self.root
        self.secret = "private-" + "x" * 24
        self.old = {"PERSONAL_WAHA_KEY": "a" * 64, "PERSONAL_PASSWORD": self.secret,
                    "PERSONAL_WAHA_TAG": "arm"}
        self.config = self.root / "setup.json"
        self.cloud = dict(host="auto.example.net", email="owner@example.net",
                          team="demo", audience="a" * 64)

    def invoke(self, action, ok=True, **extra):
        args = dict.fromkeys(("doctor", "plan", "auto", "check", "backup", "update",
                              "rollback", "config"), None)
        args.update({action: True}, json=True, **extra)
        out, err = io.StringIO(), io.StringIO()
        err.isatty = lambda: True
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            if ok:
                ai.run(self.w, SimpleNamespace(**args))
            else:
                with self.assertRaises(SystemExit):
                    ai.run(self.w, SimpleNamespace(**args))
        self.assertNotIn(self.secret, out.getvalue() + err.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(report["ok"], ok)
        return report

    def test_reported_release_matches_changelog(self):
        changelog = (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text()
        latest = re.search(r"^## (\d+\.\d+\.\d+)$", changelog, re.MULTILINE)
        self.assertIsNotNone(latest)
        self.assertEqual(ai.VERSION, latest.group(1))

    def test_plan_and_doctor_read_only(self):
        for action in ("plan", "doctor"):
            with patch.object(ai, "docker", side_effect=["v2.35.0", "linux aarch64 28.1", "", ""]) as docker, \
                 patch("subprocess.run"), patch("builtins.input", side_effect=AssertionError):
                r = self.invoke(action)
                self.assertEqual(r["waha_tag"], "arm")
                self.assertEqual([x.args[0] for x in docker.call_args_list],
                                 ["compose", "info", "volume", "ps"])
                self.assertFalse(list(self.root.iterdir()))

    def test_ui_plan(self):
        for build in (False, True):
            with patch.object(ai, "prerequisites", return_value=({}, "latest")):
                plan = self.invoke("plan", build_ui=build)
                self.assertIn("build_ui" if build else "pull_ui", plan["steps"])
                if build:
                    self.assertEqual(plan["ui_image"], self.w.PROJECT + "-ui")
                else:
                    self.assertRegex(plan["ui_image"], r"^ghcr.io/.+@sha256:[0-9a-f]{64}$")

    def test_block_existing_volume_without_config(self):
        with patch.object(ai, "docker", side_effect=["v5.1.0", "linux amd64 29", self.w.PROJECT + "_sessions"]), \
             patch("subprocess.run"):
            self.assertEqual(self.invoke("auto", False)["error"], "existing_volumes")

    def test_versions(self):
        for values, code in [(["v2.23.1"], "compose_too_old"),
                             (["2.26.1", "linux arm64 27"], "engine_too_old"),
                             (["2.26.1", "linux ppc 28"], "unsupported_arch")]:
            with patch.object(ai, "docker", side_effect=values):
                self.assertEqual(self.invoke("doctor", False)["error"], code)

    def test_config_allowlist(self):
        self.w.LOCAL = False
        self.config.write_text(json.dumps(self.cloud))
        self.assertEqual(ai.parse_config(self.w, self.config)["PERSONAL_HOST"], self.cloud["host"])
        for bad in [dict(token=self.secret), dict(host="bad/path"), dict(team=""), dict(audience="bad")]:
            self.config.write_text(json.dumps({**self.cloud, **bad}))
            self.assertEqual(self.invoke("plan", False, config=self.config)["error"], "invalid_config")

    def test_no_interactive_bypass_or_overwrite(self):
        with patch.object(ai, "prerequisites", return_value=({}, "arm")), \
             patch("sys.stdin.isatty", return_value=False):
            self.assertEqual(self.invoke("auto", False)["error"], "interactive_required")
        with patch.object(ai, "prerequisites", return_value=(self.old, "arm")):
            self.assertEqual(self.invoke("auto", False)["error"], "already_configured")

    def test_cloud_requires_access_confirmation(self):
        self.w.LOCAL = False
        with patch.object(ai, "prerequisites", return_value=({}, "arm")), \
             patch.object(self.w, "confirm_warnings"), patch.object(self.w, "configure", return_value={}), \
             patch("sys.stdin.isatty", return_value=True), \
             patch("builtins.input", return_value="n"), patch.object(self.w, "save") as save:
            self.assertEqual(self.invoke("auto", False)["error"], "access_not_confirmed")
            save.assert_not_called()

    def test_error_redaction(self):
        with patch.object(ai, "docker", side_effect=subprocess.CalledProcessError(
                1, [self.secret], output=self.secret, stderr=self.secret)):
            self.assertEqual(self.invoke("doctor", False)["stage"], "compose")

    def test_unsafe_config(self):
        self.w.CONFIG.write_text(self.secret)
        self.w.CONFIG.chmod(0o644)
        with self.assertRaisesRegex(ai.Stop, "unsafe_permissions"):
            ai.settings(self.w)
        link = self.root / "link"
        link.symlink_to(self.w.CONFIG)
        with self.assertRaises(ai.Stop):
            ai.private(link)

    def test_backup_integrity_and_owner(self):
        self.w.CONFIG.write_text("".join(f"{k}={v}\n" for k, v in self.old.items()))
        self.w.CONFIG.chmod(0o600)
        def fake(*args, **kwargs):
            if args[0] == "run":
                self.assertIn("none", args)
                self.assertEqual(sum("readonly" in a for a in args), 2)
                kwargs["output"].write(b"test archive")
            return "sha256:" + "f" * 64
        with patch.object(ai, "prerequisites", return_value=(self.old, "arm")), \
             patch.object(ai, "verify_owner"), patch("pathlib.Path.home", return_value=self.root), \
             patch.object(ai, "docker", side_effect=fake), \
             patch.object(self.w, "compose") as compose:
            key = self.invoke("backup")["backup"]
            folder = ai.snapshot_root(self.w) / key
            self.assertEqual((folder / "config").stat().st_mode & 0o777, 0o600)
            with self.assertRaisesRegex(ai.Stop, "invalid_backup_id"):
                ai.restore(self.w, "../escape", self.old)
            with self.assertRaisesRegex(ai.Stop, "different_owner"):
                ai.restore(self.w, key, dict(self.old, PERSONAL_WAHA_KEY="b" * 64))
            (folder / "volumes.tar.gz").write_bytes(b"corrupt")
            with self.assertRaisesRegex(ai.Stop, "damaged_backup"):
                ai.restore(self.w, key, self.old)
            compose.assert_not_called()

    def test_session_loss_is_not_success(self):
        with patch.object(self.w, "verify"), patch.object(ai, "session", return_value="SCAN_QR_CODE"), \
             patch("time.sleep"):
            with self.assertRaisesRegex(ai.Stop, "session_not_ready"):
                ai.check(self.w, self.old, {}, "WORKING")

    def test_cloud_auto_with_nonsecret_preset(self):
        self.w.LOCAL = False
        self.config.write_text(json.dumps(self.cloud))
        with patch.object(ai, "prerequisites", return_value=({}, "latest")), \
             patch.object(self.w, "confirm_warnings") as confirm, \
             patch("sys.stdin.isatty", return_value=True), \
             patch("builtins.input", side_effect=["s", "s", ""]), \
             patch.object(self.w, "tunnel_token", return_value=self.secret), \
             patch.object(self.w, "features", return_value={"PERSONAL_WAHA_TAG": "latest"}), \
             patch.object(self.w, "save") as save, patch.object(self.w, "compose") as compose, \
             patch.object(self.w, "verify") as verify, patch.object(ai, "session", return_value="UNPAIRED"):
            result = self.invoke("auto", config=self.config)
            confirm.assert_called_once()
            self.assertEqual(save.call_args.args[0]["PERSONAL_AUD"], self.cloud["audience"])
            self.assertTrue(save.call_args.args[0]["PERSONAL_TUNNEL_TOKEN"] == self.secret)
            self.assertEqual(save.call_args.args[0]["PERSONAL_UI_IMAGE"], self.w.UI_IMAGE)
            self.assertIn("--no-build", compose.call_args.args)
            self.assertIn("up", compose.call_args.args)
            verify.assert_called_once()
            self.assertEqual(result["next"], "pair_in_browser")

    def test_update_backup_failure_prevents_changes(self):
        with patch.object(ai, "prerequisites", return_value=(self.old, "arm")), \
             patch.object(self.w, "confirm_warnings"), patch("sys.stdin.isatty", return_value=True), \
             patch("builtins.input", return_value="s"), patch.object(self.w, "save") as save, \
             patch.object(ai, "session", return_value="WORKING"), \
             patch.object(ai, "verify_owner"), patch.object(ai, "backup", side_effect=OSError(self.secret)):
            result = self.invoke("update", False)
            self.assertEqual(result["stage"], "backup")
            save.assert_not_called()

    def test_owner_mismatch_blocks_update_without_exposing_key(self):
        with patch.object(ai, "prerequisites", return_value=(self.old, "arm")), \
             patch("subprocess.run", return_value=subprocess.CompletedProcess([], 42)) as run, \
             patch.object(ai, "backup") as backup:
            report = self.invoke("update", False)
            self.assertEqual(report["error"], "different_owner_or_installation")
            self.assertFalse(self.old["PERSONAL_WAHA_KEY"] in str(run.call_args.args))
            backup.assert_not_called()
