"""Constants for the Tombola integration."""

DOMAIN = "tombola"
PLATFORMS = ["button", "number", "select", "sensor", "switch"]
CONF_PLAYER = "media_player"
CONF_TTS = "tts_entity"
CONF_ALLOW_REMOTE = "allow_remote"
CONF_BASE_URL = "base_url"
DEFAULT_INTERVAL = 12
# Seconds left to the player to press "Ho vinto!" before the game says it.
CLAIM_WAIT = 6
# Seconds after a win before the automatic draw goes on.
WIN_PAUSE = 10
SMORFIA_FILE = "tombola_smorfia.json"
