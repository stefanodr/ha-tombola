"""Which meanings are announced."""

from homeassistant.components.select import SelectEntity

from .entity import TombolaEntity
from .smorfia import VERSIONS


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([Version(entry.runtime_data, "select", "versione")])


class Version(TombolaEntity, SelectEntity):
    _attr_options = list(VERSIONS)

    @property
    def current_option(self) -> str:
        return self.manager.version

    async def async_select_option(self, option: str) -> None:
        await self.manager.async_set_version(option)
