# Sicurezza di TESWA Personal

## Se sospetti un accesso abusivo

1. Dal telefono apri **WhatsApp → Dispositivi collegati** e scollega la sessione
   interessata. Se non riconosci altri dispositivi, scollega anche quelli.
2. Disattiva la route pubblica del tunnel e ferma i servizi. Conserva i volumi
   in un luogo protetto se ti servono per le verifiche.
3. Da un dispositivo affidabile revoca le credenziali potenzialmente esposte,
   incluse le chiavi dei servizi facoltativi e il token del tunnel. Verifica
   gli accessi a Cloudflare e alla casella che riceve il PIN.
4. Prima di abbinare di nuovo WhatsApp, ripristina un host affidabile, aggiorna
   le immagini e verifica che solo il proprietario possa raggiungere TESWA.

## Segnalazione riservata

Per problemi dell’interfaccia, dell’installer, delle regole di accesso o della
configurazione Docker, apri **Security → Advisories → Report a vulnerability**
nella pagina GitHub del progetto, se disponibile. Se il pulsante manca,
contatta privatamente chi ti ha dato accesso al progetto. In alternativa
apri una issue chiedendo solo un canale riservato, senza dettagli tecnici.

Indica in privato versione o commit, architettura, modalità locale o Cloudflare,
comportamento osservato e impatto. Usa dati fittizi. Non allegare mai QR,
token, chiavi, file di configurazione, sessioni, chat, numeri di telefono,
log integrali o schermate con dati personali. Non pubblicare dettagli di una
vulnerabilità in una issue o in una pull request.

## WAHA e immagini esterne

Il [Compose](personal/services.yaml) scarica l’immagine
[devlikeapro/waha](https://hub.docker.com/r/devlikeapro/waha). Il progetto
WAHA ne gestisce la compilazione, i pacchetti inclusi e le patch. TESWA
sceglie quale versione usare e configura il collegamento tra i container.
Per problemi interni all’immagine segui le indicazioni di
[sicurezza di WAHA](https://github.com/devlikeapro/waha/security).
Se la versione scelta o l’integrazione espone anche gli utenti di TESWA,
avvisa in privato anche i manutentori di TESWA.

WAHA gestisce una sessione WhatsApp attiva. Non pubblicare la porta 3000,
non instradare il tunnel direttamente verso WAHA e proteggi le copie dei
volumi. Se il rischio di una versione non è accettabile, sospendi l’uso
fino alla disponibilità di una correzione verificata.

## Assistenti AI e backup

Fornisci all’assistente solo il risultato JSON dei controlli, dopo averlo
verificato. Non delegare l’inserimento delle credenziali o la conferma delle
avvertenze. Il file `config.json` contiene dati identificativi ed è escluso
da Git. Non aggiungerlo all’archivio della release.

I [backup](docs/AI-INSTALL.md#4-aggiornamento-e-ripristino) includono token,
chiavi e dati della sessione in chiaro. Proteggi il disco e le copie esterne.
Non allegarli alle segnalazioni e non caricarli nel repository.

## Aggiornamenti

Usa l’ultima release stabile. Prima di aggiornare salva una copia protetta
della configurazione e dei volumi. Segui la [guida di gestione](personal/README.md#gestione)
e riesegui i controlli della tua modalità. Non è previsto un calendario
di correzioni per le versioni precedenti.

Dependabot controlla ogni settimana npm, GitHub Actions, Dockerfile e Compose.
Il wizard aggiorna WAHA dai tag mobili `arm` e `latest`. I contenuti possono
cambiare tra due esecuzioni anche a parità di versione di TESWA. Verifica
le note di rilascio di WAHA e conserva un backup prima di aggiornare.
L’audit npm riguarda le dipendenze della UI. Non analizza i pacchetti delle immagini Docker.

## Controlli automatici su GitHub

Apri **Actions → Sicurezza** e seleziona un’esecuzione. Il riepilogo riporta
il commit, le immagini e le segnalazioni di gravità alta o critica, separate
per pacchetto e versione. Lo stesso problema può comparire su più architetture.
Non sommare i conteggi di ARM64 e AMD64.

- **Gitleaks** controlla la cronologia Git disponibile sul runner. Una possibile
  credenziale fa fallire il controllo. I risultati sensibili non vengono
  stampati o allegati. Verifica in privato e revoca le chiavi esposte.
- **Trivy** analizza il lockfile della UI e le immagini Linux ARM64 e AMD64.
  Ogni lunedì alle 05:23 UTC e nelle esecuzioni manuali il job `ui-ghcr`
  legge il digest dell’indice GHCR da `UI_IMAGE` in `install.py` e scarica
  la variante di ciascuna piattaforma. Se il riferimento manca o la verifica
  fallisce, il job si ferma senza ricompilare la UI.
- Da **Run workflow** lascia `release` vuoto per il wizard corrente o indica
  un tag con digest, ad esempio `v1.1.2`. Il tag seleziona i sorgenti e il
  wizard per Trivy. Gitleaks continua a controllare la cronologia.
- Su push a main, tag di versione e pull request, Trivy verifica la build
  dei sorgenti proposti. WAHA e cloudflared vengono scaricati secondo i
  rispettivi riferimenti. Nessuna scansione si connette al server.

### Quando GitHub segnala un errore

Le stesse soglie si applicano alle esecuzioni automatiche e manuali.
GitHub Actions invia le notifiche dei workflow falliti in base alle
[preferenze personali](https://github.com/settings/notifications).

| Controllo Trivy | Quando fallisce per una vulnerabilità HIGH o CRITICAL |
| --- | --- |
| UI di TESWA, da GHCR o compilata | Sempre, anche senza una correzione disponibile |
| cloudflared e lockfile della UI | Quando Trivy indica una versione corretta |
| WAHA | Mai. Le segnalazioni restano nel riepilogo informativo |

**Un’esecuzione verde può contenere vulnerabilità.** Consulta il riepilogo
per valutare gli aggiornamenti di WAHA. Gli errori tecnici, come il mancato
download di un’immagine o un inventario assente, fanno fallire il controllo
anche per WAHA.

### Confrontare con una installazione

Una release identifica il codice. I tag mobili delle immagini e i pacchetti
installati durante la build possono cambiare. Per controllare una versione
in uso, confronta il codice e gli identificativi delle immagini con il
riepilogo del workflow. Sul server il comando seguente legge solo nomi e
identificativi dei container del progetto, senza scansionare file né
stampare variabili d’ambiente. Per la modalità locale sostituisci il nome
del progetto con `teswa-personal-local`.

```sh
docker ps -q --filter label=com.docker.compose.project=teswa-personal |
  while read -r container; do
    docker inspect --format '{{.Name}} {{.Config.Image}} {{.Image}}' "$container"
  done
```

Per la UI ufficiale confronta il riferimento GHCR completo di digest con
`IMAGE` nel riepilogo `ui-ghcr`. Docker può mostrare come ID locale il digest
dell’indice anziché quello della configurazione della singola piattaforma.
Per le altre immagini confronta l’impronta con `IMAGE_ID` per la stessa architettura.
Se differisce, la scansione su GitHub da sola non stabilisce lo stato di
quella copia. Per la UI possono cambiare anche i soli metadati della build.
Il workflow non controlla il sistema operativo del server, le configurazioni
locali, i volumi o le sessioni WhatsApp e non applica patch automaticamente.
