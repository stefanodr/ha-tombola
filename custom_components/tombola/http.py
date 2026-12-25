"""Public pages for players and board, protected by the game code."""

from __future__ import annotations

import hmac
import ipaddress
from http import HTTPStatus
from pathlib import Path
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.network import is_cloud_connection

from .const import CONF_ALLOW_REMOTE, DOMAIN
from .game import LEVELS, GameError, money, win_text
from .manager import TombolaManager

FRONTEND = Path(__file__).parent / "frontend"


def _is_local(hass: HomeAssistant, request: web.Request) -> bool:
    address = ipaddress.ip_address(request.remote or "0.0.0.0")
    return not is_cloud_connection(hass) and (
        address.is_private or address.is_loopback
    )


def _is_admin(
    hass: HomeAssistant, request: web.Request, manager: TombolaManager, key: Any
) -> bool:
    """Controls work only from home, whatever the players are allowed to do."""
    return _is_local(hass, request) and hmac.compare_digest(
        str(key).encode(), manager.game.admin_key.encode()
    )


def _manager(hass: HomeAssistant, request: web.Request, code: Any) -> TombolaManager:
    """Return the manager if this request may use the game."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        raise web.HTTPNotFound
    manager: TombolaManager = entries[0].runtime_data
    if not manager.options.get(CONF_ALLOW_REMOTE) and not _is_local(hass, request):
        raise web.HTTPForbidden(text="Collegati al Wi-Fi di casa")
    if not hmac.compare_digest(str(code).encode(), manager.game.code.encode()):
        raise web.HTTPForbidden(text="Codice non valido: inquadra di nuovo il QR")
    return manager


class PageView(HomeAssistantView):
    requires_auth = False
    url = "/tombola/{page:(gioca|tabellone)}"
    name = "tombola:page"

    def __init__(self, pages: dict[str, str]) -> None:
        self._pages = pages

    async def get(self, request: web.Request, page: str) -> web.Response:
        return web.Response(
            text=self._pages[page],
            content_type="text/html",
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )


class ApiView(HomeAssistantView):
    requires_auth = False
    url = "/api/tombola/{action}"
    name = "api:tombola"

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    async def get(self, request: web.Request, action: str) -> web.Response:
        manager = _manager(self._hass, request, request.query.get("c", ""))
        if action == "qr":
            svg = await manager.async_qr(request.query.get("n") == "wan")
            if svg is None:
                raise web.HTTPNotFound
            return web.Response(body=svg, content_type="image/svg+xml")
        if action != "state":
            raise web.HTTPNotFound
        game = manager.game
        number = game.drawn[-1] if game.drawn else None
        state = {
            "round": game.round,
            "drawn": game.drawn,
            "meaning": manager.smorfia[number] if number else "",
            "prizes": [
                {
                    **p,
                    "label": LEVELS[p["level"]],
                    "money": money(p["amount"]) if p.get("amount") else "",
                    "text": win_text(p),
                    "share": money(p["amount"] // len(p["winners"]))
                    if p.get("amount", 0) >= len(p["winners"])
                    else "",
                }
                for p in game.prizes
            ],
            "amounts": {
                LEVELS[k]: money(v) for k, v in game.amounts().items() if v
            },
            "pot": money(sum(game.amounts().values())) if game.total() else "",
            "stake": money(game.stake) if game.stake and not game.pool else "",
            "avatars": {
                p["name"]: p.get("avatar", "") for p in game.players.values()
            },
            "consecutive": game.consecutive,
            "phrase": manager.phrase(number) if number else "",
            "players": [p["name"] for p in game.players.values()],
            "finished": game.finished,
            "recent": [
                {"number": n, "meaning": manager.smorfia[n]}
                for n in reversed(game.drawn[-6:-1])
            ],
            "remote": bool(manager.url("gioca", remote=True)),
        }
        if _is_admin(self._hass, request, manager, request.query.get("k", "")):
            state["admin"] = {
                "auto": manager.auto,
                "interval": manager.interval,
                "version": manager.version,
                "auto_wins": manager.auto_wins,
                "pool": game.pool / 2,
                "stake": game.stake / 2,
            }
        token = request.query.get("t")
        if token in game.players:
            state["me"] = game.players[token]
        return self.json(state, headers={"Cache-Control": "no-store"})

    async def post(self, request: web.Request, action: str) -> web.Response:
        # A JSON content type forces a CORS preflight for foreign web pages.
        if request.content_type != "application/json":
            raise web.HTTPUnsupportedMediaType
        try:
            body = await request.json()
            manager = _manager(self._hass, request, body.get("c", ""))
            game = manager.game
            if action == "join":
                token = game.join(
                    str(body.get("name", "")),
                    int(body.get("cards", 1)),
                    str(body.get("avatar", "")),
                )
                await manager.async_changed()
                return self.json({"token": token})
            if action == "mark":
                game.mark(str(body.get("t")), int(body["card"]), int(body["number"]))
                await manager.async_changed()
                return self.json({})
            if action == "leave":
                game.leave(str(body.get("t")))
                await manager.async_changed()
                return self.json({})
            if action == "control":
                if not _is_admin(self._hass, request, manager, body.get("k", "")):
                    return self.json_message("Non autorizzato", HTTPStatus.FORBIDDEN)
                await manager.async_command(str(body.get("cmd")))
                return self.json({})
            if action == "claim":
                return self.json(await manager.async_claim(str(body.get("t"))))
        except GameError as err:
            return self.json_message(str(err), HTTPStatus.CONFLICT)
        except HomeAssistantError as err:
            return self.json_message(str(err), HTTPStatus.CONFLICT)
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.json_message("Richiesta non valida", HTTPStatus.BAD_REQUEST)
        raise web.HTTPNotFound


def _read_pages() -> dict[str, str]:
    return {
        name: (FRONTEND / f"{name}.html").read_text(encoding="utf-8")
        for name in ("gioca", "tabellone")
    }


async def async_register_views(hass: HomeAssistant) -> None:
    pages = await hass.async_add_executor_job(_read_pages)
    hass.http.register_view(PageView(pages))
    hass.http.register_view(ApiView(hass))
