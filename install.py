#!/usr/bin/env python3
"""Installazione interattiva di TESWA Personal con Docker Compose v2."""
import argparse
import base64
import getpass
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
import warnings
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent / "personal"
LOCAL = "--local" in sys.argv[1:]
CONFIG = ROOT / (".env.local" if LOCAL else ".env")
PROJECT = "teswa-personal-local" if LOCAL else "teswa-personal"
MANIFEST = "local.yaml" if LOCAL else "compose.yaml"
LOCAL_URL = "http://127.0.0.1:3001"
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST = rf"(?:{LABEL}\.)+[a-z]{{2,63}}"


# Multi-platform index produced by the release workflow after both native scans.
UI_IMAGE = "ghcr.io/matteofreddi/teswa-personal-ui@sha256:25a7405fe6acb5b585c3041829f71b49c97a7fb56e8f18fd1ece7680d23e720c"
QUIET = False


def compose(config, *args):
    # Avoid inheriting settings from another TESWA installation.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PERSONAL_", "COMPOSE_"))}
    subprocess.run(["docker", "compose", "-p", PROJECT,
                    "--env-file", str(config), "-f", MANIFEST, *args],
                   cwd=ROOT, env=env, check=True, capture_output=QUIET)


def ask(label, pattern, default=""):
    while True:
        prompt = label + (f" [{default}]" if default else "") + " > "
        value = input(prompt).strip().lower() or default or ""
        if re.fullmatch(pattern, value) and len(value) <= 253:
            return value
        print("Formato non valido. Ricontrolla il valore.")


def hidden(prompt):
    # getpass must never fall back to echoing input.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass(prompt)
        except getpass.GetPassWarning:
            sys.exit("Serve un terminale con inserimento nascosto.")


def secret(label, old="", optional=False):
    hint = "Invio mantiene il valore" if old else "Invio per saltare" if optional else "obbligatorio"
    if optional and old:
        hint += ", - per disattivare"
    while True:
        value = hidden(f"{label} ({hint}) > ").strip()
        if not value and (optional or old):
            return old
        if optional and value == "-":
            return ""
        if re.fullmatch(r"[A-Za-z0-9_.+/=-]{16,}", value):
            return value
        print("Inserisci solo la chiave, senza comando o virgolette.")


def tunnel_token(old):
    while True:
        value = secret("Token del tunnel", old)
        try:
            token = json.loads(base64.b64decode(value + "==="))
            if isinstance(token, dict) and all(token.get(k) for k in ("a", "t", "s")):
                return value
        except (ValueError, UnicodeError):
            pass
        print("Token non riconosciuto. Copia solo il valore dopo --token.")


def configure(old, tag):
    print("""
1/3  Cloudflare Access
Apri https://one.dash.cloudflare.com/ e abilita One-time PIN nei metodi di login.
In Access controls → Applications aggiungi un'app Self-hosted.
Usa un sottodominio libero di una zona Cloudflare, senza percorso.
Crea una policy Allow → Include → Emails con il tuo solo indirizzo.
Salva e copia il tag AUD dell'applicazione.""")
    host = ask("Hostname (es. auto.example.org)", HOST, old.get("PERSONAL_HOST"))
    email = ask("Email autorizzata", rf"[a-z0-9._%+-]+@{HOST}", old.get("PERSONAL_EMAIL"))
    team = ask("Team (solo il nome prima di .cloudflareaccess.com)", LABEL, old.get("PERSONAL_TEAM"))
    audience = ask("Application Audience (AUD)", r"[0-9a-f]{64}", old.get("PERSONAL_AUD"))
    print(f"""
2/3  Cloudflare Tunnel
Apri https://dash.cloudflare.com/ → Networking → Tunnels e crea un tunnel
Cloudflared dedicato. Scegli Docker e copia solo il token del connettore.
Lo script avvierà il connettore. La route da pubblicare sarà
{host} → HTTP → ui:3001, senza modificare Host.""")
    token = tunnel_token(old.get("PERSONAL_TUNNEL_TOKEN", ""))

    return {
        "PERSONAL_HOST": host, "PERSONAL_EMAIL": email, "PERSONAL_TEAM": team,
        "PERSONAL_AUD": audience, "PERSONAL_TUNNEL_TOKEN": token,
        **features(old, tag)
    }


def configure_local(old, tag):
    print("Scegli una password dedicata di 16–128 caratteri (lettere, numeri, _ . + / = -).")
    while True:
        password = secret("Password locale per teswa", old.get("PERSONAL_PASSWORD", ""))
        if password == old.get("PERSONAL_PASSWORD"):
            break
        if len(password) <= 128 and password == hidden("Ripeti la password > "):
            break
        print("Password troppo lunga o diversa dalla conferma.")
    return {"PERSONAL_PASSWORD": password, **features(old, tag)}


