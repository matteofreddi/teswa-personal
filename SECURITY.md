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
