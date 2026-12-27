"""Constants for the Legrand Green'up Home integration."""

from datetime import timedelta

DOMAIN = "greenup_home"

API_BASE_URL = "https://api.netatmo.com"
OAUTH2_AUTHORIZE = f"{API_BASE_URL}/oauth2/authorize"
OAUTH2_TOKEN = f"{API_BASE_URL}/oauth2/token"

# read_boreal covers the charging station itself. read_magellan covers the
# Legrand gateway it may be bridged through. Both are read-only.
SCOPE_CHARGER = "read_boreal"
SCOPES = (SCOPE_CHARGER, "read_magellan")

CHARGER_TYPE = "NLEVSE"

# Netatmo allows 500 requests per hour and per user.
STATUS_INTERVAL = timedelta(seconds=60)
TOPOLOGY_INTERVAL = timedelta(hours=1)

# Codes observed on a real station (firmware 94) over a full night. They differ
# from the ones in pyatmo:
#   1: plugged in, outside the scheduled hours, 0 W
#   2: scheduled hours, but the car no longer draws power, 0 W
#   3: scheduled charge, about 7 kW
#   4: charge forced by the user, about 6.6 kW
STATUS_CODES = {
    0: "available",
    1: "waiting",
    2: "finished",
    3: "charging",
    4: "charging_forced",
}
CHARGER_STATUSES = (
    "available",
    "waiting",
    "charging",
    "charging_forced",
    "finished",
    "error",
)
CHARGING_STATUSES = ("charging", "charging_forced")
