"""Seconds between automatic draws."""

from homeassistant.components.number import NumberEntity

from .entity import TombolaEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([Interval(entry.runtime_data, "number", "intervallo")])


class Interval(TombolaEntity, NumberEntity):
    _attr_native_min_value = 5
    _attr_native_max_value = 60
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "s"

    @property
    def native_value(self) -> int:
        return self.manager.interval

    async def async_set_native_value(self, value: float) -> None:
        self.manager.interval = int(value)
        await self.manager.async_changed()
