# Contribuire a TESWA Personal

Per un problema di sicurezza segui la [procedura riservata](SECURITY.md).
Per un bug ordinario indica la versione, il browser, l’architettura, la modalità
di installazione e come riprodurlo con dati fittizi. Spiega cosa ti aspettavi
e cosa è apparso sullo schermo.

## Sviluppo e test

Parti da una copia pulita del ramo `main` e crea un ramo per la modifica.
Usa Node.js 22, Python 3.9 o successivo e Docker Compose v2.24 o successivo.
Dalla radice del progetto esegui

```sh
(cd ui && npm ci --ignore-scripts && npm test && npm audit --omit=dev)
python3 -m unittest discover -s tests -v
git diff --check
```

I test UI simulano WAHA. I test Python verificano le conferme e i manifest
con dati temporanei. Non occorrono un account WhatsApp o chiavi personali.
Per una prova manuale usa la [modalità locale](personal/README.md#uso-locale-senza-cloudflare)
su un host di prova senza installazioni attive di TESWA Personal.

## Pull request

- Descrivi il problema, la soluzione e i test eseguiti. Per modifiche visive
  allega solo schermate preparate con dati fittizi.
- Aggiorna la guida se cambia la configurazione. Per una dipendenza npm
  includi il lockfile e controlla la provenienza dei nuovi pacchetti.
- Controlla il diff e l’identità Git prima del push. Evita dati personali,
  domini privati, credenziali, log e file generati. Per la privacy puoi usare
  l’indirizzo noreply fornito da GitHub.
- Invia soltanto materiale che hai il diritto di distribuire sotto la
  [AGPL-3.0-only](LICENSE). Conserva i crediti e le licenze di terze parti.

GitHub Actions esegue i test, verifica le dipendenze npm e prova l’avvio di
UI e WAHA in modalità locale senza abbinare un telefono. Le proposte di
Dependabot richiedono revisione prima dell’unione.
