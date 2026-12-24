"""Automatic draw."""

from homeassistant.components.switch import SwitchEntity

from .entity import TombolaEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [
            AutoSwitch(manager, "switch", "automatica"),
            WinSwitch(manager, "switch", "segnala_vincite"),
        ]
    )


class AutoSwitch(TombolaEntity, SwitchEntity):
    @property
    def is_on(self) -> bool:
        return self.manager.auto

    async def async_turn_on(self, **kwargs) -> None:
        await self.manager.async_start_auto()

    async def async_turn_off(self, **kwargs) -> None:
        self.manager.async_stop_auto()


class WinSwitch(TombolaEntity, SwitchEntity):
    """Detect and announce wins without waiting for the players."""

    @property
    def is_on(self) -> bool:
        return self.manager.auto_wins

    async def async_turn_on(self, **kwargs) -> None:
        self.manager.auto_wins = True
        await self.manager.async_changed()

    async def async_turn_off(self, **kwargs) -> None:
        self.manager.auto_wins = False
        await self.manager.async_changed()
