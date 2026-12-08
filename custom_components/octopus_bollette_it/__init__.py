"""Octopus Energy Italia bills (bollette) integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
import voluptuous as vol

from .api import OctopusApiError
from .const import ATTR_BILL, ATTR_CONFIG_ENTRY_ID, DOMAIN, SERVICE_GET_BILL_PDF
from .coordinator import OctopusBillsConfigEntry, OctopusBillsCoordinator
from .views import OctopusBillPdfView

PLATFORMS: list[Platform] = [Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

GET_BILL_PDF_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Required(ATTR_BILL): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the integration services."""

    async def get_bill_pdf(call: ServiceCall) -> ServiceResponse:
        entry = hass.config_entries.async_get_entry(call.data[ATTR_CONFIG_ENTRY_ID])
        if (
            entry is None
            or entry.domain != DOMAIN
            or entry.state is not ConfigEntryState.LOADED
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="entry_not_loaded"
            )
        coordinator: OctopusBillsCoordinator = entry.runtime_data
        found = coordinator.find_bill(call.data[ATTR_BILL])
        if found is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="bill_not_found",
                translation_placeholders={"bill": call.data[ATTR_BILL]},
            )
        account_number, bill = found
        try:
            url = await coordinator.async_get_pdf_url(account_number, bill)
        except OctopusApiError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="pdf_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        if not url:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="pdf_failed",
                translation_placeholders={"error": "no PDF available"},
            )
        return {"account": account_number, "bill_id": bill.id, "url": url}

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_BILL_PDF,
        get_bill_pdf,
        schema=GET_BILL_PDF_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.http.register_view(OctopusBillPdfView())
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: OctopusBillsConfigEntry
) -> bool:
    """Set up an Octopus login from a config entry."""
    coordinator = OctopusBillsCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: OctopusBillsConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
