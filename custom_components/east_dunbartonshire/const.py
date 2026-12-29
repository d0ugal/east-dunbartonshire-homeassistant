"""Constants for the East Dunbartonshire integration."""

from datetime import timedelta

DOMAIN = "east_dunbartonshire"

# The council website is fetched daily, or sooner after a failed fetch.
UPDATE_INTERVAL = timedelta(hours=24)
RETRY_INTERVAL = timedelta(hours=1)

CONF_UPRN = "uprn"
CONF_ADDRESS = "address"
DEFAULT_NAME = "Home"

BIN_TYPES = {
    "food-caddy": "Food caddy",
    "garden-bin": "Green bin",
    "rubbish-bin": "Grey bin",
    "plastic-bin": "Brown bin",
    "recycling-bin": "Blue bin",
}