def features(old, tag):
    print(("" if LOCAL else "3/3  ") + "Funzioni facoltative. Gli inserimenti sono nascosti.")
    return {
        "PERSONAL_WAHA_TAG": tag,
        "PERSONAL_WAHA_KEY": old.get("PERSONAL_WAHA_KEY") or secrets.token_hex(32),
        "PERSONAL_OPENAI": secret("OpenAI per le funzioni AI", old.get("PERSONAL_OPENAI", ""), True),
        "PERSONAL_GEOAPIFY": secret("Geoapify per le mappe", old.get("PERSONAL_GEOAPIFY", ""), True)
    }


def save(settings):
    with tempfile.NamedTemporaryFile(mode="w", dir=ROOT, prefix=".env.", delete=False) as file:
        path = Path(file.name)
        try:
            for name, value in settings.items():
                file.write(f"{name}={value}\n")
            file.flush()
            compose(path, "config", "--quiet")
            if settings.get("PERSONAL_UI_IMAGE") == UI_IMAGE:
                try:
                    compose(path, "pull", "--policy", "always", "ui")
                except subprocess.CalledProcessError:
                    sys.exit("Download UI da ghcr.io fallito. Configurazione invariata.")
            try:
                compose(path, "pull", "--policy", "always", "waha")
            except subprocess.CalledProcessError:
                sys.exit("Download di WAHA fallito. Configurazione invariata. "
                         "Controlla la connessione a Docker Hub e riprova.")
            os.replace(path, CONFIG)
        finally:
            path.unlink(missing_ok=True)


def verify(settings):
    compose(CONFIG, "exec", "-T", "ui", "node", "health.js")
    if LOCAL:
        result = subprocess.run(["curl", "-q", "--noproxy", "*", "-sS", "--max-time", "6",
                                 "-o", os.devnull, "-w", "%{http_code}", LOCAL_URL + "/"],
                                text=True, capture_output=True)
        if result.returncode or result.stdout != "401":
            sys.exit("Verifica locale fallita. Controlla la porta 3001 e lo stato della UI.")
        print(f"UI e WAHA pronti. Apri {LOCAL_URL} con utente teswa e la password scelta.")
        return
    # Access can redirect at the edge even when the connector is offline.
    compose(CONFIG, "exec", "-T", "ui", "node", "-e", """
        (async () => {
          for (let attempt = 0; attempt < 10; attempt++) {
            try {
              const status = await fetch('http://cloudflared:2000/ready', {
                signal: AbortSignal.timeout(2000)
              });
              if (status.ok) return;
            } catch {}
            await new Promise(resolve => setTimeout(resolve, 2000));
          }
          console.error('Tunnel offline. Controlla il token e la connettività del connettore.');
          process.exit(1);
        })();
    """)
    url = "https://" + settings["PERSONAL_HOST"]
    team = settings["PERSONAL_TEAM"] + ".cloudflareaccess.com"
    for attempt in range(5):
        if attempt:
            time.sleep(3)
        response = subprocess.run(["curl", "-q", "-s", "--max-time", "6", "-o", os.devnull,
                                   "-w", "%{redirect_url}", url + "/"], capture_output=True, text=True)
        redirect = urlsplit(response.stdout)
        if (response.returncode == 0 and redirect.scheme == "https" and
                redirect.hostname == team and redirect.path.startswith("/cdn-cgi/access/login/")):
            if not QUIET:
                print(f"Access risponde. Apri {url}, entra con il PIN e abbina il QR da WhatsApp → Dispositivi collegati.")
            return
    sys.exit("Access non verificato. Controlla tunnel, DNS, policy e route, poi ripeti ./install.py --check.")


def confirm_warnings():
    if not sys.stdin.isatty():
        sys.exit("Avvia la procedura da un terminale interattivo.")
    print("""
Avvertenze per TESWA Personal
- WAHA è un’integrazione non ufficiale. WhatsApp può sospendere il tuo account.
- Puoi perdere dati. Chi compromette la sessione può leggere i messaggi
  e inviarne a tuo nome. Proteggi server, accessi, chiavi, volumi e backup.
- In modalità remota il traffico passa da Cloudflare. Le funzioni opzionali
  possono inviare testi e audio a OpenAI e coordinate a Geoapify.
- Usa TESWA solo a veicolo fermo, in sicurezza e nel rispetto delle norme.
- Software fornito così com’è, senza garanzie di sicurezza, funzionamento
  o continuità nei limiti di legge. Vedi README.md e LICENSE, artt. 15–17.
""")
    if input("Hai letto e compreso le avvertenze? [s/N] ").strip().lower() != "s":
        sys.exit("Procedura annullata. Nessuna modifica effettuata.")


