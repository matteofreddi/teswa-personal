# TESWA Personal

Usa WhatsApp nel browser della Tesla con un server che gestisci tu.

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

[Come usare TESWA](personal/README.md#come-usare-teswa) · [Funzioni senza chiavi API](#funzioni-senza-chiavi-api)

## Installa con Codex o Claude Code

L’assistente controlla i prerequisiti e ti guida nella configurazione, in locale
o con Cloudflare.

Prima di iniziare, leggi le [avvertenze](#avvertenze-prima-di-installare).
Apri la cartella della release sul computer che ospiterà TESWA e copia
questo messaggio nell’assistente.

> Leggi AGENTS.md e docs/AI-INSTALL.md. Aiutami a installare TESWA Personal.
> Controlla i prerequisiti e cerca eventuali installazioni esistenti prima
> di modificare il server. Chiedimi se preferisco una prova locale o l’accesso
> in auto con Cloudflare. Lascia a me le conferme e i campi segreti nel
> terminale. Conserva la sessione WhatsApp e verifica i servizi al termine.

L’assistente può eseguire diagnosi e piano prima di qualsiasi modifica.
Conferma personalmente le avvertenze, inserisci le credenziali solo sul server
e scansiona il QR dal tuo telefono. Non incollare segreti in chat.

[Guida assistita](docs/AI-INSTALL.md) · [Diagnostica](docs/AI-TROUBLESHOOTING.md) · [Configurazione di esempio](config.example.json)

## Installa per l'uso in auto

Leggi le [avvertenze](#avvertenze-prima-di-installare) e poi **[segui la guida passo per passo](personal/README.md)**. Ti servono un server
Linux o macOS acceso, un dominio su Cloudflare, Zero Trust e una casella email.

Dalla versione 1.1.2 il wizard scarica da GitHub Container Registry la UI già testata
e scansionata con Trivy. Docker sceglie ARM64 o AMD64 in automatico. Non
servono un account GitHub o una compilazione locale. Il vecchio archivio
della release 1.1.1 contiene ancora il wizard precedente.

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

Il wizard verifica su Docker Hub l’ultima immagine WAHA per il tuo server
a ogni installazione o aggiornamento confermato. Prima di aggiornare
[proteggi la configurazione e i volumi](personal/README.md#gestione).

Ogni installazione serve una persona e un account WhatsApp. Il server conserva
sessione e media nei volumi Docker. Puoi usare chat, vocali, foto, reazioni
e link alle posizioni. Le funzioni OpenAI e le anteprime Geoapify sono facoltative.

## Funzioni senza chiavi API

Puoi usare TESWA **senza un account OpenAI o Geoapify**. Alla prima installazione
premi Invio per saltare uno o entrambi i campi. Le due chiavi sono indipendenti.
Il wizard genera automaticamente la chiave interna di WAHA.

| Funzione | Senza chiavi | Chiave richiesta |
|---|:---:|---|
| Leggere e scrivere messaggi con la tastiera | ✅ | Nessuna |
| Aprire chat individuali e di gruppo | ✅ | Nessuna |
| Registrare, inviare e ascoltare vocali WhatsApp | ✅ | Nessuna |
| Visualizzare foto e inviare selfie | ✅ | Nessuna |
| Reagire ai messaggi con emoji | ✅ | Nessuna |
| Aprire una posizione in Google Maps | ✅ | Nessuna |
| Usare l’assistente vocale | ❌ | OpenAI |
| Dettare un messaggio e trascriverlo | ❌ | OpenAI |
| Ascoltare la lettura dei messaggi di testo | ❌ | OpenAI |
| Riassumere una conversazione | ❌ | OpenAI |
| Migliorare automaticamente il testo dettato | ❌ | OpenAI |
| Vedere l’anteprima della mappa nella chat | ❌ | Geoapify |

Senza OpenAI i comandi AI restano nascosti. **Testo** serve per la dettatura.
Per scrivere a mano tocca **Rispondi** e usa la tastiera. Per registrare un
messaggio audio usa **Vocale**.

### Come attivare o disattivare le chiavi dopo l’installazione

1. Sul server, dalla cartella di TESWA, riapri il wizard con `./install.py`
   per Cloudflare oppure `./install.py --local` per la modalità locale.
   Usa la stessa modalità dell’installazione originale. Il comando `--update`
   mantiene le chiavi esistenti senza chiederle di nuovo.
2. Conferma le avvertenze. Premi Invio per conservare le impostazioni fino
   a **Funzioni facoltative**. Per ciascun servizio scegli una delle azioni
   seguenti nel campo nascosto del terminale.

   | Azione | Cosa inserire |
   |---|---|
   | Attivare il servizio o sostituire la chiave | Incolla la nuova chiave e premi Invio. |
   | Lasciare il servizio invariato | Premi solo Invio. |
   | Rimuovere la chiave da TESWA e disattivare il servizio | Digita `-` e premi Invio. |

3. Conferma il salvataggio e l’avvio con `s`. Quando i servizi sono pronti,
   ricarica la pagina di TESWA.

Consulta la [guida alle chiavi API](personal/README.md#chiavi-api) per crearle
e verificare i costi. Inseriscile solo sul server, mai nella chat con l’assistente
o nel browser dell’auto.

## Integrazione con WAHA

Il collegamento a WhatsApp è possibile grazie a **[WAHA (WhatsApp HTTP API)](https://waha.devlike.pro/)**,
un progetto di [DevLikeAPRO e dei suoi collaboratori](https://github.com/devlikeapro/waha).
TESWA Personal fornisce l’interfaccia per il browser della Tesla.

Quando scansioni il QR con WhatsApp, WAHA gestisce la sessione sul tuo server.
Quando apri una chat, TESWA richiede i messaggi a WAHA tramite la sua API HTTP.
Anche l’invio di testo, vocali, foto e reazioni passa da questa API.

```text
Browser della Tesla → Cloudflare Access e Tunnel → TESWA → WAHA → WhatsApp
```

In modalità locale il browser raggiunge direttamente TESWA. In entrambe le
modalità Docker Compose scarica l’immagine di WAHA e la avvia in un container
separato. TESWA contatta `http://waha:3000` sulla rete interna Docker. La
procedura genera la chiave di WAHA in automatico. Lascia la porta di WAHA
interna e configura il tunnel solo verso la UI.

### Crediti e riferimenti

- **WAHA** di [DevLikeAPRO](https://github.com/devlikeapro) e collaboratori.
  [Codice sorgente](https://github.com/devlikeapro/waha) ·
  [Licenza Apache 2.0 del progetto](https://github.com/devlikeapro/waha/blob/core/LICENSE) ·
  [Documentazione](https://waha.devlike.pro/) ·
  [API interattiva di esempio](https://waha.devlike.pro/swagger) ·
  [Immagine Docker](https://hub.docker.com/r/devlikeapro/waha).
  Per i dettagli dell’integrazione consulta [i servizi Docker](personal/services.yaml)
  e [il server di TESWA](ui/server.js). Usa solo dati fittizi nella demo pubblica.
- **[Twemoji](https://github.com/jdecked/twemoji)** di Twitter e collaboratori,
  mantenuto dalla comunità. Le reazioni usano le immagini SVG originali
  della versione 15.1.0 tramite jsDelivr, con licenza
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

TESWA Personal è un progetto indipendente. WAHA è un’integrazione non ufficiale
con WhatsApp. TESWA Personal non è affiliato a Tesla, WhatsApp o Meta.
Le licenze dei componenti citati si applicano ai rispettivi progetti.

## Prove e sviluppo

- Per provare l'app sullo stesso computer usa [la modalità locale](personal/README.md#uso-locale-senza-cloudflare).
  Questa modalità mantiene una sessione WhatsApp separata.
- Per eseguire i test usa Node.js 22 aggiornato in una copia di lavoro pulita.
  Dalla radice esegui `cd ui && npm ci --ignore-scripts && npm test`.

[Sicurezza](SECURITY.md) · [Contribuire](CONTRIBUTING.md) · [Versioni](CHANGELOG.md)

## Licenza

TESWA Personal è distribuito con la [GNU Affero General Public License, versione 3](LICENSE)
(`AGPL-3.0-only`). Puoi usarlo, modificarlo e ridistribuirlo, anche a fini
commerciali, nel rispetto della licenza.

Se modifichi TESWA e permetti agli utenti di interagire con la versione
modificata tramite rete, devi offrire loro in modo ben visibile la possibilità
di scaricare gratuitamente il codice sorgente corrispondente a quella versione
(articolo 13). Puoi farlo con un link nell’interfaccia.

I componenti di terzi, incluso WAHA, mantengono le rispettive licenze.

## Avvertenze prima di installare

> [!WARNING]
> TESWA usa WAHA, un’integrazione non ufficiale. WhatsApp potrebbe limitare
> o sospendere il tuo account. Chi ottiene accesso alla sessione sul server
> potrebbe leggere i messaggi e inviarne a tuo nome.

- **Valuta l’immagine WAHA prima di collegare WhatsApp.** TESWA scarica
  `devlikeapro/waha` da Docker Hub. L’immagine può contenere vulnerabilità
  anche gravi. I manutentori di WAHA gestiscono le correzioni interne
  all’immagine. TESWA ne configura l’uso e non ne garantisce la sicurezza.
  Leggi [come proteggere la sessione e segnalare problemi](SECURITY.md).
- **Proteggi il server.** Sei responsabile della configurazione, degli
  aggiornamenti e degli accessi. Tieni WAHA sulla rete privata e proteggi
  i volumi Docker, le chiavi e i backup. Se sospetti un accesso abusivo,
  scollega la sessione da **Dispositivi collegati** in WhatsApp.
- **Prevedi la perdita di dati.** Errori, guasti o accessi abusivi possono
  causare la perdita o la divulgazione di messaggi e media. TESWA non
  sostituisce un backup di WhatsApp.
- **Considera dove passano i dati.** In modalità remota il traffico passa
  da Cloudflare. Quando usi le [funzioni facoltative](personal/README.md#chiavi-api),
  OpenAI può ricevere testi, messaggi o audio e Geoapify le coordinate
  delle posizioni di cui carichi la mappa.
- **Risorse esterne della UI.** Anche senza chiavi API, il browser può
  contattare Google Fonts per il carattere Inter e jsDelivr per le immagini
  Twemoji delle reazioni. Questi servizi ricevono l’indirizzo IP del browser
  e la richiesta della risorsa. jsDelivr può quindi vedere quale emoji viene
  caricata.
- **Usa TESWA solo a veicolo fermo**, in un luogo sicuro e nel rispetto
  delle norme locali.

Il software è fornito così com’è, senza garanzie di funzionamento, sicurezza
o continuità del servizio. Le esclusioni di garanzia e le limitazioni di
responsabilità previste dagli articoli 15–17 della [AGPL](LICENSE) valgono
nei limiti consentiti dalla legge applicabile.
