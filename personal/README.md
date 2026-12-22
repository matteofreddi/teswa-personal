# TESWA Personal

Per farti guidare da Codex o Claude Code, parti dalla
[guida assistita](../docs/AI-INSTALL.md). Le istruzioni qui sotto sono
valide anche senza un assistente AI.

Servono Docker con Compose v2.24 o successivo, Python 3.9 o successivo,
`curl` e una connessione Internet. Usa container Linux su ARM64 o AMD64.
Su Mac puoi usare Colima con Docker CLI e il plugin Compose oppure Docker Desktop.
Esegui i comandi dalla cartella che contiene `install.py`, con il motore Docker avviato.

[Chiavi API](#chiavi-api) · [Come usare TESWA](#come-usare-teswa) · [Gestione](#gestione) · [Prova locale](#uso-locale-senza-cloudflare)

Prima di configurare o aggiornare TESWA, leggi le
[avvertenze](../README.md#avvertenze-prima-di-installare). Sia in locale sia
con Cloudflare, digita `s` e premi Invio per confermare di averle comprese.
Premendo solo Invio interrompi la procedura senza modifiche. Il controllo
`--check` non richiede conferma.

## Immagine della UI

Il wizard di `main` usa la UI 1.1.1 pubblicata su GHCR. Docker verifica
il digest SHA256 dell’indice e scarica la variante Linux del motore Docker.
Lo stesso percorso vale per installazioni locali, Cloudflare e `--update`.
Se il download fallisce, il wizard conserva la configurazione precedente.
WAHA e cloudflared seguono le proprie regole di aggiornamento.

Per provare modifiche ai sorgenti aggiungi `--build-ui` al comando di
installazione o aggiornamento. La build locale non ha superato i controlli
della distribuzione ufficiale. Al prossimo aggiornamento senza questa
opzione il wizard tornerà all’immagine ufficiale.

## Uso in auto con Cloudflare

L'installazione serve una persona e un account WhatsApp. Il server deve
restare acceso per poterlo raggiungere dall'auto.

| Servizio | Funzione |
|---|---|
| `cloudflared` | Apre una connessione in uscita verso Cloudflare e inoltra le richieste a `http://ui:3001`. |
| `ui` | Verifica il token Access e l'email, mostra TESWA e contatta WAHA. |
| `waha` | [WAHA (WhatsApp HTTP API)](../README.md#integrazione-con-waha) gestisce la sessione WhatsApp e conserva sessione e media nei volumi Docker. |

Il Compose usa due reti e zero porte pubblicate sull'host. Solo la UI è
collegata a entrambe. Il router di casa può mantenere chiuse le porte in ingresso.

## 1. Prepara dominio e Zero Trust

1. Crea un account [Cloudflare](https://dash.cloudflare.com/) e
   [registra un dominio](https://developers.cloudflare.com/registrar/get-started/register-domain/).
   Il dominio ha un proprio costo di registrazione e rinnovo. Attendi lo stato
   **Active** in Domains. Scegli un sottodominio libero, per esempio
   `auto.example.org`. Sostituiscilo ovunque con il tuo. Il tunnel creerà
   il record DNS. Lascia libero il nome e mantieni invariati i record di posta.
2. Nello stesso account apri **Zero Trust**, scegli il nome del team e completa
   [la configurazione iniziale](https://developers.cloudflare.com/cloudflare-one/setup/).
   Per uso personale seleziona **Zero Trust Free**. Cloudflare può richiedere
   i dati di pagamento anche per il piano gratuito.
3. Sul server avvia Docker Engine 25 o successivo e verifica che
   `docker info` e `docker compose version` funzionino.
4. Estrai lo ZIP di TESWA Personal e apri un terminale nella cartella che
   contiene `install.py`. Se hai clonato il progetto, entra nella cartella del clone.

Avvia la procedura e tieni aperti terminale e dashboard.

```sh
./install.py
```

## 2. Proteggi il sottodominio

1. Apri [Cloudflare One](https://one.dash.cloudflare.com/). Per `casa.cloudflareaccess.com`
   inserisci nel terminale solo `casa`.
2. Abilita [One-time PIN](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/)
   tra i metodi di accesso.
3. In **Access controls → Applications → Add an application** scegli
   **Self-hosted**. Imposta il public hostname su `auto.example.org`, usando
   il tuo dominio. Lascia vuoto il percorso per includere anche API e media.
4. Aggiungi una policy **Allow → Include → Emails** con il solo indirizzo
   personale e seleziona One-time PIN come metodo di login. Evita regole
   Bypass e accessi estesi a tutto il dominio.
5. Salva. Dalla scheda dell'app copia l'[Application Audience (AUD) Tag](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/).
   Inserisci nel terminale hostname, email, nome del team e AUD.

## 3. Crea il tunnel e avvia i servizi

1. Nel [pannello Cloudflare](https://dash.cloudflare.com/) apri
   **Networking → Tunnels**. Crea un tunnel Cloudflared dedicato a TESWA.
2. Seleziona Docker. Dal comando proposto copia solo la stringa dopo
   `--token` nel campo nascosto del terminale. Lo script avvierà il connettore dopo la conferma.
3. Nel terminale arriva il passaggio **3/3 · Funzioni facoltative**.
   Inserisci le [chiavi API](#chiavi-api) o premi Invio per saltarle.
4. Conferma con `s`. La procedura genera la chiave interna WAHA, valida il
   Compose e avvia i servizi. Il primo download può richiedere alcuni minuti.
5. Nel tunnel scegli **Routes → Add route → Published application**.
   Imposta lo stesso hostname di Access, tipo **HTTP**, servizio **ui:3001**.
   Lascia vuoti Path e HTTP Host Header. Il nome `ui` viene risolto da Docker.
   Salva e premi Invio nel terminale. [Guida Cloudflare Tunnel](https://developers.cloudflare.com/tunnel/get-started/)

### Chiavi API

**Quando esegui `./install.py` sul server**, il terminale chiede le chiavi
subito dopo il token del tunnel e prima di confermare l'avvio. Con
`./install.py --local` le stesse domande arrivano dopo la password locale.
Nel browser dell'auto inserisci l'email e il PIN di Access. Le chiavi restano sul server.

| Campo nel terminale | Dove prendere la chiave | Cosa abilita |
|---|---|---|
| **OpenAI per le funzioni AI** | Apri [API keys](https://platform.openai.com/api-keys), seleziona il progetto, scegli **Create new secret key** e copia subito la chiave completa. | Dettatura, miglioramento del testo, lettura, riassunti e assistente vocale. |
| **Geoapify per le mappe** | Apri [My Projects](https://myprojects.geoapify.com/), crea o seleziona un progetto e copia la chiave dalla sezione **API Keys**. | Anteprima delle posizioni condivise nella chat. |

Incolla solo il valore completo nel campo corrispondente e premi Invio.
È normale che durante l'inserimento non appaiano caratteri o asterischi.
Una chiave mascherata con `...` nella dashboard è incompleta.
Alla prima installazione vedrai queste richieste, in ordine.

```text
3/3  Funzioni facoltative. Gli inserimenti sono nascosti.
OpenAI per le funzioni AI (Invio per saltare) >
Geoapify per le mappe (Invio per saltare) >
```

Puoi impostare una sola chiave, entrambe o nessuna. Senza chiavi restano
disponibili chat, foto, vocali WhatsApp, reazioni e link alle posizioni.
La chiave interna di WAHA viene generata automaticamente. Il token di
Cloudflare serve al tunnel e va nel campo precedente.

Per **aggiungere, sostituire o disattivare una chiave**, ripeti `./install.py`
nella stessa cartella, oppure `./install.py --local` per la modalità locale.
Premi Invio per mantenere le impostazioni del proprietario e del tunnel.
Nel campo interessato incolla la nuova chiave, premi Invio per tenere quella
attuale oppure digita `-` per rimuoverla. Conferma con `s`, mantieni la route
esistente, poi ricarica TESWA. Prima di revocare la chiave precedente prova
la funzione corrispondente come descritto al [passaggio 5](#5-verifica-prima-di-usare-teswa-in-auto).

#### Dati e costi

Il server conserva le chiavi in `personal/.env`
(o `personal/.env.local`), in chiaro con permessi `0600`. Evita di condividere
questi file. OpenAI riceve il testo o l'audio usato nelle funzioni AI,
inclusi i messaggi da riassumere. Geoapify riceve le coordinate quando
si carica una mappa. Controlla [la fatturazione API di OpenAI](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)
e [il piano Geoapify](https://www.geoapify.com/get-started-with-maps-api/).
L'interfaccia può richiedere font a Google Fonts ed emoji a jsDelivr.

## 4. Collega WhatsApp

Lo script controlla la connessione del tunnel e il redirect HTTPS ad Access.
Apri il dominio in una finestra privata, inserisci l'email e il PIN. Alla
prima richiesta autorizzata TESWA crea la sessione `default`. Sul telefono
apri **WhatsApp → Dispositivi collegati → Collega un dispositivo** e inquadra
il QR. La sessione è condivisa fra i tuoi browser autorizzati.

## 5. Verifica prima di usare TESWA in auto

- Esegui `./install.py --check`. Controlla la UI, WAHA, il tunnel e il redirect
  ad Access. Per verificare anche il login apri una finestra privata da una
  rete esterna. Prima del PIN deve apparire la pagina di Access.
- Dopo il PIN verifica che compaiano le chat. Invia un testo e un vocale
  alla tua chat personale e controlla che arrivino sul telefono. Prova
  microfono e audio con l'auto parcheggiata.
- Se hai configurato OpenAI, prova dettatura e lettura su un testo di prova.
  Se hai configurato Geoapify, verifica l'anteprima di una posizione.
- Per aggiornare un'installazione esistente mantieni la route già configurata.
  Ripeti la procedura usando Invio per conservare i valori e verifica la
  connessione senza creare un altro tunnel.

## Come usare TESWA

### Scegli una conversazione

![Home con i contatori dei messaggi non letti e il pulsante Assistente](../docs/home.png)

Nell'esempio ci sono **7 messaggi non letti in 4 chat**. Tocca **Chat di gruppo**
per aprire i gruppi con messaggi da leggere o **Messaggi individuali** per le
conversazioni private con novità. Se cerchi una chat già letta, scegli **Full UI**.

Tocca un nome nell'elenco a destra per leggere la conversazione a sinistra.
Usa **+** per cercare un contatto. La freccia sul divisore nasconde o riapre
l'elenco. Il pulsante **100%** alterna le dimensioni 100%, 85% e 70%.
La casetta riporta alla Home.

### Rispondi e ascolta

![Esempio con nomi inventati e risposta pronta per l'invio](../docs/chat.png)

Tocca **Rispondi** per aprire il campo sopra i messaggi. A veicolo fermo,
autorizza microfono o fotocamera quando il browser lo richiede.

| Cosa vuoi fare | Comandi |
|---|---|
| Scrivere | Digita il testo, controlla il destinatario e tocca **Invia**. |
| Dettare un testo con OpenAI | Tocca **Testo**, parla e fai una pausa. Controlla la trascrizione, modificala se serve e premi **Invia**. |
| Inviare una nota audio | Tocca **Vocale** e poi **Ferma**. Puoi scegliere **Ascolta**, **Annulla** o **Invia vocale**. |
| Mandare una foto | Se la fotocamera è disponibile, tocca **Selfie**, scatta e controlla la foto prima di inviarla. |
| Reagire | Tocca la faccina sotto il messaggio e scegli un'emoji. |
| Ascoltare un messaggio con OpenAI | Tocca l'altoparlante sotto il testo. Quello nella barra in alto regola il feedback vocale dell'assistente. |

### Assistente vocale

Con la chiave OpenAI configurata, tocca **Assistente**, pronuncia il comando
e fai una pausa. Dalla Home prova «Gruppi» o «Tutte le chat». Dentro una
conversazione prova «Leggi gli ultimi due messaggi» oppure «Riassumi».
Per interrompere l'ascolto tocca l'indicatore dell'assistente.

Le anteprime usano dati fittizi e mostrano i comandi AI. Senza OpenAI
i pulsanti **Assistente**, **Testo** e lettura vocale restano nascosti.

## Gestione

Per un passaggio DNS graduale puoi aggiungere un secondo hostname alla stessa
applicazione Access, con la stessa policy e lo stesso AUD. Imposta
`PERSONAL_HOST_ALIAS` in `personal/.env` al nome esatto, senza schema o percorso,
ricrea la UI e solo dopo pubblica la seconda route verso `http://ui:3001`.
I due nomi condividono la sessione WhatsApp. Le richieste POST devono provenire
dallo stesso hostname che le riceve. Rimuovi la variabile e ricrea la UI quando
il secondo nome non serve più.

Esegui questi comandi dalla radice del progetto.

Dalla versione 1.1.0 puoi usare `./install.py --update` per applicare i
sorgenti già scaricati mantenendo le impostazioni e creando un backup
automatico. Aggiungi `--local` in modalità locale. Per cambiare chiavi usa
il wizard classico dopo un backup. Consulta [backup e ripristino](../docs/AI-INSTALL.md#4-aggiornamento-e-ripristino).

| Operazione | Comando |
|---|---|
| Controllare i servizi, il tunnel e il redirect | `./install.py --check` |
| Riconfigurare o aggiornare dopo aver scaricato il nuovo codice | `./install.py` |
| Fermare i servizi conservando i volumi | `docker compose -p teswa-personal -f personal/compose.yaml stop` |
| Riavviare i servizi | `docker compose -p teswa-personal -f personal/compose.yaml up -d` |

A ogni installazione o riconfigurazione confermata, anche con `--local`,
il wizard aggiorna WAHA da Docker Hub usando il tag `arm` su ARM64 o `latest`
su AMD64. Serve una connessione anche se l’immagine è già presente.
Se il download fallisce, la procedura si ferma prima di sostituire la
configurazione o riavviare i servizi. Il comando `--check` non scarica immagini.
Per aggiornare WAHA avvia di nuovo il wizard nella stessa modalità.

Al secondo avvio Invio mantiene i valori salvati. Per disattivare un servizio
facoltativo inserisci `-` nel campo della sua chiave. Conserva una copia protetta
di `personal/.env` e dei volumi `teswa-personal_sessions` e `teswa-personal_media`.
Il file contiene segreti in chiaro, è escluso da Git e viene scritto con permessi
`0600`. Anche chi amministra Docker può leggere le credenziali dei container.
Evita di condividere l'output completo di `docker compose config` o `docker inspect`.

Se il controllo fallisce dopo aver creato la route, attendi la propagazione DNS
e ripeti `./install.py --check`. Per un errore 502 controlla la destinazione
`http://ui:3001`. Per un 403 dopo il PIN verifica hostname, team, AUD ed email.
Quando cambi proprietario scollega prima TESWA da WhatsApp e usa una nuova
installazione con volumi separati.

## Uso locale senza Cloudflare

Usa Docker Engine 28 o successivo con la porta 3001 libera. Esegui

```sh
./install.py --local
```

1. Scegli una password dedicata di 16–128 caratteri e confermala. Premi Invio per
   saltare le chiavi facoltative. Conferma l'avvio di UI e WAHA con `s`.
2. Apri [TESWA locale](http://127.0.0.1:3001) sullo stesso computer. Inserisci
   `teswa` e la password scelta. Sul telefono apri **WhatsApp → Dispositivi
   collegati → Collega un dispositivo** e inquadra il QR.
3. Controlla l'installazione con `./install.py --local --check`. Per modificare
   password o chiavi ripeti `./install.py --local`. Invio mantiene i valori.

La UI è in HTTP e ascolta solo sul loopback dell'host. Non pubblicare questa
porta su Internet o sulla LAN. Per l'auto usa la modalità HTTPS descritta sopra.
La modalità locale usa il progetto `teswa-personal-local`, il file protetto
`personal/.env.local` e i volumi `teswa-personal-local_sessions` e
`teswa-personal-local_media`. Conserva copie protette del file e dei volumi.
Il file contiene anche la password in chiaro. I browser possono conservare
le credenziali HTTP fino alla chiusura. Usa un profilo privato su PC condivisi.

Per fermare e riavviare la versione locale conservando i dati usa

```sh
docker compose --env-file personal/.env.local -f personal/local.yaml stop
docker compose --env-file personal/.env.local -f personal/local.yaml up -d
```

Le due modalità hanno sessioni separate. Se le usi entrambe devi associare
due dispositivi. Per aggiornare una copia esistente conserva i suoi file
`.env` o `.env.local` e copia anche `personal/services.yaml`.
