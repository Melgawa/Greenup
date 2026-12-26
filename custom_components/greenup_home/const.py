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

# Codes observed on a real station (firmware 94). Codes 2 and 3 have not been
# seen yet, so they are reported as unknown rather than guessed. pyatmo maps 4
# to "error", but the station sends it while charging with error code 0.
STATUS_CODES = {0: "available", 1: "waiting", 4: "charging"}
CHARGER_STATUSES = ("available", "waiting", "charging", "finished", "error")
