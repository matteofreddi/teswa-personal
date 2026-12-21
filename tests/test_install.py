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

    def test_compose(self):
        for mode in ([], ["--local"]):
            with self.subTest(mode=mode), patch.object(sys, "argv", ["install.py"] + mode):
                app = runpy.run_path(str(self.script))
                settings = dict(PERSONAL_WAHA_KEY=secrets.token_hex(32),
                                PERSONAL_WAHA_TAG="test")
                if mode:
                    settings.update(PERSONAL_PASSWORD=secrets.token_hex(24))
                else:
                    settings.update(PERSONAL_HOST="auto.example.org",
                                    PERSONAL_EMAIL="demo@example.org", PERSONAL_TEAM="demo",
                                    PERSONAL_AUD=secrets.token_hex(32),
                                    PERSONAL_TUNNEL_TOKEN="example")
                app["save"](settings)
                config = app["CONFIG"]
                self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o600)
                data = json.loads(subprocess.check_output([
                    "docker", "compose", "--env-file", str(config), "-f",
                    str(config.parent / app["MANIFEST"]), "config", "--format", "json"
                ], env={k: v for k, v in os.environ.items()
                        if not k.startswith(("PERSONAL_", "COMPOSE_"))}))
                self.assertEqual(data["name"], app["PROJECT"])
                services = data["services"]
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
