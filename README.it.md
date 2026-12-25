# Tombola per Home Assistant

[English](README.md)

La tombola di Natale in Home Assistant: i numeri vengono estratti e annunciati su un altoparlante, i giocatori usano il telefono come cartella e un tabellone festivo mostra la partita.

## Funzioni
- Estrazione casuale, manuale o automatica (5-60 secondi)
- Annunci vocali con il significato di ogni numero, in tre versioni: **Classica**, **Divertente** e **Assurda**
- Da 1 a 6 cartelle per giocatore su qualsiasi telefono, senza app né account
- Vincite (ambo, terno, quaterna, cinquina, tombola) riconosciute, annunciate e mostrate a schermo
- Tabellone a tutto schermo con numero animato, ultimi usciti, premi, elenco giocatori e QR code
- Audio sul telefono di ogni giocatore, avatar facoltativi
- Puntata a cartella e montepremi in euro diviso tra i cinque premi
- Classifica finale dopo la tombola: giocatore, vincita e importo
- Regola facoltativa: solo numeri consecutivi
- Pagina di regia per gestire la partita da qualsiasi browser di casa
- QR code per il Wi-Fi di casa e per i dati mobili (Nabu Casa o indirizzo esterno)

## Installazione
1. Apri HACS (Marketplace), cerca **Tombola**, scaricala e riavvia Home Assistant.
2. Se non compare: aggiungi il repository personalizzato `https://github.com/stefanodr/ha-tombola` (tipo *Integrazione*) e scaricala.
3. Impostazioni → Dispositivi e servizi → Aggiungi integrazione → **Tombola**. Scegli altoparlante e sintesi vocale.

## Come si gioca
1. Apri il tabellone: il link è l'attributo `tabellone` di `sensor.tombola_ultimo_numero`.
2. I giocatori inquadrano il QR, scrivono il nome, scelgono le cartelle e toccano i numeri usciti.
3. Premi **Estrai** o attiva l'estrazione automatica.
4. Dopo una vincita l'estrazione automatica riparte da sola dopo 10 secondi.

Con **Segnala vincite** acceso (di default) il gioco aspetta 6 secondi, per dare al vincitore il tempo di premere "Ho vinto!", poi lo annuncia lui. Se è spento, il giocatore preme "Ho vinto!" e il gioco controlla le sue cartelle.

Un giocatore esce con "Esci". "Rimuovi giocatori" libera tutti i nomi. "Nuova partita" mantiene i giocatori e distribuisce nuove cartelle.

## Numeri consecutivi
Di norma per ambo, terno e quaterna bastano numeri in qualsiasi posizione della stessa riga. Con `switch.tombola_numeri_consecutivi` acceso devono essere vicini nella riga (le caselle vuote si saltano). Cinquina e tombola non cambiano, quindi la partita non dura di più: arrivano solo più tardi i premi minori. Si cambia prima della prima estrazione.

## Montepremi
- **Puntata:** ogni cartella costa 0,50 € (`number.tombola_puntata`; 0 per giocare senza soldi).
- **Totale:** è la somma delle cartelle in gioco, oppure la cifra fissa di `number.tombola_montepremi` (0 = automatico).
- **Divisione:** a scaglioni di 50 centesimi, con la quota più alta alla tombola. Sotto i 2,50 € sono pagati solo i premi più alti.
- **Premi non assegnati:** vanno alla tombola. In caso di pari merito il premio si divide.
- **Quando si cambia:** solo prima della prima estrazione. Con soldi in gioco non si entra a partita iniziata.

Puntata e montepremi si impostano anche dalla pagina di regia. Il gioco fa solo i conti: i soldi si scambiano tra i giocatori.

## Audio e avatar
Il pulsante **Audio** in fondo alla pagina delle cartelle fa leggere numeri e vincite al telefono, con la sua voce e a schermo acceso. All'ingresso si può scegliere un avatar, mostrato sul tabellone.

## Pagina di regia
L'attributo `regia` di `sensor.tombola_ultimo_numero` apre il tabellone con tutti i comandi, compresa la versione dei significati. Funziona solo dalla rete locale. **Non condividerlo con i giocatori.**

## Dati mobili
Per far giocare in 4G/5G, apri le opzioni dell'integrazione e attiva **Permetti di giocare anche fuori casa**. Il tabellone mostra un secondo QR con l'indirizzo remoto Nabu Casa o l'URL esterno. Disattiva l'opzione a fine partita.

## Tabellone su tablet o TV
- **Tablet o PC:** apri il link del tabellone in un browser, in orizzontale.
- **TV:** apri il link nel browser della TV. Se usi un'integrazione che sa aprire un indirizzo sulla TV (per esempio `samstream.open_url`), puoi aggiungere un pulsante.

Se un link toccato dentro Home Assistant non si apre, inquadra il QR o incollalo nel browser.

## Entità
| Entità | A cosa serve |
|---|---|
| `button.tombola_estrai` | Estrae un numero |
| `button.tombola_ripeti` | Ripete l'ultimo numero |
| `button.tombola_nuova_partita` | Nuova partita |
| `button.tombola_rimuovi_giocatori` | Rimuove tutti i giocatori |
| `switch.tombola_automatica` | Estrazione automatica |
| `switch.tombola_segnala_vincite` | Segnala vincite |
| `switch.tombola_numeri_consecutivi` | Solo numeri consecutivi |
| `number.tombola_intervallo` | Secondi tra le estrazioni |
| `number.tombola_puntata` | Puntata a cartella in euro |
| `number.tombola_montepremi` | Montepremi fisso in euro (0 = automatico) |
| `select.tombola_versione` | `classica`, `divertente`, `assurda` |
| `sensor.tombola_ultimo_numero` | Ultimo numero; link alle pagine |
| `sensor.tombola_ultimo_premio` | Ultimo premio e vincitori |

Azioni: `tombola.draw`, `tombola.repeat`, `tombola.new_game`, `tombola.remove_players`, `tombola.remove_player` (campo `name`).

## Dashboard
Sostituisci CODE con il codice che trovi nell'attributo `tabellone`. Usa una vista di tipo *Pannello* per dare al tabellone tutta la larghezza.

```yaml
type: vertical-stack
cards:
  - type: iframe
    url: /tombola/tabellone?c=CODE
    aspect_ratio: 48%
  - type: entities
    entities:
      - button.tombola_estrai
      - button.tombola_ripeti
      - switch.tombola_automatica
      - number.tombola_intervallo
      - switch.tombola_segnala_vincite
      - select.tombola_versione
      - number.tombola_puntata
      - number.tombola_montepremi
      - button.tombola_nuova_partita
      - button.tombola_rimuovi_giocatori
      - sensor.tombola_ultimo_premio
```

## Significati personalizzati
Crea `/config/tombola_smorfia.json`, per esempio `{"77": "i diavoletti"}`, poi ricarica l'integrazione. Modifica la versione Classica.

## Sicurezza
Le pagine dei giocatori non richiedono login e sono protette dal codice partita, che resta uguale tra una partita e l'altra. Di default funzionano solo dalla rete locale. Con "Permetti di giocare anche fuori casa" chiunque abbia il link può entrare: non pubblicare link o screenshot dei QR. I comandi hanno una chiave separata e richiedono sempre la rete locale.
