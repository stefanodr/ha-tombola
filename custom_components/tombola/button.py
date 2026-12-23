"""Buttons: draw, repeat, new game."""

from homeassistant.components.button import ButtonEntity

from .entity import TombolaEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities(
        TombolaButton(entry.runtime_data, key, action)
        for key, action in (
            ("estrai", "async_draw"),
            ("ripeti", "async_repeat"),
            ("nuova_partita", "async_new_game"),
            ("rimuovi_giocatori", "async_remove_players"),
        )
    )


class TombolaButton(TombolaEntity, ButtonEntity):
    def __init__(self, manager, key: str, action: str) -> None:
        super().__init__(manager, "button", key)
        self._action = action

    async def async_press(self) -> None:
        await getattr(self.manager, self._action)()
