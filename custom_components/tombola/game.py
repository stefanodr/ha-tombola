"""Pure game logic, independent from Home Assistant."""

from __future__ import annotations

import random
import secrets
from typing import Any

LEVELS = {2: "ambo", 3: "terno", 4: "quaterna", 5: "cinquina", 15: "tombola"}
MAX_CARDS = 6
MAX_PLAYERS = 60
AVATARS = ("👨", "👩", "🧔", "👴", "👵", "👦", "👧", "👶", "🐶", "🐱", "🦊", "🐼", "🦁", "🐸", "🐰", "🐷")
# Share of the prize pool for ambo, terno, quaterna, cinquina, tombola.
_WEIGHTS = (0.08, 0.12, 0.18, 0.22)
MIN_POOL = 5  # in half euros: every prize gets at least 50 cents


def split_pool(units: int) -> dict[int, int]:
    """Divide a pool (in half euros) so that higher prizes are never smaller."""
    if units < MIN_POOL:  # not enough for all: the highest prizes first
        return {k: int(i >= MIN_POOL - units) for i, k in enumerate(LEVELS)}
    if units >= 15:
        parts = [1, 2, 3, 4, 5]
        extra = units - 15
        for i, weight in enumerate(_WEIGHTS):
            parts[i] += int(extra * weight)
    else:
        parts = [1, 1, 1, 1, 1]
        for i in (4, 3, 2, 1, 4, 3, 2, 4, 3, 4)[: units - 5]:
            parts[i] += 1
    parts[4] = units - sum(parts[:4])
    return dict(zip(LEVELS, parts))


def money(units: int) -> str:
    """Written amount, e.g. 1,50 €."""
    return f"{units / 2:.2f}".replace(".", ",") + " €"


def spoken_money(units: int) -> str:
    euros, half = divmod(units, 2)
    if not euros:
        return "50 centesimi"
    text = "1 euro" if euros == 1 else f"{euros} euro"
    return f"{text} e 50 centesimi" if half else text


def win_text(prize: dict[str, Any]) -> str:
    """Sentence announcing a prize, with the amount if there is a pool."""
    winners = prize["winners"]
    several = len(winners) > 1
    text = (
        f"{' e '.join(winners)} {'hanno' if several else 'ha'} fatto "
        f"{LEVELS[prize['level']]}"
    )
    amount = prize.get("amount", 0)
    if not amount:
        return f"{text}!"
    if not several:
        return f"{text} e vince {spoken_money(amount)}!"
    share = amount // len(winners)
    if not share:
        return f"{text}! Dividetevi {spoken_money(amount)}."
    rest = amount - share * len(winners)
    tail = f", avanzano {spoken_money(rest)}" if rest else ""
    return f"{text}: {spoken_money(share)} a testa{tail}!"
_RNG = random.SystemRandom()


class GameError(Exception):
    """A request that the rules do not allow."""


def make_card() -> list[list[int]]:
    """Return a 3x9 card (0 = empty): 5 numbers per row, 1-3 per column."""
    counts = [1] * 9
    for _ in range(6):
        counts[_RNG.choice([i for i in range(9) if counts[i] < 3])] += 1
    while True:
        rows = [_RNG.sample(range(3), c) for c in counts]
        if all(sum(r in col for col in rows) == 5 for r in range(3)):
            break
    grid = [[0] * 9 for _ in range(3)]
    for col, used in enumerate(rows):
        low = 1 if col == 0 else col * 10
        high = 90 if col == 8 else col * 10 + 9
        numbers = sorted(_RNG.sample(range(low, high + 1), len(used)))
        for row, number in zip(sorted(used), numbers):
            grid[row][col] = number
    return grid


