"""End to end tests."""

import asyncio

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.tombola.game import Game, GameError, make_card
from custom_components.tombola.smorfia import SMORFIA


@pytest.fixture(autouse=True)
def enable(enable_custom_integrations):
    yield


def test_cards_and_smorfia():
    assert len(SMORFIA) == 90 and SMORFIA[77] == "le gambe delle donne"
    for _ in range(3000):
        card = make_card()
        assert [sum(map(bool, row)) for row in card] == [5, 5, 5]
        for col, values in enumerate(zip(*card)):
            numbers = [n for n in values if n]
            assert numbers and numbers == sorted(numbers)
            assert all(min(n // 10, 8) == col for n in numbers)


def test_prizes():
    game = Game()
    a, b = game.join("Anna", 1), game.join("Bruno", 1)
    with pytest.raises(GameError):
        game.join("anna", 1)
    row_a = [n for n in game.players[a]["cards"][0][0] if n]
    row_b = [n for n in game.players[b]["cards"][0][0] if n]
    with pytest.raises(GameError):
        game.claim(a)
    game.drawn = list(dict.fromkeys(row_a[:2] + row_b[:2]))
    assert game.claim(a)["level"] >= 2
    with pytest.raises(GameError):
        game.claim(a)
    game.drawn = list(dict.fromkeys(n for r in game.players[a]["cards"][0] for n in r if n))
    assert game.claim(a)["level"] == 15 and game.finished
    with pytest.raises(GameError):
        game.draw()


async def test_integration(hass, hass_client_no_auth, hass_storage):
    speak = async_mock_service(hass, "tts", "speak")
    hass.config.components.add("tts")
    hass.config.internal_url = "http://192.168.1.10:8123"
    entry = MockConfigEntry(
        domain="tombola",
        data={"media_player": "media_player.soggiorno", "tts_entity": "tts.cloud"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    manager = entry.runtime_data
    manager.auto_wins = False
    code = manager.game.code
    client = await hass_client_no_auth()

    assert (await client.get("/api/tombola/state?c=wrong")).status == 403
    for page in ("gioca", "tabellone"):
        assert (await client.get(f"/tombola/{page}")).status == 200
    assert b"<svg" in await (await client.get(f"/api/tombola/qr?c={code}")).read()

    reply = await client.post("/api/tombola/join", json={"c": code, "name": "Anna", "cards": 2})
    token = (await reply.json())["token"]
    number = manager.game.players[token]["cards"][0][0]
    number = next(n for n in number if n)
    reply = await client.post("/api/tombola/mark", json={"c": code, "t": token, "card": 0, "number": number})
    assert reply.status == 200
    reply = await client.post("/api/tombola/claim", json={"c": code, "t": token})
    assert reply.status == 409
    assert (await client.post("/api/tombola/join", json=[1])).status == 400

    await hass.services.async_call("button", "press", {"entity_id": "button.tombola_estrai"}, blocking=True)
    assert speak[-1].data["media_player_entity_id"] == "media_player.soggiorno"
    assert str(manager.game.drawn[0]) in speak[-1].data["message"]
    assert hass.states.get("sensor.tombola_ultimo_numero").state == str(manager.game.drawn[0])

    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.tombola_automatica"}, blocking=True)
    await asyncio.sleep(0.05)
    assert len(manager.game.drawn) == 2
    assert hass.states.get("switch.tombola_automatica").state == "on"
    manager.game.drawn = [n for n in manager.game.players[token]["cards"][0][0] if n]
    reply = await client.post("/api/tombola/claim", json={"c": code, "t": token})
    assert reply.status == 200 and (await reply.json())["level"] == 5
    await hass.async_block_till_done()
    assert hass.states.get("switch.tombola_automatica").state == "off"
    assert hass.states.get("sensor.tombola_ultimo_premio").state == "cinquina"

    # Reload keeps the game.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.game.code == code and token in entry.runtime_data.game.players

    await hass.services.async_call("tombola", "new_game", {}, blocking=True)
    assert entry.runtime_data.game.drawn == []

    reply = await client.post("/api/tombola/leave", json={"c": code, "t": token})
    assert reply.status == 200 and not entry.runtime_data.game.players
    entry.runtime_data.game.join("Bruno", 1)
    entry.runtime_data.game.join("Carla", 1)
    await hass.services.async_call("tombola", "remove_player", {"name": "bruno"}, blocking=True)
    assert len(entry.runtime_data.game.players) == 1
    await hass.services.async_call("button", "press", {"entity_id": "button.tombola_rimuovi_giocatori"}, blocking=True)
    assert not entry.runtime_data.game.players

    client = await hass_client_no_auth()
    assert (await client.get(f"/api/tombola/qr?c={code}&n=wan")).status == 404
    hass.config.external_url = "https://casa.example.org"
    hass.config_entries.async_update_entry(entry, options={**entry.data, "allow_remote": True})
    await hass.async_block_till_done()
    manager = entry.runtime_data
    assert manager.url("gioca").startswith("http://192.168.1.10:8123/")
    assert manager.url("gioca", remote=True).startswith("https://casa.example.org/")
    assert (await client.get(f"/api/tombola/qr?c={code}&n=wan")).status == 200
    assert (await (await client.get(f"/api/tombola/state?c={code}")).json())["remote"]
    for _ in range(3):
        manager.game.draw()
    state = await (await client.get(f"/api/tombola/state?c={code}")).json()
    assert [r["number"] for r in state["recent"]] == manager.game.drawn[-2::-1]

    key = manager.game.admin_key
    assert "admin" not in await (await client.get(f"/api/tombola/state?c={code}")).json()
    assert (await (await client.get(f"/api/tombola/state?c={code}&k={key}")).json())["admin"]
    async def press(cmd, k=key):
        return (await client.post("/api/tombola/control", json={"c": code, "k": k, "cmd": cmd})).status
    before = len(manager.game.drawn)
    assert await press("draw", "wrong") == 403 and len(manager.game.drawn) == before
    assert await press("draw") == 200 and len(manager.game.drawn) == before + 1
    interval = manager.interval
    assert await press("slower") == 200 and manager.interval == interval + 1
    assert await press("nope") == 409
    assert await press("new_game") == 200 and not manager.game.drawn
    assert key in manager.control_url() and key not in manager.url("gioca")

    # Versions and automatic wins, with a tie.
    await hass.services.async_call("select", "select_option", {"entity_id": "select.tombola_versione", "option": "assurda"}, blocking=True)
    assert manager.smorfia[1] == "un unicorno in tangenziale"
    assert await press("version:classica") == 200 and manager.smorfia[1] == "l'Italia"
    assert await press("version:boh") == 409
    manager.game.players = {}
    anna = manager.game.join("Anna", 1)
    row = [n for n in manager.game.players[anna]["cards"][0][0] if n]
    manager.game.players["x"] = {**manager.game.players[anna], "name": "Bruno"}
    manager.auto_wins = True
    manager.game.drawn = [n for n in range(1, 91) if n not in row[1:]]
    speak.clear()
    await hass.services.async_call("tombola", "draw", {}, blocking=True)
    assert manager.game.prizes[-1]["winners"] == ["Anna", "Bruno"]
    assert "Anna e Bruno hanno fatto" in speak[-1].data["message"]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == "form"
    assert await hass.config_entries.async_unload(entry.entry_id)
