# Tombola for Home Assistant

[Italiano](README.it.md)

The Italian Christmas game in Home Assistant: numbers are drawn and announced on a speaker, players use their phones as cards and a festive board shows the game. Announcements and player pages are in Italian.

## Features
- Random draw, manual or automatic (5-60 seconds)
- Voice announcements with the meaning of each number, in three versions: **Classic**, **Funny** and **Absurd**
- 1 to 6 cards per player on any phone, no app and no account
- Wins (ambo, terno, quaterna, cinquina, tombola) detected, announced and shown on screen
- Full-screen board with animated number, latest numbers, prizes, player list and QR codes
- Audio on each player's phone, optional avatars
- Prize pool in euros split between the five prizes
- Control page to run the game from any browser at home
- QR codes for home Wi-Fi and for mobile data (Nabu Casa or external address)

## Installation
1. Open HACS (Marketplace), search for **Tombola**, download it and restart Home Assistant.
2. If it is not listed: add the custom repository `https://github.com/stefanodr/ha-tombola` (type *Integration*), then download it.
3. Settings → Devices & services → Add integration → **Tombola**. Choose the speaker and a text-to-speech engine.

## Playing
1. Open the board: its link is the `tabellone` attribute of `sensor.tombola_ultimo_numero`.
2. Players scan the QR code, type a name, choose their cards and tap the numbers that come out.
3. Press **Draw** or turn on the automatic draw.
4. After a win the automatic draw restarts by itself after 10 seconds.

The winner has 4 seconds to press "Ho vinto!" before the game announces the win.

**Audio:** the "Audio" button on the card page reads numbers and wins with the phone's voice. It needs the screen on.

**Prize pool:** set it on the control page or with `number.tombola_montepremi` (2.50 € or more, 0 to disable). Higher prizes are never smaller; prizes nobody takes go to the tombola.

With **Detect wins** on (default) you do not need to do anything: the winner is announced. With it off, players press "Ho vinto!" and the game checks their cards.

A player leaves with "Esci". "Remove players" frees every name. "New game" keeps the players and deals new cards.

## Control page
The `regia` attribute of `sensor.tombola_ultimo_numero` opens the board with all the controls, including the meanings version. It works only on the local network. **Do not share it with players.**

## Mobile data
To let players use 4G/5G, open the integration options and enable **Allow playing away from home**. The board shows a second QR code using your Nabu Casa remote address or external URL. Turn the option off after the game.

## Board on a tablet or TV
- **Tablet or PC:** open the board link in a browser, in landscape.
- **TV:** open the link in the TV browser. If you use an integration that can open a URL on your TV (for example `samstream.open_url`), you can add a button for it.

If a link does not open when tapped inside Home Assistant, scan the QR code or paste the link in the browser.

## Entities
| Entity | Purpose |
|---|---|
| `button.tombola_estrai` | Draw a number |
| `button.tombola_ripeti` | Repeat the last number |
| `button.tombola_nuova_partita` | New game |
| `button.tombola_rimuovi_giocatori` | Remove all players |
| `switch.tombola_automatica` | Automatic draw |
| `switch.tombola_segnala_vincite` | Detect wins |
| `number.tombola_intervallo` | Seconds between draws |
| `number.tombola_montepremi` | Prize pool in euros |
| `select.tombola_versione` | `classica`, `divertente`, `assurda` |
| `sensor.tombola_ultimo_numero` | Last number; links to the pages |
| `sensor.tombola_ultimo_premio` | Last prize and winners |

Actions: `tombola.draw`, `tombola.repeat`, `tombola.new_game`, `tombola.remove_players`, `tombola.remove_player` (field `name`).

## Prize pool and audio
Each card costs 0.50 € (`number.tombola_puntata`, 0 to play without money). The pool is the total of the cards, or the fixed amount of `number.tombola_montepremi` (0 = automatic). It is split between the prizes in steps of 50 cents; prizes nobody takes go to the tombola. It can only be changed before the first draw, and with money at stake nobody joins a game already started.

The **Audio** button on the card page makes the phone read numbers and wins with its own voice, while the screen is on.

## Dashboard
Replace CODE with the code found in the `tabellone` attribute. Use a view of type *Panel* to give the board the whole width.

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
      - button.tombola_nuova_partita
      - button.tombola_rimuovi_giocatori
      - sensor.tombola_ultimo_premio
```

## Custom meanings
Create `/config/tombola_smorfia.json`, for example `{"77": "i diavoletti"}`, then reload the integration. It changes the Classic version.

## Security
Player pages need no login and are protected by the game code, which stays the same between games. By default only devices on the local network can use them. With "Allow playing away from home" anyone with the link can join: do not publish links or screenshots of the QR codes. The controls have a separate key and always require the local network.
