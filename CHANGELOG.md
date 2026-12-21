# Cronologia delle versioni

## In sviluppo

- Il wizard aggiorna WAHA da Docker Hub a ogni configurazione confermata
  su ARM64 e AMD64. Se il download fallisce, conserva la configurazione precedente.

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
