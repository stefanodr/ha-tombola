# Tombola per Home Assistant

[English](README.md)

La tombola di Natale: i numeri vengono estratti e annunciati su un altoparlante con il loro significato, i giocatori usano il telefono come cartella e un tabellone mostra la partita e il QR code per partecipare.

## Installazione
1. Apri HACS (Marketplace), cerca **Tombola**, scaricala e riavvia Home Assistant.
2. Se non compare: aggiungi il repository personalizzato `https://github.com/stefanodr/ha-tombola` (tipo *Integrazione*) e scaricala.
3. Impostazioni → Dispositivi e servizi → Aggiungi integrazione → **Tombola**. Scegli altoparlante e sintesi vocale.

## Come si gioca
- I link di tabellone e cartelle (con il codice partita) sono negli attributi `tabellone` e `cartelle` di `sensor.tombola_ultimo_numero`.
- I giocatori inquadrano il QR sul tabellone, scrivono il nome, scelgono da 1 a 6 cartelle e toccano i numeri.
- "Ho vinto!" controlla la vincita sui numeri estratti, la annuncia e mette in pausa l'estrazione automatica.
- Azioni: `tombola.draw`, `tombola.repeat`, `tombola.new_game`, `tombola.remove_players`, `tombola.remove_player` (name).
- Il giocatore esce con "Esci"; `button.tombola_rimuovi_giocatori` toglie tutti.

Se un link toccato dentro Home Assistant non si apre, inquadra il QR o incollalo nel browser.

## Dati mobili
Attiva "Permetti di giocare anche fuori casa": il tabellone mostra un secondo QR con l'indirizzo Nabu Casa o esterno.

## Pagina di regia
L'attributo `regia` di `sensor.tombola_ultimo_numero` apre il tabellone con i comandi. Funziona solo dalla rete locale. Non condividerlo con i giocatori.

## Versioni e vincite
`select.tombola_versione` sceglie tra Classica, Divertente e Assurda. Con `switch.tombola_segnala_vincite` acceso le vincite sono annunciate da sole.

## Dashboard
Sostituisci CODE con il codice che trovi nell'attributo `tabellone`.

```yaml
type: vertical-stack
cards:
  - type: entities
    entities:
      - sensor.tombola_ultimo_numero
      - button.tombola_estrai
      - button.tombola_ripeti
      - switch.tombola_automatica
      - number.tombola_intervallo
      - sensor.tombola_ultimo_premio
      - button.tombola_nuova_partita
  - type: iframe
    url: /tombola/tabellone?c=CODE
    aspect_ratio: 150%
```

## Significati personalizzati
Crea `/config/tombola_smorfia.json`, per esempio `{"77": "i diavoletti"}`, poi ricarica l'integrazione.

## Sicurezza
Le pagine dei giocatori non richiedono login e sono protette dal codice partita. Di default funzionano solo dalla rete locale. L'opzione "Permetti di giocare anche fuori casa" toglie il limite; non pubblicare il link.
