"""Last number and last prize."""

from homeassistant.components.sensor import SensorEntity

from .entity import TombolaEntity
from .game import LEVELS


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [
            LastNumber(manager, "sensor", "ultimo_numero"),
            LastPrize(manager, "sensor", "ultimo_premio"),
        ]
    )


class LastNumber(TombolaEntity, SensorEntity):
    @property
    def native_value(self):
        drawn = self.manager.game.drawn
        return drawn[-1] if drawn else None

    @property
    def extra_state_attributes(self):
        drawn = self.manager.game.drawn
        return {
            "significato": self.manager.smorfia[drawn[-1]] if drawn else None,
            "estratti": list(drawn),
            "giocatori": [p["name"] for p in self.manager.game.players.values()],
            "tabellone": self.manager.url("tabellone"),
            "regia": self.manager.control_url(),
            "cartelle": self.manager.url("gioca"),
            "cartelle_remote": self.manager.url("gioca", remote=True) or None,
        }


class LastPrize(TombolaEntity, SensorEntity):
    @property
    def native_value(self):
        prizes = self.manager.game.prizes
        return LEVELS[prizes[-1]["level"]] if prizes else None

    @property
    def extra_state_attributes(self):
        prizes = self.manager.game.prizes
        return {"vincitori": list(prizes[-1]["winners"]) if prizes else []}
