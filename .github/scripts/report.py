"""Publish package-level information only, never raw scanner output."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys


def clean(value):
    return re.sub(r"[^a-zA-Z0-9@_.,:+/ ~=-]", "?", str(value))[:160]


def render(data, env):
    target = env["TARGET"]
    results = data.get("Results", [])
    if not results or not any(r.get("Class") in ("os-pkgs", "lang-pkgs") for r in results):
        raise ValueError("Inventario dei pacchetti mancante")
    rows = set()
    for result in results:
        for item in result.get("Vulnerabilities") or []:
            if item["Severity"] in ("HIGH", "CRITICAL"):
                rows.add(tuple(item.get(key) or "" for key in
                               ("Severity", "VulnerabilityID", "PkgName",
                                "InstalledVersion", "FixedVersion")))
    fixes = sum(bool(row[4]) for row in rows)
    critical = sum(row[0] == "CRITICAL" for row in rows)
    lines = [f"## {clean(target)} · {clean(env['ARCH'])}",
             f"Commit `{clean(env['REVISION'])}`", ""]
    if target == "waha":
        lines += ["**Solo report informativo** · Le vulnerabilità WAHA non bloccano il workflow.", ""]
    for key in ("IMAGE", "IMAGE_ID", "IMAGE_DIGEST"):
        if env.get(key):
            lines.extend([f"{key} `{clean(env[key])}`", ""])
    lines += [f"**CRITICAL {critical} · HIGH {len(rows)-critical} · "
              f"Con correzione indicata {fixes}**", "",
              "Conteggio per vulnerabilità, pacchetto e versione. "
              "Il risultato riguarda i file o l’immagine esaminati su GitHub.", ""]
    print(f"Risultati: CRITICAL={critical} HIGH={len(rows)-critical} FIXABLE={fixes}")
    if env.get("IMAGE_ID"):
        print("Immagine verificata:", clean(env["IMAGE_ID"]))
    if rows:
        counts = Counter(clean(row[2]) for row in rows)
        print("Pacchetti per numero di segnalazioni:",
              ", ".join(f"{name} ({n})" for name, n in counts.most_common(15)))
        lines += ["| Gravità | ID | Pacchetto | Versione | Correzione |",
                  "|---|---|---|---|---|"]
        ordered = sorted(rows, key=lambda row: (not row[4], row))
        for row in ordered[:500]:
            lines.append("| " + " | ".join(clean(x) or "—" for x in row) + " |")
        if len(rows) > 500:
            lines.append("\nTabella limitata a 500 righe, con priorità alle correzioni disponibili.")
    return "\n".join(lines) + "\n", fixes, len(rows)


if __name__ == "__main__":
    text, fixes, count = render(json.loads(Path(sys.argv[1]).read_text()), os.environ)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
        out.write(text)
    target = os.environ["TARGET"]
    if target == "waha":
        print("WAHA · Solo report informativo. Le segnalazioni non bloccano il workflow.")
    elif target in ("ui", "ui-ghcr"):
        if count:
            sys.exit("UI con segnalazioni HIGH/CRITICAL. Consultare il riepilogo.")
    elif target in ("cloudflared", "sorgenti"):
        if fixes:
            sys.exit("Verificare i pacchetti aggiornabili nel riepilogo.")
        if count:
            print(f"::warning::{count} segnalazioni HIGH/CRITICAL senza correzione indicata.")
    else:
        sys.exit("Destinazione Trivy non riconosciuta.")