class Game:
    """State of one tombola game."""

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        data = data or {}
        self.code: str = data.get("code") or secrets.token_urlsafe(6)
        # Separate secret: players know the game code, not this one.
        self.admin_key: str = data.get("admin_key") or secrets.token_urlsafe(12)
        self.round: int = data.get("round", 1)
        self.drawn: list[int] = data.get("drawn", [])
        self.players: dict[str, dict[str, Any]] = data.get("players", {})
        self.prizes: list[dict[str, Any]] = data.get("prizes", [])
        # Money is counted in half euros.
        self.pool: int = data.get("pool", 0)  # fixed by the host, 0 = from cards
        self.stake: int = data.get("stake", 1)  # price of one card
        self.locked: int = data.get("locked", 0)  # pool frozen at the first draw
        # House rule: ambo to quaterna only with neighbouring numbers of a row.
        self.consecutive: bool = data.get("consecutive", False)

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "admin_key": self.admin_key,
            "round": self.round,
            "drawn": self.drawn,
            "players": self.players,
            "prizes": self.prizes,
            "pool": self.pool,
            "stake": self.stake,
            "locked": self.locked,
            "consecutive": self.consecutive,
        }

    @property
    def finished(self) -> bool:
        return len(self.drawn) >= 90 or any(p["level"] == 15 for p in self.prizes)

    def draw(self) -> int:
        if self.finished:
            raise GameError("La partita è finita: iniziane una nuova")
        if not self.drawn:
            self.locked = self.total()
        number = _RNG.choice([n for n in range(1, 91) if n not in self.drawn])
        self.drawn.append(number)
        return number

    def new_game(self) -> None:
        """Start again, keeping the players with fresh cards."""
        self.round += 1
        self.drawn = []
        self.prizes = []
        self.locked = 0
        for player in self.players.values():
            count = len(player["cards"])
            player["cards"] = [make_card() for _ in range(count)]
            player["marks"] = [[] for _ in range(count)]

    def total(self) -> int:
        """Pool: the amount set by the host, or the price of all the cards."""
        cards = sum(len(p["cards"]) for p in self.players.values())
        return self.pool or self.stake * cards

    def _check_not_started(self) -> None:
        if self.drawn and not self.finished:
            raise GameError("Si può cambiare solo prima della prima estrazione")

    def set_pool(self, euros: float) -> None:
        units = int(euros * 2)  # round down to 50 cents
        if not 0 <= units <= 20000:
            raise GameError("Il montepremi va da 0 a 10000 euro")
        self._check_not_started()
        self.pool = units

    def set_stake(self, euros: float) -> None:
        units = int(euros * 2)
        if not 0 <= units <= 100:
            raise GameError("La puntata va da 0 a 50 euro a cartella")
        self._check_not_started()
        self.stake = units

    def set_consecutive(self, enabled: bool) -> None:
        self._check_not_started()
        self.consecutive = enabled

    def amounts(self) -> dict[int, int]:
        # After the tombola the figures of that game stay on screen.
        return split_pool(self.locked if self.drawn else self.total())

    def _award(self, level: int, winners: list[str]) -> dict[str, Any]:
        shares = self.amounts()
        amount = shares[level]
        if level == 15:
            # Prizes nobody took go to the tombola.
            done = {p["level"] for p in self.prizes}
            amount += sum(v for k, v in shares.items() if k < 15 and k not in done)
        prize = {
            "level": level,
            "draw": len(self.drawn),
            "winners": winners,
            "amount": amount,
        }
        self.prizes.append(prize)
        return prize

    def _late_ties(self) -> list[str]:
        """Players who share the prize just given and are not listed yet."""
        last = self.prizes[-1] if self.prizes else None
        if not last or last["draw"] != len(self.drawn):
            return []
        return [
            p["name"]
            for p in self.players.values()
            if p["name"] not in last["winners"] and self._best(p) == last["level"]
        ]

    def pending(self) -> bool:
        """True if somebody has a win that was not declared yet."""
        top = self.prizes[-1]["level"] if self.prizes else 1
        return bool(self._late_ties()) or any(
            self._best(p) > top for p in self.players.values()
        )

    def settle(self) -> list[dict[str, Any]]:
        """Award whatever was not declared in time."""
        result = []
        if late := self._late_ties():
            self.prizes[-1]["winners"].extend(late)
            result.append(self.prizes[-1])
        if prize := self.check_wins():
            result.append(prize)
        return result

    def join(self, name: str, cards: int, avatar: str = "") -> str:
        name = " ".join(name.split())[:20]
        if not name:
            raise GameError("Scrivi il tuo nome")
        if any(p["name"].casefold() == name.casefold() for p in self.players.values()):
            raise GameError("Nome già usato, scegline un altro")
        if len(self.players) >= MAX_PLAYERS:
            raise GameError("Troppi giocatori")
        if self.drawn and self.locked and not self.finished:
            raise GameError("Partita già iniziata: entra alla prossima")
        cards = min(max(cards, 1), MAX_CARDS)
        token = secrets.token_urlsafe(16)
        self.players[token] = {
            "name": name,
            "avatar": avatar if avatar in AVATARS else "",
            "cards": [make_card() for _ in range(cards)],
            "marks": [[] for _ in range(cards)],
        }
        return token

    def leave(self, token: str) -> None:
        """Remove one player and free the name."""
        self.player(token)
        del self.players[token]

    def remove_all(self) -> None:
        self.players = {}

    def remove_by_name(self, name: str) -> None:
        for token, player in list(self.players.items()):
            if player["name"].casefold() == name.strip().casefold():
                del self.players[token]
                return
        raise GameError("Giocatore non trovato")

    def player(self, token: str) -> dict[str, Any]:
        if token not in self.players:
            raise GameError("Giocatore sconosciuto")
        return self.players[token]

    def mark(self, token: str, card: int, number: int) -> None:
        """Toggle a manual mark."""
        player = self.player(token)
        if not 0 <= card < len(player["cards"]) or number < 1:
            raise GameError("Casella non valida")
        if not any(number in row for row in player["cards"][card]):
            raise GameError("Casella non valida")
        marks = player["marks"][card]
        if number in marks:
            marks.remove(number)
        else:
            marks.append(number)

    def _best(self, player: dict[str, Any]) -> int:
        """Highest result of a player's cards with the drawn numbers."""
        drawn = set(self.drawn)
        best = 0
        for card in player["cards"]:
            hits, lines = 0, []
            for row in card:
                run = longest = total = 0
                for number in filter(None, row):  # blank cells do not count
                    run = run + 1 if number in drawn else 0
                    longest = max(longest, run)
                    total += number in drawn
                hits += total
                lines.append(longest if self.consecutive else total)
            best = max(best, 15 if hits == 15 else max(lines))
        return best

    def check_wins(self) -> dict[str, Any] | None:
        """Award the new prize reached with the last number, ties included."""
        top = self.prizes[-1]["level"] if self.prizes else 1
        scores = {p["name"]: self._best(p) for p in self.players.values()}
        best = max(scores.values(), default=0)
        if best < 2 or best <= top:
            return None
        return self._award(
            best, [name for name, score in scores.items() if score == best]
        )

    def claim(self, token: str) -> dict[str, Any]:
        """Check a declared win against the drawn numbers (not the marks)."""
        player = self.player(token)
        drawn = set(self.drawn)
        best = self._best(player)
        last = self.prizes[-1] if self.prizes else None
        if last and player["name"] in last["winners"] and best == last["level"]:
            raise GameError(f"Il tuo {LEVELS[best]} è già segnato!")
        # Ties: the same prize can be shared until the next number is drawn.
        if last and last["draw"] == len(drawn) and best >= last["level"]:
            if player["name"] not in last["winners"] and best == last["level"]:
                last["winners"].append(player["name"])
                return {"level": best, "name": player["name"], "prize": last}
        if best < 2 or (last and best <= last["level"]):
            nxt = next(
                (v for k, v in LEVELS.items() if k > (last["level"] if last else 0)),
                "tombola",
            )
            raise GameError(f"Non ancora: si gioca per {nxt}")
        prize = self._award(best, [player["name"]])
        return {"level": best, "name": player["name"], "prize": prize}
