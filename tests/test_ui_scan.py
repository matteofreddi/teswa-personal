"""Offline checks for the distributed UI scan. Never contact Docker or GHCR."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class UiScanTests(unittest.TestCase):
    def scan(self, arch, ref, wrong=False):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp).resolve()
            (root / "install.py").write_text(f"UI_IMAGE = {ref!r}\nraise RuntimeError()\n")
            for name, script in {
                "docker": """
echo "$@" >> "$SOURCE/calls"
case "$*" in
  "pull --platform linux/$ARCH $REF") ;;
  *Architecture*) echo "$ARCH" ;;
  *RepoDigests*) echo "$REF" ;;
  *Id*) echo test-id ;;
  *) exit 9 ;;
esac
""",
                "trivy": """
echo "$@" >> "$SOURCE/calls"
echo '{"Metadata":{"ImageID":"test-id"},"Results":[{"Class":"os-pkgs"}]}' > "$SOURCE/trivy.json"
"""
            }.items():
                tool = root / name
                if wrong and name == "trivy":
                    script = script.replace("test-id", "other-id")
                tool.write_text("#!/bin/sh\n" + script)
                tool.chmod(0o700)
            env = dict(os.environ, TARGET="ui-ghcr", ARCH=arch, REF=ref,
                       SOURCE=str(root), RUNNER_TEMP=str(root), GITHUB_EVENT_NAME="schedule",
                       GITHUB_WORKSPACE=str(Path.cwd()), GITHUB_STEP_SUMMARY=str(root / "summary"),
                       PATH=str(root) + os.pathsep + os.environ["PATH"])
            result = subprocess.run(["bash", ".github/scripts/trivy.sh"], env=env,
                                    capture_output=True, text=True)
            calls = root / "calls"
            return result, calls.read_text() if calls.exists() else ""

    def test_digest_only(self):
        ref = "ghcr.io/example/teswa-personal-ui@sha256:" + "a" * 64
        for arch in ("arm64", "amd64"):
            result, calls = self.scan(arch, ref)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"pull --platform linux/{arch} {ref}", calls)
            self.assertNotIn("build", calls)
            self.assertTrue(calls.strip().endswith(ref))
        self.assertNotEqual(self.scan("arm64", ref, wrong=True)[0].returncode, 0)

    def test_reject_mutable_tag(self):
        result, calls = self.scan("arm64", "ghcr.io/example/teswa-personal-ui:latest")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(calls, "")
