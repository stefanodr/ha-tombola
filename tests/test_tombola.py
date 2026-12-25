"""End to end tests."""

import asyncio

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.tombola.game import (
    Game,
    GameError,
    make_card,
    money,
    split_pool,
    spoken_money,
    win_text,
)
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


def test_pool():
    for units in range(5, 2001):
        parts = list(split_pool(units).values())
        assert sum(parts) == units and min(parts) >= 1 and parts == sorted(parts)
        assert units < 15 or len(set(parts)) == 5
    assert spoken_money(3) == "1 euro e 50 centesimi" and money(3) == "1,50 €"
    assert "a testa" in win_text({"level": 2, "winners": ["A", "B"], "amount": 4})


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


def test_money():
    for units in range(0, 400):
        parts = list(split_pool(units).values())
        assert sum(parts) == units and parts == sorted(parts)
        if units >= 15:
            assert len(set(parts)) == 5
    game = Game()
    anna = game.join("Anna", 3)
    game.join("Bruno", 6)
    assert game.stake == 1 and game.total() == 9  # 9 cards at 50 cents
    game.draw()
    assert game.locked == 9
    with pytest.raises(GameError):
        game.join("Carla", 1)
    with pytest.raises(GameError):
        game.set_stake(1)
    # Prizes nobody took go to the tombola: the whole pool is paid.
    game.drawn = [n for row in game.players[anna]["cards"][0] for n in row if n]
    assert game.claim(anna)["prize"]["amount"] == 9
    game.new_game()
    game.set_stake(1)
    assert game.total() == 18
    game.set_pool(20)
    assert game.total() == 40


async def test_integration(hass, hass_client_no_auth, hass_storage, monkeypatch):
    monkeypatch.setattr("custom_components.tombola.manager.CLAIM_WAIT", 0)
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
    assert hass.states.get("switch.tombola_automatica").state == "on"  # goes on
    assert hass.states.get("sensor.tombola_ultimo_premio").state == "cinquina"
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.tombola_automatica"}, blocking=True)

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

    # Prize pool, avatars and the delay before announcing.
    assert await press("new_game") == 200
    assert await press("pool:-1") == 409 and await press("pool:nan") == 409
    assert await press("pool:20") == 200
    manager.game.players = {}
    reply = await client.post("/api/tombola/join", json={"c": code, "name": "Carla", "cards": 1, "avatar": "👵"})
    carla = (await reply.json())["token"]
    row = [n for n in manager.game.players[carla]["cards"][0][0] if n]
    state = await (await client.get(f"/api/tombola/state?c={code}&t={carla}")).json()
    assert state["avatars"] == {"Carla": "👵"} and state["amounts"]["ambo"] == "1,50 €"
    monkeypatch.setattr("custom_components.tombola.manager.CLAIM_WAIT", 0.3)
    manager.game.drawn = [n for n in range(1, 91) if n not in row[1:]]
    draw = hass.async_create_task(hass.services.async_call("tombola", "draw", {}, blocking=True))
    await asyncio.sleep(0.1)
    assert not manager.game.prizes  # not said yet: the player can declare it
    reply = await client.post("/api/tombola/claim", json={"c": code, "t": carla})
    assert "Carla ha fatto" in (await reply.json())["text"]
    await draw
    assert len(manager.game.prizes) == 1

    # The automatic draw goes on by itself after a win.
    monkeypatch.setattr("custom_components.tombola.manager.CLAIM_WAIT", 0)
    monkeypatch.setattr("custom_components.tombola.manager.WIN_PAUSE", 0.2)
    assert await press("new_game") == 200
    row = [n for n in manager.game.players[carla]["cards"][0][0] if n]
    manager.game.drawn = [n for n in range(1, 91) if n not in row[1:]]
    await manager.async_start_auto()
    await asyncio.sleep(0.6)
    assert manager.auto and manager.game.prizes and len(manager.game.drawn) >= 88
    manager.async_stop_auto()
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == "form"
    assert await hass.config_entries.async_unload(entry.entry_id)


def test_consecutive():
    game = Game()
    token = game.join("Anna", 1)
    row = [n for n in game.players[token]["cards"][0][0] if n]
    game.drawn = [row[0], row[2]]
    assert game._best(game.players[token]) == 2
    with pytest.raises(GameError):
        game.set_consecutive(True)
    game.drawn = []
    game.set_consecutive(True)
    assert Game(game.as_dict()).consecutive
    game.drawn = [row[0], row[2]]
    assert game._best(game.players[token]) < 2
    game.drawn = [row[0], row[2], row[3]]
    assert game._best(game.players[token]) == 2
    game.drawn = row
    assert game._best(game.players[token]) == 5
