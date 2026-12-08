"""Pure data model: turns raw Kraken bills into per-supply monthly data.

Nothing in this module talks to Home Assistant or to the network, so it can be
unit tested on recorded API answers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from .const import ELECTRICITY, GAS

UNIT_TO_COMMODITY = {"kwh": ELECTRICITY, "smc": GAS, "m3": GAS, "mc": GAS}
PREFIX_TO_COMMODITY = {"KE": ELECTRICITY, "KG": GAS}


def _cents(value: Any) -> float:
    """Convert an amount in cents (int or str) to euro."""
    try:
        return round(int(value) / 100, 2)
    except (TypeError, ValueError):
        return 0.0


def _date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True, slots=True)
class MonthlyUsage:
    """Consumption and cost billed for one calendar month of one supply."""

    month: date  # first day of the month
    start: date
    end: date
    quantity: float  # kWh for electricity, Smc for gas
    unit: str
    cost: float  # gross euro of the supply charge (taxes included)
    net_cost: float
    energy_cost: float  # usageCost, net euro
    fixed_cost: float  # supplyCharge, net euro
    posted: date
    bill_identifier: str


@dataclass(frozen=True, slots=True)
class Bill:
    """One billing document."""

    id: str
    identifier: str
    commodity: str | None
    bill_type: str
    issued: date | None
    period_from: date | None
    period_to: date | None
    charges: float
    credits: float
    taxes: float
    quantity: float | None
    unit: str | None
    annulled: bool

    @property
    def amount(self) -> float:
        """Amount of the bill: charges minus credits (payments excluded)."""
        return round(self.charges - self.credits, 2)

    def as_attribute(self) -> dict[str, Any]:
        """Compact representation for state attributes."""
        return {
            "numero": self.identifier,
            "id": self.id,
            "emessa": self.issued.isoformat() if self.issued else None,
            "dal": self.period_from.isoformat() if self.period_from else None,
            "al": self.period_to.isoformat() if self.period_to else None,
            "importo": self.amount,
            "consumo": self.quantity,
            "unita": self.unit,
        }


@dataclass(slots=True)
class SupplyData:
    """All billing data of one commodity (electricity or gas) of an account."""

    account_number: str
    commodity: str
    bills: list[Bill] = field(default_factory=list)  # newest first
    monthly: dict[date, MonthlyUsage] = field(default_factory=dict)

    @property
    def unit(self) -> str | None:
        """Unit used by the supply (kWh or Smc)."""
        for usage in self.monthly.values():
            return usage.unit
        return None

    @property
    def last_bill(self) -> Bill | None:
        """Most recent non annulled bill."""
        return next((b for b in self.bills if not b.annulled), None)

    @property
    def last_month(self) -> MonthlyUsage | None:
        """Most recent billed month."""
        return self.monthly[max(self.monthly)] if self.monthly else None

    def months_sorted(self) -> list[MonthlyUsage]:
        """Billed months, oldest first."""
        return [self.monthly[m] for m in sorted(self.monthly)]

    def year_to_date(self, year: int, last_month: int) -> tuple[float, float, int]:
        """Return (quantity, cost, months found) for months 1..last_month of year."""
        found = [
            u
            for m, u in self.monthly.items()
            if m.year == year and m.month <= last_month
        ]
        return (
            round(sum(u.quantity for u in found), 3),
            round(sum(u.cost for u in found), 2),
            len(found),
        )

    def comparison(self) -> dict[str, Any] | None:
        """Compare the current year with the same months of the previous year.

        "Current year" is the year of the latest billed month, up to that month:
        bills arrive a month late, so in January this still compares the year
        just closed with the one before it.
        """
        last = self.last_month
        if last is None:
            return None
        year, upto = last.month.year, last.month.month
        qty, cost, months = self.year_to_date(year, upto)
        prev_qty, prev_cost, prev_months = self.year_to_date(year - 1, upto)
        # Percentages compare like with like: only the months billed in both years
        # (e.g. a contract started in February has no January to compare).
        common = [
            m
            for m in range(1, upto + 1)
            if date(year, m, 1) in self.monthly and date(year - 1, m, 1) in self.monthly
        ]
        cur = [self.monthly[date(year, m, 1)] for m in common]
        prev = [self.monthly[date(year - 1, m, 1)] for m in common]
        return {
            "year": year,
            "up_to_month": upto,
            "quantity": qty,
            "cost": cost,
            "months": months,
            "previous_quantity": prev_qty if prev_months else None,
            "previous_cost": prev_cost if prev_months else None,
            "previous_months": prev_months,
            "compared_months": len(common),
            "cost_change_pct": _pct(
                sum(u.cost for u in cur), sum(u.cost for u in prev)
            ),
            "quantity_change_pct": _pct(
                sum(u.quantity for u in cur), sum(u.quantity for u in prev)
            ),
        }

    def last_12_months(self) -> tuple[float, float]:
        """Return (quantity, cost) of the latest 12 billed months."""
        months = self.months_sorted()[-12:]
        return (
            round(sum(u.quantity for u in months), 3),
            round(sum(u.cost for u in months), 2),
        )


def _pct(current: float, previous: float) -> float | None:
    if not previous:
        return None
    return round((current - previous) / previous * 100, 1)


def _commodity_of(raw: dict[str, Any], identifier: str) -> str | None:
    """Detect the commodity from consumption units, else from the bill number."""
    for tx in _transactions(raw):
        unit = ((tx.get("consumption") or {}).get("unit") or "").lower()
        if unit in UNIT_TO_COMMODITY:
            return UNIT_TO_COMMODITY[unit]
    return PREFIX_TO_COMMODITY.get(identifier[:2].upper())


def _transactions(raw: dict[str, Any]) -> list[dict[str, Any]]:
    conn = raw.get("transactions") or {}
    return [e["node"] for e in conn.get("edges") or [] if e and e.get("node")]


def parse_bill(raw: dict[str, Any]) -> Bill:
    """Build a Bill from a raw API node."""
    identifier = str(
        raw.get("identifier")
        or raw.get("pbIdentifier")
        or raw.get("pkIdentifier")
        or raw.get("id")
    )
    charges_raw = raw.get("totalCharges") or {}
    if charges_raw:
        charges = _cents(charges_raw.get("grossTotal"))
        taxes = _cents(charges_raw.get("taxTotal"))
    else:  # pre-Kraken bills only carry a gross amount
        charges = _cents(raw.get("pkGrossAmount") or raw.get("grossAmount"))
        taxes = 0.0
    credits = _cents((raw.get("totalCredits") or {}).get("grossTotal"))

    quantity: float | None = None
    unit: str | None = None
    for tx in _transactions(raw):
        cons = tx.get("consumption")
        if tx.get("__typename") == "BillCharge" and cons:
            quantity = round((quantity or 0) + float(cons.get("quantity") or 0), 3)
            unit = cons.get("unit") or unit

    return Bill(
        id=str(raw.get("id")),
        identifier=identifier,
        commodity=_commodity_of(raw, identifier),
        bill_type=str(raw.get("billType") or ""),
        issued=_date(raw.get("issuedDate")),
        period_from=_date(raw.get("fromDate")),
        period_to=_date(raw.get("toDate")),
        charges=charges,
        credits=credits,
        taxes=taxes,
        quantity=quantity,
        unit=unit,
        annulled=bool(raw.get("isAnnulled")),
    )


def parse_account(
    account_number: str, raw_bills: list[dict[str, Any]]
) -> dict[str, SupplyData]:
    """Group the bills of an account by commodity and rebuild monthly usage.

    When Octopus re-bills a month, the newer bill carries a credit that reverses
    the old charge and a new charge for the same period: for every month only
    the most recently posted charge is kept, so nothing is counted twice.
    """
    supplies: dict[str, SupplyData] = {}
    # (month) -> (sort key, usage) per commodity
    best: dict[str, dict[date, tuple[tuple[date, date], MonthlyUsage]]] = {}

    for raw in raw_bills:
        bill = parse_bill(raw)
        if bill.commodity is None:
            continue
        supply = supplies.setdefault(
            bill.commodity, SupplyData(account_number, bill.commodity)
        )
        supply.bills.append(bill)
        if bill.annulled:
            continue
        for tx in _transactions(raw):
            cons = tx.get("consumption")
            if tx.get("__typename") != "BillCharge" or not cons:
                continue
            start, end = _date(cons.get("startDate")), _date(cons.get("endDate"))
            posted = _date(tx.get("postedDate")) or bill.issued or date.min
            if start is None:
                continue
            amounts = tx.get("amounts") or {}
            usage = MonthlyUsage(
                month=start.replace(day=1),
                start=start,
                end=end or start,
                quantity=round(float(cons.get("quantity") or 0), 4),
                unit=str(cons.get("unit") or ""),
                cost=_cents(amounts.get("gross")),
                net_cost=_cents(amounts.get("net")),
                energy_cost=_cents(cons.get("usageCost")),
                fixed_cost=_cents(cons.get("supplyCharge")),
                posted=posted,
                bill_identifier=bill.identifier,
            )
            key = (posted, bill.issued or date.min)
            months = best.setdefault(bill.commodity, {})
            current = months.get(usage.month)
            if current is None or key >= current[0]:
                months[usage.month] = (key, usage)

    for commodity, supply in supplies.items():
        supply.bills.sort(
            key=lambda b: (b.issued or date.min, b.identifier), reverse=True
        )
        supply.monthly = {
            month: usage for month, (_, usage) in best.get(commodity, {}).items()
        }
    return supplies
