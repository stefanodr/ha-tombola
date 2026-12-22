"""Automatic draw."""

from homeassistant.components.switch import SwitchEntity

from .entity import TombolaEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([AutoSwitch(entry.runtime_data, "switch", "automatica")])


class AutoSwitch(TombolaEntity, SwitchEntity):
    @property
    def is_on(self) -> bool:
        return self.manager.auto

    async def async_turn_on(self, **kwargs) -> None:
        await self.manager.async_start_auto()

    async def async_turn_off(self, **kwargs) -> None:
        self.manager.async_stop_auto()