def waha_tag(arch):
    tags = {"aarch64": "arm", "arm64": "arm", "x86_64": "latest", "amd64": "latest"}
    if arch not in tags:
        sys.exit("Serve un motore Docker Linux ARM64 o AMD64.")
    return tags[arch]


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False, description="TESWA Personal con Cloudflare Tunnel e Access")
    parser.add_argument("--local", action="store_true", help="Solo su questo host, senza Cloudflare")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--check", action="store_true", help="Verifica i servizi senza modificarli")
    actions.add_argument("--doctor", action="store_true", help="Controlla i prerequisiti")
    actions.add_argument("--plan", action="store_true", help="Mostra il piano senza modifiche")
    actions.add_argument("--auto", action="store_true", help="Prima installazione assistita")
    actions.add_argument("--backup", action="store_true", help="Salva configurazione, immagini e volumi")
    actions.add_argument("--update", action="store_true", help="Aggiorna dai file presenti con backup")
    actions.add_argument("--rollback", metavar="ID", help="Ripristina immagini e configurazione")
    parser.add_argument("--config", type=Path, help="Parametri JSON non segreti per --auto o --plan")
    parser.add_argument("--json", action="store_true", help="Risultato strutturato su stdout")
    parser.add_argument("--build-ui", action="store_true", help="Sviluppo: compila la UI dai sorgenti locali")
    args = parser.parse_args()
    if args.build_ui and (args.doctor or args.check or args.backup or args.rollback is not None):
        parser.error("--build-ui richiede installazione, --plan o --update")
    if args.json or args.config or args.auto or args.plan or args.doctor or args.backup or args.update or args.rollback is not None:
        from assisted import run
        return run(sys.modules[__name__], args)
    if not args.check:
        confirm_warnings()
    print("TESWA Personal · " + ("Locale" if LOCAL else "Cloudflare Tunnel + Access"))
    subprocess.run(["docker", "compose", "version"], check=True)
    subprocess.run(["curl", "--version"], stdout=subprocess.DEVNULL, check=True)
    if LOCAL:
        version = subprocess.check_output(["docker", "info", "--format", "{{.ServerVersion}}"], text=True)
        major = re.match(r"[0-9]+", version)
        if not major or int(major.group()) < 28:
            sys.exit("Per la modalità locale usa Docker Engine 28 o successivo.")
    arch = subprocess.check_output(["docker", "info", "--format", "{{.Architecture}}"], text=True).strip()
    tag = waha_tag(arch)
    old = {}
    if CONFIG.is_file():
        if CONFIG.is_symlink():
            sys.exit(f"personal/{CONFIG.name} deve essere un file locale.")
        old = dict(line.split("=", 1) for line in CONFIG.read_text().splitlines() if "=" in line)
        if not re.fullmatch(r"[a-f0-9]{64}", old.get("PERSONAL_WAHA_KEY", "")):
            sys.exit(f"Configurazione incompleta. Ripristina personal/{CONFIG.name} dal backup.")
    else:
        volumes = subprocess.check_output(
            ["docker", "volume", "ls", "-q", "--filter", "label=com.docker.compose.project=" + PROJECT],
            text=True)
        if volumes.strip():
            sys.exit(f"Volumi Personal già presenti. Ripristina personal/{CONFIG.name} prima di riutilizzare la sessione.")
    if args.check:
        if not old:
            sys.exit("Esegui prima ./install.py" + (" --local" if LOCAL else ""))
        compose(CONFIG, "ps")
        verify(old)
        return
    if old:
        print("Configurazione esistente. Mantieni lo stesso proprietario per la sessione WhatsApp salvata.")
    settings = configure_local(old, tag) if LOCAL else configure(old, tag)
    if not LOCAL and old.get("PERSONAL_HOST_ALIAS"):
        alias = old["PERSONAL_HOST_ALIAS"]
        if not re.fullmatch(HOST, alias):
            sys.exit("Controlla PERSONAL_HOST_ALIAS in personal/.env.")
        if alias != settings["PERSONAL_HOST"]:
            print(f"Secondo hostname da proteggere nella stessa applicazione Access: {alias}")
            settings["PERSONAL_HOST_ALIAS"] = alias
    if old and old.get("PERSONAL_EMAIL") != settings["PERSONAL_EMAIL"]:
        sys.exit("Cambio proprietario bloccato. Scollega il dispositivo da WhatsApp prima di creare una nuova installazione.")
    url = LOCAL_URL if LOCAL else "https://" + settings["PERSONAL_HOST"]
    settings["PERSONAL_UI_IMAGE"] = PROJECT + "-ui" if args.build_ui else UI_IMAGE
    print("UI:", "build locale" if args.build_ui else UI_IMAGE)
    print(f"Progetto {PROJECT} · {arch} · {url}")
    print(f"Verrà scaricata l’ultima immagine devlikeapro/waha:{tag} da Docker Hub.")
    if input(f"Salvare in personal/{CONFIG.name} e avviare i servizi? [s/N] ").strip().lower() != "s":
        return
    save(settings)
    compose(CONFIG, "up", "-d", "--build" if args.build_ui else "--no-build", "--wait", "--wait-timeout", "150")
    if LOCAL:
        return verify(settings)
    print(f"""
In Networking → Tunnels seleziona il tunnel e aggiungi una Published application route.
Hostname  {settings['PERSONAL_HOST']}
Service   HTTP → ui:3001
Lascia vuoti Path e HTTP Host Header. Salva la route.""")
    input("Premi Invio per verificare Access. ")
    verify(settings)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nProcedura interrotta.")
    except FileNotFoundError as error:
        sys.exit(f"Comando o file mancante: {error.filename}")
    except subprocess.CalledProcessError:
        sys.exit("Verifica Docker, la versione di Compose e la configurazione, poi ripeti ./install.py.")
