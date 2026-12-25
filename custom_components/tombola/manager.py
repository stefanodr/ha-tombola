"""Glue between the game and Home Assistant."""

from __future__ import annotations

import asyncio
import io
import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import segno

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.storage import Store

from .const import (
    CLAIM_WAIT,
    CONF_ALLOW_REMOTE,
    CONF_BASE_URL,
    CONF_PLAYER,
    CONF_TTS,
    DEFAULT_INTERVAL,
    DOMAIN,
    SMORFIA_FILE,
    WIN_PAUSE,
)
from .game import Game, GameError, win_text
from .smorfia import DEFAULT_VERSION, SMORFIA, VERSIONS

_LOGGER = logging.getLogger(__name__)


def _load_smorfia(path: str) -> dict[int, str]:
    texts = dict(SMORFIA)
    file = Path(path)
    if file.is_file():
        try:
            custom = json.loads(file.read_text(encoding="utf-8"))
            texts.update(
                {int(k): str(v) for k, v in custom.items() if 1 <= int(k) <= 90}
            )
        except (ValueError, OSError, AttributeError) as err:
            _LOGGER.warning("Invalid %s: %s", path, err)
    return texts


def _qr_svg(url: str) -> bytes:
    buffer = io.BytesIO()
    segno.make(url, error="m").save(buffer, kind="svg", scale=8, border=2, light="#fff")
    return buffer.getvalue()


