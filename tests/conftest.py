"""Shared fixtures: synthetic API answers shaped like the real Kraken ones."""

from __future__ import annotations

from collections.abc import Generator
from datetime import date
from typing import Any
from unittest.mock import AsyncMock, patch
import zlib

from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.octopus_bollette_it.const import DOMAIN

ACCOUNT = "A-TEST0001"
EMAIL = "utente@example.com"
PASSWORD = "segreta"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    recorder_mock: None, enable_custom_integrations: None
) -> None:
    """Start the recorder (a dependency) first, then load custom_components."""


FIXED_FEE = 1000  # cents, monthly fixed fee of every supply


def _month_end(year: int, month: int) -> date:
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    return date.fromordinal(nxt.toordinal() - 1)


def charge(
    start: date, quantity: float, gross: int, unit: str, posted: date
) -> dict[str, Any]:
    """A BillCharge with consumption (amounts in cents)."""
    end = _month_end(start.year, start.month)
    net = round(gross / 1.1)
    return {
        "__typename": "BillCharge",
        "postedDate": posted.isoformat(),
        "title": "Electricity" if unit == "kWh" else "Gas",
        "reasonCode": "",
        "amounts": {"net": net, "tax": gross - net, "gross": gross},
        "consumption": {
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "quantity": f"{quantity:.4f}",
            "unit": unit,
            "usageCost": net - FIXED_FEE,
            "supplyCharge": FIXED_FEE,
        },
    }


def other(
    typename: str, title: str, gross: int, posted: date, reason: str = ""
) -> dict:
    """A transaction without consumption (fee, credit, payment)."""
    return {
        "__typename": typename,
        "postedDate": posted.isoformat(),
        "title": title,
        "reasonCode": reason,
        "amounts": {"net": gross, "tax": 0, "gross": gross},
    }


def bill(
    identifier: str,
    period: date,
    issued: date,
    transactions: list[dict[str, Any]],
    credits: int = 0,
) -> dict[str, Any]:
    """A PeriodBasedDocument bill as returned by the bills query."""
    charges = [t for t in transactions if t["__typename"] == "BillCharge"]
    gross = sum(t["amounts"]["gross"] for t in charges)
    tax = sum(t["amounts"]["tax"] for t in charges)
    return {
        "__typename": "PeriodBasedDocumentType",
        "id": str(zlib.crc32(identifier.encode())),
        "billType": "STATEMENT",
        "fromDate": period.isoformat(),
        "toDate": _month_end(period.year, period.month).isoformat(),
        "issuedDate": issued.isoformat(),
        "pbIdentifier": identifier,
        "isAnnulled": False,
        "totalCharges": {"netTotal": gross - tax, "taxTotal": tax, "grossTotal": gross},
        "totalCredits": {"grossTotal": credits},
        "transactions": {"edges": [{"node": t} for t in transactions]},
    }


def make_bills() -> list[dict[str, Any]]:
    """Electricity and gas from January 2025 to October 2026.

    - electricity: 300 kWh / 90 € every month, with a TV fee line;
    - gas: 100 Smc / 120 € every month in 2025, 80 Smc / 100 € in 2026;
    - September 2026 gas is re-billed in the October bill (reversal + new charge).
    """
    bills: list[dict[str, Any]] = []
    months = [date(2025, m, 1) for m in range(1, 13)] + [
        date(2026, m, 1) for m in range(1, 11)
    ]
    for n, month in enumerate(months, start=1):
        issued = date(month.year + (month.month == 12), month.month % 12 + 1, 20)
        posted = _month_end(month.year, month.month)
        yy = month.year % 100
        bills.append(
            bill(
                f"KE-{yy}-TEST0001-{n:03d}",
                month,
                issued,
                [
                    charge(month, 300, 9000, "kWh", posted),
                    other("BillCharge", "Television fee", 900, month, "TELEVISION_FEE"),
                ],
            )
        )
        gas_qty, gas_cost = (100, 12000) if month.year == 2025 else (80, 10000)
        txs = [charge(month, gas_qty, gas_cost, "Smc", posted)]
        credits = 0
        if month == date(2026, 10, 1):
            september = date(2026, 9, 1)
            txs += [
                charge(september, 90, 11000, "Smc", month),
                other("BillCredit", "Gas", 10000, month, "REVERSED_ACCOUNT_CHARGE"),
            ]
            credits = 10000
        bills.append(bill(f"KG-{yy}-TEST0001-{n:03d}", month, issued, txs, credits))
    return bills


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """A configured Octopus login."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Octopus {ACCOUNT}",
        unique_id=EMAIL,
        data={CONF_EMAIL: EMAIL, CONF_PASSWORD: PASSWORD},
    )


@pytest.fixture
def mock_client() -> Generator[AsyncMock]:
    """Patch the API client used by the coordinator and the config flow."""
    with (
        patch(
            "custom_components.octopus_bollette_it.coordinator.OctopusBillsClient",
            autospec=True,
        ) as coord_cls,
        patch(
            "custom_components.octopus_bollette_it.config_flow.OctopusBillsClient",
            new=coord_cls,
        ),
    ):
        client = coord_cls.return_value
        client.async_get_accounts.return_value = [
            {"number": ACCOUNT, "status": "ACTIVE", "balance": 0}
        ]
        client.async_get_bills.return_value = make_bills()
        client.async_get_bill_pdf_url.return_value = "https://example.com/bill.pdf"
        yield client
