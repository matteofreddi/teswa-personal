"""TESWA Personal CLI. Only explicitly selected fields reach the JSON response."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import time

VERSION = "1.1.1"
SNAPSHOT = r"[0-9]{8}-[0-9]{6}-[a-f0-9]{8}"


class Stop(Exception):
    """Stable error code, never a command, field value or raw exception."""


def require(condition, code):
    if not condition:
        raise Stop(code)


def docker(*args, output=subprocess.PIPE, timeout=60):
    result = subprocess.run(["docker", *args], check=True, stdin=subprocess.DEVNULL,
                            stdout=output, stderr=subprocess.PIPE, timeout=timeout)
    if output == subprocess.PIPE:
        return result.stdout.decode().strip()


def private(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & 0o077, "unsafe_permissions")
    return path.read_bytes()


def parse_config(w, path):
    if path is None:
        return {}
    require(not w.LOCAL, "config_cloud_only")
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        raise Stop("invalid_config") from None
    fields = {"host": w.HOST, "email": rf"[a-z0-9._%+-]+@{w.HOST}",
              "team": w.LABEL, "audience": "[0-9a-f]{64}"}
    require(isinstance(data, dict) and data.keys() == fields.keys(), "invalid_config")
    for key, pattern in fields.items():
        value = data[key]
        require(isinstance(value, str) and len(value) <= 253 and
                re.fullmatch(pattern, value) and value != "example.org"
                and not value.endswith(".example.org"), "invalid_config")
    return {"PERSONAL_" + ("AUD" if k == "audience" else k.upper()): v
            for k, v in data.items()}


def settings(w):
    if not w.CONFIG.exists() and not w.CONFIG.is_symlink():
        return {}
    data = dict(line.split("=", 1) for line in private(w.CONFIG).decode().splitlines()
                if "=" in line)
    require(re.fullmatch("[a-f0-9]{64}", data.get("PERSONAL_WAHA_KEY", "")),
            "incomplete_config")
    return data


def prerequisites(w, report):
    report["stage"] = "compose"
    version = docker("compose", "version", "--short")
    match = re.match(r"v?(\d+)\.(\d+)", version)
    require(match and tuple(map(int, match.groups())) >= (2, 24), "compose_too_old")
    report["stage"] = "docker"
    info = docker("info", "--format", "{{.OSType}} {{.Architecture}} {{.ServerVersion}}")
    system, arch, engine = info.split()
    require(system == "linux", "linux_containers_required")
    require(int(engine.split(".")[0]) >= (28 if w.LOCAL else 25), "engine_too_old")
    require(arch in ("arm64", "aarch64", "amd64", "x86_64"), "unsupported_arch")
    tag = w.waha_tag(arch)
    report.update(architecture=arch, waha_tag=tag, engine_major=int(engine.split(".")[0]))
    report["stage"] = "curl"
    subprocess.run(["curl", "-q", "--version"], check=True, capture_output=True, timeout=10)
    report["stage"] = "configuration"
    old = settings(w)
    volumes = set(docker("volume", "ls", "--format", "{{.Name}}").splitlines())
    expected = {w.PROJECT + suffix for suffix in ("_sessions", "_media")}
    present = volumes & expected
    report.update(configured=bool(old), volumes=len(present))
    if not old:
        require(not present, "existing_volumes")
        require(not docker("ps", "-aq", "--filter",
                           "label=com.docker.compose.project=" + w.PROJECT), "existing_project")
    else:
        require(present == expected, "missing_volumes")
    return old, tag


def verify_owner(w, current):
    # A different checkout may point at an installation with the same project name.
    # Compare locally inside the running UI, without exposing values in argv or logs.
    expected = {"WAHA_API_KEY": current["PERSONAL_WAHA_KEY"]}
    if not w.LOCAL:
        for name in ("PERSONAL_EMAIL", "PERSONAL_HOST", "PERSONAL_TEAM", "PERSONAL_AUD"):
            key = name.replace("PERSONAL_TEAM", "ACCESS_TEAM").replace("PERSONAL_AUD", "ACCESS_AUD")
            require(current.get(name), "incomplete_config")
            expected[key] = current[name]
    result = subprocess.run(
        ["docker", "exec", "-i", w.PROJECT + "-ui-1", "node", "-e", """
          const expected = JSON.parse(require("fs").readFileSync(0, "utf8"));
          const matches = Object.entries(expected).every(([k,v]) => process.env[k] === v);
          process.exit(matches ? 0 : 42);
        """], input=json.dumps(expected).encode(), capture_output=True, timeout=15)
    require(result.returncode != 42, "different_owner_or_installation")
    require(result.returncode == 0, "ui_unavailable")


def snapshot_root(w):
    return Path.home() / ".teswa-backups" / w.PROJECT


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def services(w):
    return ("ui", "waha") if w.LOCAL else ("ui", "waha", "cloudflared")


def image_name(w, service, key):
    return w.PROJECT + "-restore-" + service + ":" + key


def backup(w):
    key = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(4)
    root = snapshot_root(w)
    for folder in (root.parent, root):
        folder.mkdir(mode=0o700, exist_ok=True)
        info = folder.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
                and not info.st_mode & 0o077, "unsafe_permissions")
    target = root / key
    target.mkdir(mode=0o700)
    images = {}
    for service in services(w):
        container = f"{w.PROJECT}-{service}-1"
        image = docker("inspect", "-f", "{{.Image}}", container)
        require(re.fullmatch("sha256:[a-f0-9]{64}", image), "unknown_image")
        docker("image", "tag", image, image_name(w, service, key))
        images[service] = image
    (target / "config").write_bytes(private(w.CONFIG))
    volumes = target / "volumes.tar.gz"
    with volumes.open("xb") as out:
        docker("run", "--rm", "--network", "none", "--read-only", "--user", "0",
               "--mount", f"type=volume,source={w.PROJECT}_sessions,target=/data/sessions,readonly",
               "--mount", f"type=volume,source={w.PROJECT}_media,target=/data/media,readonly",
               "--entrypoint", "tar", images["ui"], "-czf", "-", "-C", "/data",
               "sessions", "media", output=out, timeout=1800)
    require(volumes.stat().st_size > 0, "empty_backup")
    meta = {"images": images, "config": hash_file(target / "config"),
            "volumes": hash_file(volumes)}
    (target / "manifest.json").write_text(json.dumps(meta))
    return key


def restore(w, key, old):
    require(re.fullmatch(SNAPSHOT, key), "invalid_backup_id")
    target = snapshot_root(w) / key
    require(not target.is_symlink() and target.is_dir(), "unknown_backup")
    meta = json.loads(private(target / "manifest.json"))
    content = private(target / "config")
    require(hashlib.sha256(content).hexdigest() == meta["config"] and
            hash_file(target / "volumes.tar.gz") == meta["volumes"], "damaged_backup")
    saved = dict(line.split("=", 1) for line in content.decode().splitlines() if "=" in line)
    for field in ("PERSONAL_WAHA_KEY", "PERSONAL_EMAIL", "PERSONAL_HOST", "PERSONAL_TEAM",
                  "PERSONAL_AUD", "PERSONAL_HOST_ALIAS"):
        require(old.get(field) == saved.get(field), "different_owner_or_installation")
    overrides = {}
    for service in services(w):
        image = image_name(w, service, key)
        require(docker("image", "inspect", "-f", "{{.Id}}", image) ==
                meta["images"][service], "different_image")
        overrides[service] = {"image": image}
    # Keep the active session and media volumes. Never unpack an archive over them.
    with tempfile.TemporaryDirectory(dir=w.ROOT) as folder:
        override = Path(folder) / "images.json"
        override.write_text(json.dumps({"services": overrides}))
        config = Path(folder) / "settings"
        config.write_bytes(content)
        w.compose(config, "-f", str(override), "config", "--quiet")
        os.replace(config, w.CONFIG)
        w.compose(w.CONFIG, "-f", str(override), "up", "-d", "--no-build",
                  "--pull", "never", "--wait", "--wait-timeout", "150")
    return saved


def session(w):
    # No chat, account identifier or QR code is returned to the caller.
    status = docker("exec", w.PROJECT + "-ui-1", "node", "-e", """
      (async () => {
        const r = await fetch(process.env.WAHA_API + '/api/sessions', {
          headers: {'X-Api-Key': process.env.WAHA_API_KEY}, signal: AbortSignal.timeout(8000)
        });
        if (!r.ok) process.exit(1);
        const s = (await r.json()).find(x => x.name === 'default');
        console.log(s ? s.status : 'UNPAIRED');
      })().catch(() => process.exit(1));
    """)
    require(status in ("UNPAIRED", "SCAN_QR_CODE", "STARTING", "WORKING", "FAILED",
                       "STOPPED"), "unknown_session")
    return status


def check(w, current, report, previous=None):
    report["stage"] = "health"
    w.verify(current)
    report["stage"] = "whatsapp"
    for attempt in range(10):
        state = session(w)
        report["whatsapp"] = state
        if state == "WORKING" or previous != "WORKING":
            break
        time.sleep(3)
    require(previous != "WORKING" or state == "WORKING", "session_not_ready")
    require(state not in ("FAILED", "STOPPED"), "session_not_ready")
    if state != "WORKING":
        report["next"] = "pair_in_browser" if state != "STARTING" else "repeat_check"


def execute(w, args, report):
    action = report["action"]
    require(action, "choose_action")
    require(not args.config or action in ("plan", "auto"), "config_not_allowed")
    build = getattr(args, "build_ui", False)
    ui = w.PROJECT + "-ui" if build else w.UI_IMAGE
    preset = parse_config(w, args.config)
    old, tag = prerequisites(w, report)
    if action == "doctor":
        return
    if action == "plan":
        require(not old or not preset, "already_configured")
        report["steps"] = (["confirm", "backup"] if old else ["confirm", "credentials"])
        if not w.LOCAL:
            report["steps"].append("verify_access_policy")
        report["ui_image"] = ui
        report["steps"] += (["pull_waha", "build_ui"] if build else ["pull_ui", "pull_waha"])
        report["steps"] += ["start", "check"]
        report["recommended"] = "update" if old else "auto"
        return
    if action == "auto":
        require(not old, "already_configured")
    else:
        require(old, "not_configured")
    if action == "check":
        return check(w, old, report)
    if action in ("update", "backup"):
        report["stage"] = "identity"
        verify_owner(w, old)
    if action == "backup":
        report["stage"] = "backup"
        report["backup"] = backup(w)
        return
    report["stage"] = "consent"
    require(sys.stdin.isatty() and sys.stderr.isatty(), "interactive_required")
    w.confirm_warnings()
    if action == "rollback":
        require(re.fullmatch(SNAPSHOT, args.rollback), "invalid_backup_id")
        print("Ripristino delle immagini e delle credenziali salvate. I volumi restano attivi.")
        require(input("Confermi il ripristino? [s/N] ").strip().lower() == "s", "cancelled")
        report["stage"] = "rollback"
        return check(w, restore(w, args.rollback, old), report)
    report["stage"] = "credentials"
    if old:
        current = dict(old, PERSONAL_WAHA_TAG=tag)
    elif w.LOCAL:
        current = w.configure_local({}, tag)
    elif preset:
        current = {**preset, "PERSONAL_TUNNEL_TOKEN": w.tunnel_token(""),
                   **w.features({}, tag)}
    else:
        current = w.configure({}, tag)
    if not w.LOCAL:
        print("Verifica in Cloudflare Access che l’intero hostname sia protetto,")
        print("con PIN e solo la tua email, senza bypass. Non condividere il token.")
        require(input("Policy Access verificata? [s/N] ").strip().lower() == "s",
                "access_not_confirmed")
    current["PERSONAL_UI_IMAGE"] = report["ui_image"] = ui
    print("UI:", "build locale" if build else ui)
    print(f"Immagine WAHA devlikeapro/waha:{tag}. Progetto {w.PROJECT}.")
    require(input("Confermi il salvataggio e l’avvio? [s/N] ").strip().lower() == "s",
            "cancelled")
    previous = None
    if old:
        report["stage"] = "session_before_update"
        previous = session(w)
        report["stage"] = "backup"
        report["backup"] = backup(w)
        print("Backup locale", report["backup"])
    report["stage"] = "pull"
    w.save(current)
    report["stage"] = "deploy"
    w.compose(w.CONFIG, "up", "-d", "--build" if build else "--no-build", "--wait", "--wait-timeout", "150")
    report.update(configured=True, volumes=2)
    if not w.LOCAL and not old:
        report["stage"] = "route"
        input("Aggiungi la route protetta verso HTTP ui:3001, poi premi Invio. ")
    check(w, current, report, previous)


def run(w, args):
    action = next((name for name in ("doctor", "plan", "check", "auto", "backup",
                                     "update", "rollback") if getattr(args, name)), "")
    report = {"version": VERSION, "mode": "local" if w.LOCAL else "cloud",
              "action": action, "stage": "input", "ok": False}
    mask = os.umask(0o077)
    old_quiet = w.QUIET
    w.QUIET = True
    try:
        # Keep terminal prompts off stdout. Only return allowlisted data to agents.
        with contextlib.redirect_stdout(sys.stderr):
            execute(w, args, report)
        report.update(ok=True, stage="done")
    except Stop as exc:
        report["error"] = str(exc)
    except (KeyboardInterrupt, EOFError):
        report["error"] = "cancelled"
    except SystemExit:
        report["error"] = "cancelled" if report["stage"] == "consent" else "wizard_failed"
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        report["error"] = "operation_failed"
    finally:
        w.QUIET = old_quiet
        os.umask(mask)
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print("TESWA Personal", VERSION, report["mode"], action,
              "OK" if report["ok"] else "ERRORE")
        for key, value in report.items():
            if key not in ("version", "mode", "action", "ok"):
                print(key, value)
        if "backup" in report:
            print("Backup", snapshot_root(w) / report["backup"])
    if not report["ok"]:
        raise SystemExit(1)
