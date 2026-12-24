"""Pure game logic, independent from Home Assistant."""

from __future__ import annotations

import random
import secrets
from typing import Any

LEVELS = {2: "ambo", 3: "terno", 4: "quaterna", 5: "cinquina", 15: "tombola"}
MAX_CARDS = 6
MAX_PLAYERS = 60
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

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "admin_key": self.admin_key,
            "round": self.round,
            "drawn": self.drawn,
            "players": self.players,
            "prizes": self.prizes,
        }

    @property
    def finished(self) -> bool:
        return len(self.drawn) >= 90 or any(p["level"] == 15 for p in self.prizes)

    def draw(self) -> int:
        if self.finished:
            raise GameError("La partita è finita: iniziane una nuova")
        number = _RNG.choice([n for n in range(1, 91) if n not in self.drawn])
        self.drawn.append(number)
        return number

    def new_game(self) -> None:
        """Start again, keeping the players with fresh cards."""
        self.round += 1
        self.drawn = []
        self.prizes = []
        for player in self.players.values():
            count = len(player["cards"])
            player["cards"] = [make_card() for _ in range(count)]
            player["marks"] = [[] for _ in range(count)]

    def join(self, name: str, cards: int) -> str:
        name = " ".join(name.split())[:20]
        if not name:
            raise GameError("Scrivi il tuo nome")
        if any(p["name"].casefold() == name.casefold() for p in self.players.values()):
            raise GameError("Nome già usato, scegline un altro")
        if len(self.players) >= MAX_PLAYERS:
            raise GameError("Troppi giocatori")
        cards = min(max(cards, 1), MAX_CARDS)
        token = secrets.token_urlsafe(16)
        self.players[token] = {
            "name": name,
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
            hits = [sum(n in drawn for n in row if n) for row in card]
            best = max(best, 15 if sum(hits) == 15 else max(hits))
        return best

    def check_wins(self) -> dict[str, Any] | None:
        """Award the new prize reached with the last number, ties included."""
        top = self.prizes[-1]["level"] if self.prizes else 1
        scores = {p["name"]: self._best(p) for p in self.players.values()}
        best = max(scores.values(), default=0)
        if best < 2 or best <= top:
            return None
        prize = {
            "level": best,
            "draw": len(self.drawn),
            "winners": [name for name, score in scores.items() if score == best],
        }
        self.prizes.append(prize)
        return prize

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
                return {"level": last["level"], "name": player["name"]}
        if best < 2 or (last and best <= last["level"]):
            nxt = next(
                (v for k, v in LEVELS.items() if k > (last["level"] if last else 0)),
                "tombola",
            )
            raise GameError(f"Non ancora: si gioca per {nxt}")
        self.prizes.append(
            {"level": best, "draw": len(drawn), "winners": [player["name"]]}
        )
        return {"level": best, "name": player["name"]}
