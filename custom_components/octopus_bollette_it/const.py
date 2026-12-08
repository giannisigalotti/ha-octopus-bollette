"""Constants for the Octopus Energy Italia bills integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "octopus_bollette_it"

GRAPHQL_URL: Final = "https://api.oeit-kraken.energy/v1/graphql/"
REQUEST_TIMEOUT: Final = 60  # seconds
# Kraken JWTs last about an hour; renew a bit earlier.
TOKEN_LIFETIME: Final = timedelta(minutes=50)

# Bills are monthly: polling once every few hours is more than enough.
UPDATE_INTERVAL: Final = timedelta(hours=6)

ELECTRICITY: Final = "electricity"
GAS: Final = "gas"
COMMODITIES: Final = (ELECTRICITY, GAS)

SERVICE_GET_BILL_PDF: Final = "get_bill_pdf"
ATTR_CONFIG_ENTRY_ID: Final = "config_entry_id"
ATTR_BILL: Final = "bill"

# Dashboard strategy ("custom:octopus-bollette"), served to the frontend.
STRATEGY_FILE: Final = "octopus-bollette-strategy.js"
STRATEGY_URL: Final = f"/{DOMAIN}/{STRATEGY_FILE}"

# How many bills are exposed as a sensor attribute (not recorded).
BILLS_IN_ATTRIBUTES: Final = 36
