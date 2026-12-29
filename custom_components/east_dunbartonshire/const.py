"""Constants for the East Dunbartonshire integration."""

from datetime import timedelta

DOMAIN = "east_dunbartonshire"

# The council website is fetched daily, or sooner after a failed fetch.
UPDATE_INTERVAL = timedelta(hours=24)
RETRY_INTERVAL = timedelta(hours=1)

CONF_UPRN = "uprn"
CONF_ADDRESS = "address"
DEFAULT_NAME = "Home"

CONF_RADIUS = "radius"
DEFAULT_RADIUS_M = 500

# The council's name for each type of bin, and the key of its translated name.
BIN_TYPES = {
    "food-caddy": "food_caddy",
    "garden-bin": "green_bin",
    "rubbish-bin": "grey_bin",
    "plastic-bin": "brown_bin",
    "recycling-bin": "blue_bin",
}
