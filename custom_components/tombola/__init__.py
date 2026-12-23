"""Tombola: the Italian Christmas game for Home Assistant."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, PLATFORMS
from .http import async_register_views
from .manager import TombolaManager

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    await async_register_views(hass)

    async def handle(call: ServiceCall) -> None:
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError("Tombola is not configured")
        method = getattr(entries[0].runtime_data, f"async_{call.service}")
        await method(**call.data)

    for service in ("draw", "repeat", "new_game"):
        hass.services.async_register(DOMAIN, service, handle, vol.Schema({}))
    hass.services.async_register(
        DOMAIN, "remove_players", handle, vol.Schema({})
    )
    hass.services.async_register(
        DOMAIN, "remove_player", handle, vol.Schema({vol.Required("name"): cv.string})
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    manager = TombolaManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    entry.runtime_data.async_stop_auto()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
