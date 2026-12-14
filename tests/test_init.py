"""Tests of setup, sensors, statistics and the PDF service."""

from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import AsyncMock

from homeassistant.components.http.auth import async_sign_path
from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.octopus_bollette_it.api import OctopusAuthError
from custom_components.octopus_bollette_it.const import DOMAIN
from custom_components.octopus_bollette_it.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import ACCOUNT


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, unique_id: str):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)
    assert entity_id, unique_id
    return hass.states.get(entity_id)


async def test_sensors(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Every supply gets its sensors with the expected values."""
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    slug = ACCOUNT.lower()

    last_bill = _state(hass, f"{slug}_gas_last_bill")
    assert float(last_bill.state) == 110.0
    assert last_bill.attributes["numero"] == "KG-26-TEST0001-022"
    assert last_bill.attributes["unit_of_measurement"] == "EUR"
    assert len(last_bill.attributes["bollette"]) == 22

    assert float(_state(hass, f"{slug}_gas_year_cost").state) == 1010.0
    assert float(_state(hass, f"{slug}_gas_previous_year_cost").state) == 1200.0
    assert float(_state(hass, f"{slug}_gas_year_cost_change").state) == -15.8
    consumption = _state(hass, f"{slug}_gas_last_month_consumption")
    assert float(consumption.state) == 80
    assert consumption.attributes["unit_of_measurement"] == "m³"
    price = _state(hass, f"{slug}_electricity_unit_price")
    assert float(price.state) == 0.3
    assert price.attributes["unit_of_measurement"] == "EUR/kWh"
    assert float(_state(hass, f"{slug}_electricity_last_12_months_cost").state) == 1080
    assert float(_state(hass, f"{slug}_gas_year_variable_unit_price").state) == 1.1235
    year_fixed = _state(hass, f"{slug}_gas_year_fixed_cost")
    assert float(year_fixed.state) == 100.0
    assert year_fixed.attributes["prezzo_senza_quota_fissa_anno_precedente"] == 1.1
    monthly = _state(hass, f"{slug}_gas_last_month_cost").attributes["mesi"]
    assert monthly[-1] == {
        "mese": "2026-10",
        "consumo": 80.0,
        "costo": 100.0,
        "fisso": 10.0,
    }


async def test_statistics(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Monthly consumption and cost are imported as external statistics."""
    await _setup(hass, mock_config_entry)
    await async_wait_recording_done(hass)

    gas_id = f"{DOMAIN}:{ACCOUNT.lower().replace('-', '_')}_gas_consumption"
    cost_id = f"{DOMAIN}:{ACCOUNT.lower().replace('-', '_')}_gas_cost"
    stats = await recorder_mock.async_add_executor_job(
        statistics_during_period,
        hass,
        datetime(2024, 1, 1, tzinfo=dt_util.UTC),
        None,
        {gas_id, cost_id},
        "month",
        None,
        {"change", "sum"},
    )
    assert len(stats[gas_id]) == 22
    assert stats[gas_id][0]["change"] == 100
    assert stats[gas_id][-2]["change"] == 90  # re-billed September
    assert stats[gas_id][-1]["sum"] == 2010  # 12 x 100 + 8 x 80 + 90 + 80
    assert stats[cost_id][-1]["sum"] == 2450.0

    # A second refresh rewrites the same rows instead of adding to them.
    await mock_config_entry.runtime_data.async_refresh()
    await async_wait_recording_done(hass)
    stats = await recorder_mock.async_add_executor_job(
        statistics_during_period,
        hass,
        datetime(2024, 1, 1, tzinfo=dt_util.UTC),
        None,
        {gas_id},
        "month",
        None,
        {"sum"},
    )
    assert stats[gas_id][-1]["sum"] == 2010


async def test_previous_year_statistics(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Last year's months are also stored moved forward by 12 months."""
    await _setup(hass, mock_config_entry)
    await async_wait_recording_done(hass)

    prefix = f"{DOMAIN}:{ACCOUNT.lower().replace('-', '_')}_gas"
    qty_id, cost_id = (
        f"{prefix}_consumption_previous_year",
        f"{prefix}_cost_previous_year",
    )
    stats = await recorder_mock.async_add_executor_job(
        statistics_during_period,
        hass,
        datetime(2024, 1, 1, tzinfo=dt_util.UTC),
        None,
        {qty_id, cost_id},
        "month",
        None,
        {"change"},
    )
    # 2025-01..2025-10 shown on 2026-01..2026-10.
    assert len(stats[qty_id]) == 10
    first = dt_util.as_local(dt_util.utc_from_timestamp(stats[qty_id][0]["start"]))
    assert (first.year, first.month) == (2026, 1)
    assert stats[qty_id][0]["change"] == 100
    assert stats[cost_id][-1]["change"] == 120.0


async def test_pdf_link(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    hass_client_no_auth,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """No link sits in the state; a path signed on demand redirects to the PDF."""
    await _setup(hass, mock_config_entry)
    attrs = _state(hass, f"{ACCOUNT.lower()}_gas_last_bill").attributes
    assert "pdf" not in attrs
    assert all("pdf" not in b for b in attrs["bollette"])

    path = f"/api/{DOMAIN}/pdf/{mock_config_entry.entry_id}/{attrs['id']}"
    signed = async_sign_path(hass, path, timedelta(seconds=30))
    client = await hass_client_no_auth()
    resp = await client.get(signed, allow_redirects=False)
    assert resp.status == 302
    assert resp.headers["Location"] == "https://example.com/bill.pdf"

    # Without the signature the view needs a logged in user.
    resp = await client.get(path, allow_redirects=False)
    assert resp.status == 401


async def test_diagnostics_without_account_numbers(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Diagnostics use neutral keys instead of the account numbers."""
    await _setup(hass, mock_config_entry)
    diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)
    assert list(diag["accounts"]) == ["account_1"]
    assert ACCOUNT not in str(diag)


async def test_get_bill_pdf(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The service returns a fresh PDF link for a bill number."""
    await _setup(hass, mock_config_entry)
    response = await hass.services.async_call(
        DOMAIN,
        "get_bill_pdf",
        {"config_entry_id": mock_config_entry.entry_id, "bill": "kg-26-test0001-022"},
        blocking=True,
        return_response=True,
    )
    assert response["url"] == "https://example.com/bill.pdf"
    assert response["account"] == ACCOUNT

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "get_bill_pdf",
            {"config_entry_id": mock_config_entry.entry_id, "bill": "NOPE"},
            blocking=True,
            return_response=True,
        )


async def test_auth_failure_starts_reauth(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Refused credentials put the entry in error and ask for a new password."""
    mock_client.async_get_accounts.side_effect = OctopusAuthError
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == SOURCE_REAUTH for f in flows)


async def test_unload(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The entry unloads cleanly."""
    await _setup(hass, mock_config_entry)
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_strategy_registered_and_supply_identified(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The dashboard strategy is loaded and the sensors identify their supply."""
    await _setup(hass, mock_config_entry)

    urls = hass.data["frontend_extra_module_url"].urls
    assert any(
        url.startswith("/octopus_bollette_it/octopus-bollette-strategy.js")
        for url in urls
    )

    attrs = _state(hass, f"{ACCOUNT.lower()}_gas_last_bill").attributes
    slug = ACCOUNT.lower().replace("-", "_")
    assert attrs["conto"] == ACCOUNT
    assert attrs["fornitura"] == "gas"
    assert attrs["statistica_cost"] == f"octopus_bollette_it:{slug}_gas_cost"
    assert (
        attrs["statistica_consumption_anno_precedente"]
        == f"octopus_bollette_it:{slug}_gas_consumption_previous_year"
    )
