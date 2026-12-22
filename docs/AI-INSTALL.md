# Installare TESWA Personal con Codex o Claude Code

Apri la cartella della release sul computer che ospiterà TESWA. Un assistente
che lavora in un ambiente remoto isolato può verificare i file, ma per agire
sul server deve disporre di un accesso autorizzato al server stesso.

## Prompt da copiare

> Aiutami a installare TESWA Personal su questo computer. Leggi AGENTS.md e
> docs/AI-INSTALL.md. Verifica prima se esiste già un’installazione. Chiedimi
> se voglio provarlo in locale o usarlo in auto tramite Cloudflare. Mostrami
> il piano prima delle modifiche. Lascia a me le conferme e i campi segreti
> nel mio terminale. Conserva sessioni e volumi, poi verifica i servizi e
> dimmi cosa manca. Non inviare messaggi.

Codex usa [AGENTS.md](../AGENTS.md). [CLAUDE.md](../CLAUDE.md) importa le
stesse istruzioni. Se l’assistente non le carica, chiedigli di leggerle.
Leggi anche le [avvertenze](../README.md#avvertenze-prima-di-installare).

## 1. Scegli la destinazione

Servono Python 3.9 o successivo, curl, Docker con container Linux ARM64 o AMD64
e Compose 2.24 o successivo. Usa Docker Engine 28 o successivo per la prova
locale e almeno 25 per Cloudflare. Controlla che il contesto Docker corrisponda
al server scelto. L’installer non installa Docker e non modifica il firewall.
Se manca un prerequisito, l’assistente può guidarti nella configurazione.

| Destinazione | Diagnosi | Piano |
|---|---|---|
| Solo questo computer | `./install.py --local --doctor --json` | `./install.py --local --plan --json` |
| Auto tramite HTTPS | `./install.py --doctor --json` | `./install.py --plan --json` |

Questi comandi non avviano container. Se `recommended` vale `update`, consulta
la sezione aggiornamento. Le due modalità usano progetti e volumi distinti.

In `--plan --json`, verifica che `steps` includa `pull_ui` e che `ui_image`
indichi GHCR con un digest. Usa `--build-ui` solo per lo sviluppo richiesto
esplicitamente dal proprietario.

## 2. Prima installazione

**Locale.** Nel tuo terminale esegui `./install.py --local --auto`. Conferma le
avvertenze, scegli una password dedicata e confermala. Inserisci le eventuali
chiavi nei campi nascosti o premi Invio per saltarle. Conferma l’avvio e apri
[la UI locale](http://127.0.0.1:3001) con l’utente `teswa`.

**Cloudflare.** Segui i [passaggi per dominio, Access e tunnel](../personal/README.md).
Per questa procedura sostituisci il comando di avvio della guida con quello
qui sotto. Prima di pubblicare una route proteggi l’intero hostname con
Access, PIN e una sola email ammessa. Crea un tunnel dedicato senza pubblicare
ancora l’indirizzo. Il wizard non modifica il tuo account Cloudflare.

Puoi eseguire `./install.py --auto` e inserire i dati nel terminale. Per
precompilare i quattro campi non segreti copia [config.example.json](../config.example.json)
in `config.json` nella radice e sostituisci i segnaposto. Usa hostname pubblico,
email autorizzata, nome del team senza suffisso e AUD di 64 cifre esadecimali,
in minuscolo. Il file contiene dati personali, tienilo privato. Non aggiungere
altri campi. Il token del tunnel e le API key non appartengono al JSON.

```sh
./install.py --plan --config config.json --json
./install.py --auto --config config.json
```

Il secondo comando va eseguito nel **terminale personale**. Inserisci il token
nel campo nascosto e scegli se abilitare [OpenAI e Geoapify](../personal/README.md#chiavi-api).
Conferma la policy dopo averla controllata nella dashboard. A servizi avviati,
quando richiesto aggiungi la route verso `HTTP → ui:3001` e premi Invio.
Non condividere il terminale con l’assistente durante l’inserimento dei segreti.

## 3. Verifica

Esegui `./install.py --check --json` aggiungendo `--local` per l’installazione
locale. Per Cloudflare apri una finestra privata, verifica che sia richiesto
il PIN e accedi. Solo per un nuovo abbinamento apri WhatsApp sul telefono e
scegli **Dispositivi collegati → Collega un dispositivo**. Scansiona il QR
nella UI. Non mandare screenshot del QR. Ripeti il controllo.

Un risultato può contenere i seguenti campi. L’output completo varia per azione.

```json
{"action":"check","mode":"local","ok":true,"stage":"done","whatsapp":"WORKING"}
```

Con `--json` il risultato è un oggetto su stdout. I messaggi interattivi
restano sul terminale. Uscita 0 indica operazione completata, 1 un errore
operativo e 2 sintassi errata. `ok` non garantisce il login del browser.
`whatsapp` indica lo stato della sessione. Se `next` vale `pair_in_browser`,
manca l’abbinamento. Se vale `repeat_check`, attendi e ripeti il controllo.
Il codice di uscita e i campi `stage` ed `error` guidano la
[diagnostica](AI-TROUBLESHOOTING.md).

## 4. Aggiornamento e ripristino

Per la modalità locale aggiungi sempre `--local` ai comandi qui sotto.
Non eseguire due manutenzioni insieme. Usa lo stesso host e contesto Docker.

Se parti dalla 1.0.1 o da una versione precedente, i nuovi comandi non sono
ancora disponibili. Prima conserva i sorgenti, il file di configurazione e
una copia dei volumi. Estrai la nuova release nella stessa directory senza rimuovere
i file nascosti. Mantieni i servizi precedenti attivi per i controlli di identità.

1. Conserva la versione precedente del codice. Con i servizi attivi esegui
   `./install.py --backup --json`. Annota il campo `backup`. Proteggi una copia
   separata della cartella se devi poter recuperare il server.
2. Aggiorna i sorgenti dalla release scelta nella stessa directory. Conserva
   configurazione e volumi. `--update` usa il codice presente, senza eseguire
   pull Git o sostituire i file del progetto.
3. Controlla il piano e avvia `./install.py --update` nel tuo terminale. Dopo
   la conferma il wizard crea un altro backup, mantiene le chiavi e aggiorna
   WAHA dal tag dell’architettura. È possibile una breve interruzione. Se
   WhatsApp era collegato, verifica che ritorni in stato `WORKING`.
4. Se necessario esegui `./install.py --rollback ID` sostituendo ID con
   l’identificativo del backup. Verifica prima che le vecchie credenziali
   siano ancora valide. Il comando usa le immagini conservate sullo stesso
   motore Docker e ripristina la configurazione. Non sostituisce i sorgenti
   né sovrascrive i volumi. Torna anche ai sorgenti corrispondenti prima di
   ricostruire o aggiornare nuovamente.

I backup sono in `~/.teswa-backups/teswa-personal/ID` o
`~/.teswa-backups/teswa-personal-local/ID`. Contengono configurazione in
chiaro, archivio dei volumi e manifest con impronte SHA-256. Le immagini
sono conservate come tag locali Docker, non dentro la cartella. Non usare
la pulizia delle immagini prima del ripristino. L’archivio a caldo può
riflettere scritture in corso. Non garantisce una copia coerente di WhatsApp.
Un recupero dei dati richiede un intervento separato a servizi fermi.