class TombolaManager:
    """Own the game, the announcements and the automatic draw."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(hass, 1, DOMAIN)
        self._listeners: list[Callable[[], None]] = []
        self._speak_lock = asyncio.Lock()
        self._auto_task: asyncio.Task | None = None
        self._draw_lock = asyncio.Lock()
        self._win_time: float = 0
        self.interval: int = DEFAULT_INTERVAL
        self.game = Game()
        self.version: str = DEFAULT_VERSION
        self.auto_wins: bool = True
        self._classic: dict[int, str] = dict(SMORFIA)

    @property
    def smorfia(self) -> dict[int, str]:
        """Meanings of the version in use (the custom file edits the classic one)."""
        if self.version == DEFAULT_VERSION:
            return self._classic
        return VERSIONS[self.version]

    async def async_set_version(self, version: str) -> None:
        if version not in VERSIONS:
            raise HomeAssistantError("Versione sconosciuta")
        self.version = version
        await self.async_changed()

    @property
    def options(self) -> dict[str, Any]:
        return {**self.entry.data, **self.entry.options}

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.game = Game(data.get("game"))
        self.interval = data.get("interval", DEFAULT_INTERVAL)
        version = data.get("version", DEFAULT_VERSION)
        self.version = version if version in VERSIONS else DEFAULT_VERSION
        self.auto_wins = data.get("auto_wins", True)
        self._classic = await self.hass.async_add_executor_job(
            _load_smorfia, self.hass.config.path(SMORFIA_FILE)
        )
        await self.async_changed()

    async def async_changed(self) -> None:
        await self._store.async_save(
            {
                "game": self.game.as_dict(),
                "interval": self.interval,
                "version": self.version,
                "auto_wins": self.auto_wins,
            }
        )
        for listener in list(self._listeners):
            listener()

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _local_base(self) -> str:
        base = self.options.get(CONF_BASE_URL, "")
        if base and ".ui.nabu.casa" not in base:
            return base
        try:
            return get_url(self.hass, allow_external=False, allow_cloud=False)
        except NoURLAvailableError:
            return ""

    def _remote_base(self) -> str:
        """Address for players on mobile data, only if the user allows them."""
        if not self.options.get(CONF_ALLOW_REMOTE):
            return ""
        base = self.options.get(CONF_BASE_URL, "")
        if ".ui.nabu.casa" in base:
            return base
        try:
            return get_url(self.hass, allow_internal=False, prefer_cloud=True)
        except NoURLAvailableError:
            return ""

    def url(self, page: str, remote: bool = False) -> str:
        base = self._remote_base() if remote else self._local_base()
        if remote and not base:
            return ""
        return f"{base.rstrip('/')}/tombola/{page}?c={self.game.code}"

    def control_url(self) -> str:
        """Board with the game controls, for the host only."""
        return f"{self.url('tabellone')}&k={self.game.admin_key}"

    async def async_command(self, command: str) -> None:
        """Run a button pressed on the control page."""
        if command == "auto":
            if self.auto:
                self.async_stop_auto()
            else:
                await self.async_start_auto()
        elif command.startswith(("pool:", "stake:")):
            kind, _, value = command.partition(":")
            try:
                euros = float(value.replace(",", "."))
                await getattr(self, f"async_set_{kind}")(euros)
            except (ValueError, OverflowError) as err:
                raise GameError("Importo non valido") from err
        elif command.startswith("version:"):
            await self.async_set_version(command.partition(":")[2])
        elif command == "auto_wins":
            self.auto_wins = not self.auto_wins
            await self.async_changed()
        elif command in ("faster", "slower"):
            step = -1 if command == "faster" else 1
            self.interval = min(max(self.interval + step, 5), 60)
            await self.async_changed()
        elif command in ("draw", "repeat", "new_game", "remove_players"):
            await getattr(self, f"async_{command}")()
        else:
            raise GameError("Comando sconosciuto")

    async def async_qr(self, remote: bool = False) -> bytes | None:
        url = self.url("gioca", remote)
        if not url:
            return None
        return await self.hass.async_add_executor_job(_qr_svg, url)

    async def async_say(self, message: str) -> None:
        """Speak on the configured speaker; failures never stop the game."""
        engine = self.options[CONF_TTS]
        data = {
            "entity_id": engine,
            "media_player_entity_id": self.options[CONF_PLAYER],
            "message": message,
        }
        async with self._speak_lock:
            # Engines disagree on the code for Italian.
            for language in ("it-IT", "it", None):
                extra = {"language": language} if language else {}
                try:
                    await self.hass.services.async_call(
                        "tts", "speak", {**data, **extra}, blocking=True
                    )
                    return
                except (HomeAssistantError, ValueError) as err:
                    error = err
            _LOGGER.warning("Announcement failed: %s", error)

    def phrase(self, number: int) -> str:
        return f"{number}: {self.smorfia[number]}!"

    async def async_set_pool(self, euros: float) -> None:
        try:
            self.game.set_pool(euros)
        except GameError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_changed()

    async def async_set_stake(self, euros: float) -> None:
        try:
            self.game.set_stake(euros)
        except GameError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_changed()

    async def async_set_consecutive(self, enabled: bool) -> None:
        try:
            self.game.set_consecutive(enabled)
        except GameError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_changed()

    async def async_draw(self) -> None:
        async with self._draw_lock:
            try:
                number = self.game.draw()
            except GameError as err:
                raise HomeAssistantError(str(err)) from err
            current = self.game.round
            await self.async_changed()
            await self.async_say(self.phrase(number))
            if not self.auto_wins or not self.game.pending():
                return
            # Give the winner the time to say it first.
            await asyncio.sleep(CLAIM_WAIT)
            if current != self.game.round:
                return
            prizes = self.game.settle()
            if not prizes:
                return
            self._win_time = self.hass.loop.time()
            await self.async_changed()
            for prize in prizes:
                await self.async_say(win_text(prize))

    async def async_repeat(self) -> None:
        if self.game.drawn:
            await self.async_say(self.phrase(self.game.drawn[-1]))

    async def async_new_game(self) -> None:
        self.async_stop_auto()
        self.game.new_game()
        await self.async_changed()
        await self.async_say("Nuova partita! Controllate le cartelle.")

    async def async_remove_players(self) -> None:
        self.game.remove_all()
        await self.async_changed()

    async def async_remove_player(self, name: str) -> None:
        try:
            self.game.remove_by_name(name)
        except GameError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_changed()

    async def async_claim(self, token: str) -> dict[str, Any]:
        win = self.game.claim(token)
        self._win_time = self.hass.loop.time()
        await self.async_changed()
        text = win_text(win.pop("prize"))
        # Do not keep the phone waiting for the speaker.
        self.entry.async_create_background_task(
            self.hass, self.async_say(text), "tombola_win"
        )
        return {**win, "text": text}

    @property
    def auto(self) -> bool:
        return self._auto_task is not None

    async def async_start_auto(self) -> None:
        if self.auto:
            return
        if self.game.finished:
            raise HomeAssistantError("La partita è finita: iniziane una nuova")
        self._auto_task = self.entry.async_create_background_task(
            self.hass, self._auto_loop(), "tombola_auto", eager_start=False
        )
        await self.async_changed()

    @callback
    def async_stop_auto(self) -> None:
        task, self._auto_task = self._auto_task, None
        if task and task is not asyncio.current_task():
            task.cancel()
        for listener in list(self._listeners):
            listener()

    async def _async_wait_next(self, started: float) -> None:
        """Wait the interval, or a fixed pause if somebody has just won."""
        normal = self.hass.loop.time() + self.interval
        while True:
            won = self._win_time >= started
            left = (self._win_time + WIN_PAUSE if won else normal) - (
                self.hass.loop.time()
            )
            if left <= 0:
                return
            await asyncio.sleep(min(left, 0.5))

    async def _auto_loop(self) -> None:
        try:
            while not self.game.finished:
                # Shield: pausing must not cut an announcement in progress.
                started = self.hass.loop.time()
                await asyncio.shield(self.async_draw())
                await self._async_wait_next(started)
        finally:
            if self._auto_task is asyncio.current_task():
                self.async_stop_auto()
