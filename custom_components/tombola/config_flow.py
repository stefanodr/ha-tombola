"""Config and options flow."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_ALLOW_REMOTE, CONF_BASE_URL, CONF_PLAYER, CONF_TTS, DOMAIN


def _entity(domain: str) -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=domain))


SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PLAYER): _entity("media_player"),
        vol.Required(CONF_TTS): _entity("tts"),
    }
)
OPTIONS_SCHEMA = SCHEMA.extend(
    {
        vol.Optional(CONF_ALLOW_REMOTE, default=False): selector.BooleanSelector(),
        vol.Optional(CONF_BASE_URL): selector.TextSelector(),
    }
)


class TombolaConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="Tombola", data=user_input)
        return self.async_show_form(step_id="user", data_schema=SCHEMA)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return TombolaOptionsFlow()


class TombolaOptionsFlow(OptionsFlow):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(OPTIONS_SCHEMA, current),
        )
