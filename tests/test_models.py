"""Tests of the pure data model."""

from __future__ import annotations

from datetime import date

from custom_components.octopus_bollette_it.const import ELECTRICITY, GAS
from custom_components.octopus_bollette_it.models import parse_account, parse_bill

from .conftest import ACCOUNT, make_bills, other


def test_supplies_are_split_by_commodity() -> None:
    """Electricity and gas bills end up in separate supplies."""
    supplies = parse_account(ACCOUNT, make_bills())
    assert set(supplies) == {ELECTRICITY, GAS}
    assert len(supplies[ELECTRICITY].bills) == 22
    assert len(supplies[GAS].bills) == 22
    assert supplies[ELECTRICITY].unit == "kWh"
    assert supplies[GAS].unit == "Smc"


def test_bills_newest_first_and_amount() -> None:
    """The last bill is the newest one; its amount is charges minus credits."""
    gas = parse_account(ACCOUNT, make_bills())[GAS]
    last = gas.last_bill
    assert last is not None
    assert last.identifier == "KG-26-TEST0001-022"
    assert last.issued == date(2026, 11, 20)
    assert last.charges == 210.0  # 100 € October + 110 € re-billed September
    assert last.credits == 100.0  # reversal of the old September charge
    assert last.amount == 110.0
    # Only October: the re-billed September is not the consumption of this bill.
    assert last.quantity == 80.0


def test_rebilled_month_counted_once() -> None:
    """A re-billed month keeps only the newest charge."""
    gas = parse_account(ACCOUNT, make_bills())[GAS]
    assert len(gas.monthly) == 22
    september = gas.monthly[date(2026, 9, 1)]
    assert september.quantity == 90
    assert september.cost == 110.0
    assert september.bill_identifier == "KG-26-TEST0001-022"


def test_tv_fee_not_in_consumption_cost() -> None:
    """Fees without consumption do not change the monthly energy cost."""
    electricity = parse_account(ACCOUNT, make_bills())[ELECTRICITY]
    assert electricity.monthly[date(2025, 1, 1)].cost == 90.0
    bill = electricity.last_bill
    assert bill is not None
    assert bill.charges == 99.0  # energy + TV fee


def test_year_comparison() -> None:
    """Year to date is compared with the same months of the previous year."""
    gas = parse_account(ACCOUNT, make_bills())[GAS]
    cmp = gas.comparison()
    assert cmp is not None
    assert cmp["year"] == 2026
    assert cmp["up_to_month"] == 10
    assert cmp["months"] == 10
    assert cmp["compared_months"] == 10
    # 2026: 8 months at 80 Smc + 90 (Sept) + 80 (Oct) = 810; 2025: 10 x 100.
    assert cmp["quantity"] == 810
    assert cmp["previous_quantity"] == 1000
    assert cmp["quantity_change_pct"] == -19.0
    assert cmp["cost"] == 1010.0
    assert cmp["previous_cost"] == 1200.0
    assert cmp["cost_change_pct"] == -15.8


def test_comparison_without_fixed_fee() -> None:
    """The variable part (cost minus fixed fee) and its unit price are compared."""
    cmp = parse_account(ACCOUNT, make_bills())[GAS].comparison()
    assert cmp is not None
    # Fixed fee 10 €/month: 2026 = 1010 - 100, 2025 = 1200 - 100.
    assert cmp["fixed_cost"] == 100.0
    assert cmp["previous_fixed_cost"] == 100.0
    assert cmp["variable_cost"] == 910.0
    assert cmp["previous_variable_cost"] == 1100.0
    assert cmp["variable_cost_change_pct"] == -17.3
    assert cmp["fixed_cost_change_pct"] == 0.0
    assert cmp["unit_price"] == 1.2469  # 1010 / 810
    assert cmp["previous_unit_price"] == 1.2
    assert cmp["variable_unit_price"] == 1.1235  # 910 / 810
    assert cmp["previous_variable_unit_price"] == 1.1
    assert cmp["variable_unit_price_change_pct"] == 2.1


def test_comparison_uses_only_common_months() -> None:
    """A contract started mid-year compares only the months of both years."""
    bills = [
        b for b in make_bills() if not b["fromDate"].startswith(("2025-01", "2025-02"))
    ]
    electricity = parse_account(ACCOUNT, bills)[ELECTRICITY]
    cmp = electricity.comparison()
    assert cmp is not None
    assert cmp["previous_months"] == 8
    assert cmp["compared_months"] == 8
    assert cmp["cost_change_pct"] == 0.0
    assert electricity.last_12_months() == (3600, 1080.0)


def test_commodity_from_prefix_without_consumption() -> None:
    """Without consumption lines the bill number tells the commodity."""
    raw = {
        "__typename": "PreKrakenBillType",
        "id": "1",
        "billType": "PRE_KRAKEN",
        "issuedDate": "2024-05-01",
        "pkIdentifier": "KG2400000001",
        "pkGrossAmount": 12345,
    }
    bill = parse_bill(raw)
    assert bill.commodity == GAS
    assert bill.amount == 123.45
    assert bill.quantity is None


def test_unknown_commodity_is_skipped() -> None:
    """Documents that are neither electricity nor gas are ignored."""
    raw = {"__typename": "InvoiceType", "id": "9", "identifier": "XX-1"}
    assert parse_account(ACCOUNT, [raw]) == {}


def test_energy_charge_without_consumption_is_counted() -> None:
    """A separate energy line without kWh (Octopus Go) adds to its bill month."""
    bills = make_bills()
    march = next(b for b in bills if b["pbIdentifier"] == "KE-25-TEST0001-003")
    march["transactions"]["edges"].append(
        {
            "node": other(
                "BillCharge",
                "Octopus Go energy consumption",
                5000,
                date(2025, 3, 31),
                "OCTOPUS_GO_ENERGY_CONSUMPTION",
            )
        }
    )
    electricity = parse_account(ACCOUNT, bills)[ELECTRICITY]
    usage = electricity.monthly[date(2025, 3, 1)]
    assert usage.cost == 140.0  # 90 + 50, the TV fee stays out
    assert usage.extra_cost == 50.0
    assert usage.variable_cost == 130.0  # minus the 10 € fixed fee
    assert electricity.monthly[date(2025, 4, 1)].cost == 90.0
