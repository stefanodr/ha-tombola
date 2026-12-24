"""Seconds between automatic draws."""

from homeassistant.components.number import NumberEntity

from .entity import TombolaEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [
            Interval(manager, "number", "intervallo"),
            PrizePool(manager, "number", "montepremi"),
            Stake(manager, "number", "puntata"),
        ]
    )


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


class PrizePool(TombolaEntity, NumberEntity):
    """Money to share between the prizes."""

    _attr_native_min_value = 0
    _attr_native_max_value = 10000
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = "€"
    _attr_mode = "box"

    @property
    def native_value(self) -> float:
        return self.manager.game.pool / 2

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_pool(value)


class Stake(TombolaEntity, NumberEntity):
    """Price of one card."""

    _attr_native_min_value = 0
    _attr_native_max_value = 50
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = "€"
    _attr_mode = "box"

    @property
    def native_value(self) -> float:
        return self.manager.game.stake / 2

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_stake(value)
