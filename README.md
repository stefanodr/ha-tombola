# Tombola for Home Assistant

[Italiano](README.it.md)

The Italian Christmas game: numbers are drawn and announced on a speaker (in Italian, with their traditional meaning), players use their phones as cards, a board page shows the game and the QR code to join.

## Installation
1. Open HACS (Marketplace), search for **Tombola**, download it and restart Home Assistant.
2. If it is not listed: add the custom repository `https://github.com/stefanodr/ha-tombola` (type *Integration*), then download it.
3. Settings → Devices & services → Add integration → **Tombola**. Choose the speaker and a text-to-speech engine.

## Playing
- The full board and card links (with the game code) are the `tabellone` and `cartelle` attributes of `sensor.tombola_ultimo_numero`.
- Players scan the QR code on the board, type a name, choose 1-6 cards and tap the numbers.
- "Ho vinto!" checks the win against the drawn numbers, announces it and pauses the automatic draw.
- Actions: `tombola.draw`, `tombola.repeat`, `tombola.new_game`, `tombola.remove_players`, `tombola.remove_player` (name).
- Players leave with "Esci"; `button.tombola_rimuovi_giocatori` removes everyone.

If a link does not open when tapped inside Home Assistant, scan the QR code or paste the link in the browser.

## Mobile data
Enable "Allow playing away from home": the board shows a second QR code using your Nabu Casa or external address.

## Control page
The `regia` attribute of `sensor.tombola_ultimo_numero` opens the board with the game buttons. It works only on the local network. Do not share it with players.

## Versions and wins
`select.tombola_versione` chooses Classic, Funny or Absurd meanings. With `switch.tombola_segnala_vincite` on, wins are announced automatically.

## Dashboard
Replace CODE with the code found in the `tabellone` attribute.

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

## Custom meanings
Create `/config/tombola_smorfia.json`, for example `{"77": "i diavoletti"}`, then reload the integration.

## Security
The player pages need no login and are protected by the game code. By default only devices on the local network can use them. The option "Allow playing away from home" removes this limit; do not share the link publicly.
