"""Verifica la procedura senza leggere configurazioni o avviare servizi."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.script = self.root / "install.py"
        shutil.copyfile(ROOT / "install.py", self.script)
        (self.root / "personal").mkdir()
        for file in (ROOT / "personal").glob("*.yaml"):
            shutil.copyfile(file, self.root / "personal" / file.name)
        for folder in ("ui", "assets"):
            (self.root / folder).mkdir()

    def test_confirmation(self):
        class DockerCalled(Exception):
            pass

        for mode in ([], ["--local"]):
            for args, tty, answer, proceed in [
                ([], True, "", False), ([], True, "n", False),
                ([], True, "ok", False), ([], True, EOFError, False),
                ([], True, KeyboardInterrupt, False), ([], False, "s", False),
                ([], True, "s", True), ([], True, " S ", True),
                (["--check"], False, None, True), (["--help"], False, None, False),
            ]:
                with self.subTest(mode=mode, args=args, tty=tty, answer=answer), \
                     patch.object(sys, "argv", [str(self.script)] + mode + args), \
                     patch("sys.stdin.isatty", return_value=tty), \
                     patch("builtins.input", side_effect=[answer]) as ask, \
                     patch("subprocess.run", side_effect=DockerCalled), \
                     contextlib.redirect_stdout(io.StringIO()) as output:
                    with self.assertRaises(DockerCalled if proceed else SystemExit):
                        runpy.run_path(str(self.script), run_name="__main__")
                    self.assertEqual(ask.call_count, int(tty and not args))
                    self.assertEqual("Avvertenze per TESWA" in output.getvalue(), ask.called)
                    self.assertFalse(list((self.root / "personal").glob(".env*")))

    def test_check_does_not_update_waha(self):
        for mode in ([], ["--local"]):
            with self.subTest(mode=mode), patch.object(sys, "argv", ["install.py", "--check"] + mode):
                config = self.root / "personal" / (".env.local" if mode else ".env")
                original = f"PERSONAL_WAHA_KEY={secrets.token_hex(32)}\nPERSONAL_WAHA_TAG=previous\n"
                config.write_text(original)
                info = ["28.0.0", "arm64"] if mode else ["amd64"]
                with patch("subprocess.check_output", side_effect=info), \
                     patch("subprocess.run") as calls, \
                     patch("builtins.input", side_effect=AssertionError), \
                     contextlib.redirect_stdout(io.StringIO()):
                    app = runpy.run_path(str(self.script))
                    with patch.dict(app["main"].__globals__, verify=lambda old: None):
                        app["main"]()
                self.assertEqual(config.read_text(), original)
                self.assertEqual([c.args[0][-1] for c in calls.call_args_list],
                                 ["version", "--version", "ps"])

    def test_waha_tag(self):
        tag = runpy.run_path(str(self.script))["waha_tag"]
        for arch in ("aarch64", "arm64"):
            self.assertEqual(tag(arch), "arm")
        for arch in ("x86_64", "amd64"):
            self.assertEqual(tag(arch), "latest")
        with self.assertRaises(SystemExit):
            tag("armv7")

    def test_failed_pull_keeps_old_settings(self):
        for mode in ([], ["--local"]):
            with self.subTest(mode=mode), patch.object(sys, "argv", ["install.py"] + mode):
                app = runpy.run_path(str(self.script))
                config = app["CONFIG"]
                config.write_text("previous")
                failure = subprocess.CalledProcessError(1, ["docker", "compose", "pull"])
                with patch("subprocess.run", side_effect=[None, failure]), \
                     self.assertRaisesRegex(SystemExit, "Download di WAHA fallito"):
                    app["save"]({"PERSONAL_WAHA_TAG": "arm"})
                self.assertEqual(config.read_text(), "previous")
                self.assertFalse([p for p in config.parent.glob(".env.*")
                                  if p.name != ".env.local"])

    def test_ui_pull_failure_keeps_configuration(self):
        app = runpy.run_path(str(self.script))
        config = app["CONFIG"]
        config.write_text("original")
        failure = subprocess.CalledProcessError(1, ["docker", "compose", "pull"])
        with patch("subprocess.run", side_effect=[None, failure]) as calls:
            with self.assertRaisesRegex(SystemExit, "ghcr.io"):
                app["save"]({"PERSONAL_UI_IMAGE": app["UI_IMAGE"]})
            self.assertEqual(calls.call_args.args[0][-4:], ["pull", "--policy", "always", "ui"])
        self.assertEqual(config.read_text(), "original")

    def test_compose(self):
        for mode in ([], ["--local"]):
            with self.subTest(mode=mode), patch.object(sys, "argv", ["install.py"] + mode):
                app = runpy.run_path(str(self.script))
                settings = dict(PERSONAL_UI_IMAGE=app["UI_IMAGE"], PERSONAL_WAHA_KEY=secrets.token_hex(32),
                                PERSONAL_WAHA_TAG="test")
                if mode:
                    settings.update(PERSONAL_PASSWORD=secrets.token_hex(24))
                else:
                    settings.update(PERSONAL_HOST="auto.example.org",
                                    PERSONAL_EMAIL="demo@example.org", PERSONAL_TEAM="demo",
                                    PERSONAL_AUD=secrets.token_hex(32),
                                    PERSONAL_TUNNEL_TOKEN="example")
                # Run real Compose validation without pulling images in unit tests.
                run = subprocess.run
                def run_offline(cmd, **kwargs):
                    if "pull" in cmd:
                        self.assertEqual(cmd[-4:-1], ["pull", "--policy", "always"])
                        return subprocess.CompletedProcess(cmd, 0)
                    return run(cmd, **kwargs)

                with patch("subprocess.run", side_effect=run_offline) as calls:
                    app["save"](settings)
                self.assertEqual(calls.call_count, 3)
                self.assertEqual([x.args[0][-1] for x in calls.call_args_list[1:]], ["ui", "waha"])
                self.assertIn("config", calls.call_args_list[0].args[0])
                self.assertIn("pull", calls.call_args_list[1].args[0])
                config = app["CONFIG"]
                self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o600)
                data = json.loads(subprocess.check_output([
                    "docker", "compose", "--env-file", str(config), "-f",
                    str(config.parent / app["MANIFEST"]), "config", "--format", "json"
                ], env={k: v for k, v in os.environ.items()
                        if not k.startswith(("PERSONAL_", "COMPOSE_"))}))
                self.assertEqual(data["name"], app["PROJECT"])
                services = data["services"]
                self.assertEqual(services["ui"]["image"], app["UI_IMAGE"])
                self.assertEqual(services["ui"]["pull_policy"], "missing")
                self.assertFalse(services["waha"].get("ports"))
                for service in ("ui", "waha"):
                    self.assertTrue(services[service]["environment"]["WAHA_API_KEY"]
                                    == settings["PERSONAL_WAHA_KEY"])
                if mode:
                    self.assertEqual(set(services), {"ui", "waha"})
                    self.assertEqual([p["host_ip"] for p in services["ui"]["ports"]],
                                     ["127.0.0.1"])
                else:
                    self.assertEqual(set(services), {"ui", "waha", "cloudflared"})
                    self.assertTrue(all(not s.get("ports") for s in services.values()))
                    self.assertFalse(set(services["waha"]["networks"]) &
                                     set(services["cloudflared"]["networks"]))
