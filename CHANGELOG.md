# Cronologia delle versioni

## 1.1.2

- Il wizard scarica da GHCR la UI 1.1.1 per Linux ARM64 o AMD64.
  Docker verifica il digest dell’indice pubblicato dopo test e scansioni
  Trivy su entrambe le architetture. Non occorre accedere a GitHub.
- Disponibile anche per installazione assistita e aggiornamento. Se il
  download fallisce, la configurazione precedente resta invariata.
- Per lo sviluppo locale si può richiedere la compilazione con `--build-ui`.
  La gestione di WAHA e cloudflared resta invariata.

## 1.1.1

- Correzione di sicurezza per la UI su ARM64 e AMD64. La build installa le
  dipendenze in una fase separata e aggiorna i pacchetti Alpine. L’immagine
  finale conserva Node.js, FFmpeg e gli strumenti di backup, senza npm,
  Corepack o Yarn.
- Test della UI isolata, della conversione audio e degli archivi su entrambe
  le architetture. [Scansioni Trivy e Gitleaks su GitHub](SECURITY.md#controlli-automatici-su-github).
- Nessun cambiamento a WAHA. Il wizard completo continua ad aggiornare WAHA
  dal registro a ogni riconfigurazione confermata.

## 1.1.0

- [Installazione assistita](docs/AI-INSTALL.md) con Codex o Claude Code e
  configurazione Cloudflare precompilabile senza segreti.
- Diagnosi e piano senza modifiche, stato WhatsApp in JSON e controlli
  per evitare di sovrascrivere un’installazione esistente.
- Backup di configurazione e volumi, immagini conservate sullo stesso host,
  aggiornamento e ripristino senza sovrascrivere la sessione.
- Nuovi test della procedura assistita e [guida agli errori](docs/AI-TROUBLESHOOTING.md).

## 1.0.1

- Il wizard aggiorna WAHA da Docker Hub a ogni configurazione confermata
  con il tag `arm` su ARM64 e `latest` su AMD64, anche se esiste una copia locale.
- Se il download fallisce, il wizard conserva la configurazione precedente
  e si ferma prima di riavviare i servizi. Il controllo `--check` resta in sola lettura.

## 1.0.0

Prima versione di TESWA Personal per un singolo account WhatsApp su un server
gestito dall’utente.

- Installazione guidata con Cloudflare Tunnel e Access oppure in locale.
- Abbinamento tramite QR, chat, messaggi vocali, foto, reazioni e posizioni.
- Funzioni opzionali di OpenAI e anteprime delle mappe con Geoapify.
- Avvertenze e conferma esplicita prima della configurazione.
- Dipendenze npm aggiornate, test automatici e controlli periodici con Dependabot.

### Prima di iniziare

Leggi le [avvertenze](README.md#avvertenze-prima-di-installare) e la
[guida di installazione](personal/README.md). WAHA è un componente esterno
non ufficiale. Le immagini Docker sono scaricate separatamente e non sono
incluse nell’archivio. Consulta le [indicazioni di sicurezza](SECURITY.md)
prima di collegare un account.
