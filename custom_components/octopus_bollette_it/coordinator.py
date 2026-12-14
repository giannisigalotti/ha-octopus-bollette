"""Data update coordinator: reads the bills and keeps long-term statistics."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
import logging
from typing import Any

from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import async_add_external_statistics
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD, UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import EnergyConverter, VolumeConverter

from .api import OctopusApiError, OctopusAuthError, OctopusBillsClient
from .const import DOMAIN, ELECTRICITY, UPDATE_INTERVAL
from .models import Bill, SupplyData, parse_account

_LOGGER = logging.getLogger(__name__)

type OctopusBillsConfigEntry = ConfigEntry[OctopusBillsCoordinator]


@dataclass(slots=True)
class AccountData:
    """Billing data of one Octopus account."""

    number: str
    status: str | None
    balance: float | None
    supplies: dict[str, SupplyData] = field(default_factory=dict)


def statistic_id(account_number: str, commodity: str, kind: str) -> str:
    """Return the external statistic id of a supply ("consumption" or "cost")."""
    account = account_number.lower().replace("-", "_")
    return f"{DOMAIN}:{account}_{commodity}_{kind}"


class OctopusBillsCoordinator(DataUpdateCoordinator[dict[str, AccountData]]):
    """Fetch accounts and bills of one Octopus login."""

    config_entry: OctopusBillsConfigEntry

    def __init__(self, hass: HomeAssistant, entry: OctopusBillsConfigEntry) -> None:
        """Create the API client for the entry credentials."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = OctopusBillsClient(
            async_get_clientsession(hass),
            entry.data[CONF_EMAIL],
            entry.data[CONF_PASSWORD],
        )

    async def _async_update_data(self) -> dict[str, AccountData]:
        try:
            accounts = await self.client.async_get_accounts()
            data: dict[str, AccountData] = {}
            for raw in accounts:
                number = raw["number"]
                bills = await self.client.async_get_bills(number)
                balance = raw.get("balance")
                data[number] = AccountData(
                    number=number,
                    status=raw.get("status"),
                    balance=round(balance / 100, 2) if balance is not None else None,
                    supplies=parse_account(number, bills),
                )
        except OctopusAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="auth_failed"
            ) from err
        except OctopusApiError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err

        for account in data.values():
            for supply in account.supplies.values():
                self._import_statistics(supply)
        return data

    def _import_statistics(self, supply: SupplyData) -> None:
        """Write the monthly consumption and cost as external statistics.

        The whole history is rewritten each time (a few dozen rows): this keeps
        the statistics right when Octopus re-bills a past month. Every month is
        stored at local midnight of its first day, so monthly, yearly and
        "compare with previous period" views of the energy dashboard are exact;
        the daily view shows the month on its first day.
        """
        months = supply.months_sorted()
        if not months:
            return
        electricity = supply.commodity == ELECTRICITY
        label = "luce" if electricity else "gas"
        name = f"Octopus {supply.account_number} {label}"
        tz = dt_util.get_default_time_zone()

        consumption_meta = StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=f"{name} consumo",
            source=DOMAIN,
            statistic_id=statistic_id(
                supply.account_number, supply.commodity, "consumption"
            ),
            unit_class=(
                EnergyConverter.UNIT_CLASS
                if electricity
                else VolumeConverter.UNIT_CLASS
            ),
            # Standard cubic metres (Smc) are what the gas meter bills: HA has no
            # Smc unit, so they are stored as m³ (the energy dashboard needs a volume).
            unit_of_measurement=(
                UnitOfEnergy.KILO_WATT_HOUR
                if electricity
                else UnitOfVolume.CUBIC_METERS
            ),
        )
        cost_meta = StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=f"{name} costo",
            source=DOMAIN,
            statistic_id=statistic_id(supply.account_number, supply.commodity, "cost"),
            unit_class=None,
            unit_of_measurement=self.hass.config.currency,
        )

        current = [(u.month, u.quantity, u.cost) for u in months]
        self._write_series(consumption_meta, cost_meta, current, tz)

        # The same months of the previous year, moved forward 12 months: plotted
        # with the series above they give the "this year vs last year" bars.
        previous = supply.previous_year_series()
        if previous:
            self._write_series(
                StatisticMetaData(
                    **{
                        **consumption_meta,
                        "name": f"{name} consumo anno precedente",
                        "statistic_id": f"{consumption_meta['statistic_id']}"
                        "_previous_year",
                    }
                ),
                StatisticMetaData(
                    **{
                        **cost_meta,
                        "name": f"{name} costo anno precedente",
                        "statistic_id": f"{cost_meta['statistic_id']}_previous_year",
                    }
                ),
                previous,
                tz,
            )

    def _write_series(
        self,
        consumption_meta: StatisticMetaData,
        cost_meta: StatisticMetaData,
        series: list[tuple[date, float, float]],
        tz: Any,
    ) -> None:
        consumption: list[StatisticData] = []
        cost: list[StatisticData] = []
        qty_sum = 0.0
        cost_sum = 0.0
        for month, quantity, amount in series:
            start = datetime(month.year, month.month, 1, tzinfo=tz)
            qty_sum += quantity
            cost_sum += amount
            consumption.append(
                StatisticData(start=start, state=quantity, sum=round(qty_sum, 4))
            )
            cost.append(
                StatisticData(start=start, state=amount, sum=round(cost_sum, 2))
            )

        async_add_external_statistics(self.hass, consumption_meta, consumption)
        async_add_external_statistics(self.hass, cost_meta, cost)

    def find_bill(self, bill: str) -> tuple[str, Bill] | None:
        """Return (account number, bill) for a bill number or id."""
        wanted = bill.strip().upper()
        for account in (self.data or {}).values():
            for supply in account.supplies.values():
                for item in supply.bills:
                    if wanted in (item.identifier.upper(), item.id.upper()):
                        return account.number, item
        return None

    async def async_get_pdf_url(self, account_number: str, bill: Bill) -> str | None:
        """Return a fresh temporary PDF link of a bill."""
        return await self.client.async_get_bill_pdf_url(
            account_number, bill.id, bill.bill_type or None, bill.issued
        )

    def diagnostics(self) -> dict[str, Any]:
        """Summary of the coordinator data, without personal data."""
        out: dict[str, Any] = {}
        for index, account in enumerate((self.data or {}).values(), start=1):
            out[f"account_{index}"] = {
                "status": account.status,
                "supplies": {
                    commodity: {
                        "bills": len(supply.bills),
                        "months": len(supply.monthly),
                        "first_month": min(supply.monthly).isoformat()
                        if supply.monthly
                        else None,
                        "last_month": max(supply.monthly).isoformat()
                        if supply.monthly
                        else None,
                        "unit": supply.unit,
                        "comparison": supply.comparison(),
                    }
                    for commodity, supply in account.supplies.items()
                },
            }
        return out


def month_label(day: date) -> str:
    """ISO year-month of a date, e.g. 2026-10."""
    return f"{day.year:04d}-{day.month:02d}"
