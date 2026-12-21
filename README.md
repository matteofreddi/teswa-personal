# TESWA Personal

Usa WhatsApp nel browser della Tesla con un server che gestisci tu.
Ogni installazione serve una persona e un account WhatsApp. Il server conserva
sessione e media nei volumi Docker. Puoi usare chat, vocali, foto, reazioni
e link alle posizioni. Le funzioni OpenAI e le anteprime Geoapify sono facoltative.

[Installazione](personal/README.md) · [Chiavi API](personal/README.md#chiavi-api) · [Come usare TESWA](personal/README.md#come-usare-teswa)

## Dalla Home alla prima risposta

![Home di TESWA con quattro messaggi nei gruppi, tre individuali e sette in totale](docs/home.png)

Scegli **Chat di gruppo** o **Messaggi individuali** per vedere le chat con
messaggi da leggere. **Full UI** apre anche le conversazioni già lette.
Il numero grande indica i messaggi non letti, quello sotto le iniziali indica
in quante chat si trovano.

![Conversazione di esempio con elenco a destra e pulsanti Testo, Vocale, Selfie e Invia a sinistra](docs/chat.png)

Scegli una chat a destra e tocca **Rispondi**. Scrivi e premi **Invia**, oppure
scegli **Vocale** per registrare una nota audio. Con OpenAI puoi anche dettare
con **Testo** o toccare **Assistente** e dire «Leggi gli ultimi due messaggi».

*Anteprime del tema scuro con dati fittizi e funzioni AI abilitate.*

## Installa per l'uso in auto

**[Segui la guida passo per passo](personal/README.md)**. Ti servono un server
Linux o macOS acceso, un dominio su Cloudflare, Zero Trust e una casella email.

1. Registra il dominio su Cloudflare e attiva Zero Trust nello stesso account.
2. Proteggi un sottodominio con Access e il PIN inviato alla tua email.
3. Avvia la procedura guidata sul server e inserisci il token del tunnel.
4. Al passaggio **3/3** inserisci le [chiavi API](personal/README.md#chiavi-api)
   di OpenAI e Geoapify oppure premi Invio per saltare ciascuna chiave.
5. Collega il tunnel alla UI. Entra dal browser e abbina WhatsApp con il QR.

Se hai già scaricato il progetto, esegui nella cartella che contiene questo file

```sh
./install.py
```

Il programma avvia tre container. Il browser raggiunge la UI attraverso
`cloudflared`. La UI verifica l'identità e comunica con WAHA sulla rete
privata di Docker. Non devi aprire porte sul router.

## Prove e sviluppo

- Per provare l'app sullo stesso computer usa [la modalità locale](personal/README.md#uso-locale-senza-cloudflare).
  Questa modalità mantiene una sessione WhatsApp separata.
- Per eseguire i test usa Node.js 22 aggiornato in una copia di lavoro pulita.
  Dalla radice esegui `cd ui && npm ci --ignore-scripts && npm test`.
