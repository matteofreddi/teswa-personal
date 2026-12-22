# Diagnostica per l’installazione assistita

Esegui `./install.py --doctor --json` dalla radice. Aggiungi `--local` se
stai lavorando in locale. Leggi `ok`, `stage` ed eventualmente `error`.
Non incollare configurazioni, registri completi, token o QR nella chat.

| Segnale | Come procedere |
|---|---|
| `compose`, `docker` o `curl` | Controlla `docker compose version`, `docker context show`, `docker info` e `curl --version` sul server corretto. Verifica che il motore sia avviato. |
| `compose_too_old`, `engine_too_old` | Servono Compose 2.24 o successivo ed Engine 25 o successivo, almeno 28 in locale. Concorda l’aggiornamento con il proprietario. |
| `unsupported_arch`, `linux_containers_required` | Verifica di usare un motore per container Linux su ARM64 o AMD64. |
| `invalid_config` | Usa solo i quattro campi del modello. Sostituisci i segnaposto. Non passare `--config` in locale. |
| `existing_volumes`, `existing_project`, `missing_volumes` | Fermati. Ricontrolla modalità, contesto Docker e directory. Recupera la configurazione originale se mancante. Non creare nuovi volumi per aggirare il controllo. |
| `unsafe_permissions`, `incomplete_config` | Verifica proprietario, tipo di file e permessi senza visualizzarne il contenuto. Servono file regolari privati e directory di backup accessibili solo al proprietario. |
| `already_configured` | Prima controlla con `--check --json`. Se desideri aggiornare i servizi già attivi usa `--update`. |
| `interactive_required`, `cancelled` | Apri personalmente un terminale sul server e ripeti il comando quando vuoi proseguire. Non usare pipe o risposte preregistrate. |
| `access_not_confirmed` | Controlla l’intero hostname e la policy per una singola email. Non creare la route prima di questa verifica. |
| `identity`, `ui_unavailable` | Verifica che la UI originale sia attiva e che la configurazione corrisponda al progetto in esecuzione. |
| `backup` | Controlla spazio libero, volumi, immagini e container. Un backup incompleto senza manifest non è ripristinabile. |
| `pull`, `deploy` | Verifica ghcr.io per la UI e Docker Hub per gli altri servizi. Controlla connettività, spazio e porta 3001 locale. Un errore dopo il download può lasciare la nuova configurazione già salvata. Conserva l’ID di backup e controlla i servizi prima di riprovare. |
| `route`, `health` | Verifica che `ui` sia healthy, WAHA risponda e la route protetta punti a `http://ui:3001`. Controlla il redirect a Cloudflare Access e ripeti `--check --json`. |
| `session_before_update`, `session_not_ready`, `whatsapp` | Attendi l’avvio di WAHA e ripeti il controllo. Se l’account era collegato, evita logout e nuovo abbinamento. Valuta il ripristino con il proprietario. |
| `invalid_backup_id`, `unknown_backup`, `damaged_backup`, `different_image`, `different_owner_or_installation` | Verifica host, ID, disponibilità delle immagini e integrità del backup. Non modificare il manifest o le chiavi per forzare il ripristino. |

Per un errore `operation_failed` o `wizard_failed`, individua la fase con
`stage`. Usa il percorso [di assistenza riservata](../SECURITY.md) se sospetti
un incidente. In caso di installazione parziale senza backup, verifica i file
e la modalità prima di riprendere con il [wizard classico](../personal/README.md).
