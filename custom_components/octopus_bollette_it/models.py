"""Pure data model: turns raw Kraken bills into per-supply monthly data.

Nothing in this module talks to Home Assistant or to the network, so it can be
unit tested on recorded API answers.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

from .const import ELECTRICITY, GAS

UNIT_TO_COMMODITY = {"kwh": ELECTRICITY, "smc": GAS, "m3": GAS, "mc": GAS}
PREFIX_TO_COMMODITY = {"KE": ELECTRICITY, "KG": GAS}
# Charges without consumption that are not part of the energy cost.
NON_ENERGY_REASON_PREFIXES = ("TELEVISION_FEE",)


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
    # Energy charges billed on separate lines without consumption (e.g. the
    # energy part of the Octopus Go tariff), gross euro, already in ``cost``.
    extra_cost: float = 0.0

    @property
    def variable_cost(self) -> float:
        """Gross cost without the fixed monthly fee: what depends on consumption."""
        return round(self.cost - self.fixed_cost, 2)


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
        found = self._months_of(year, last_month)
        return (
            round(sum(u.quantity for u in found), 3),
            round(sum(u.cost for u in found), 2),
            len(found),
        )

    def _months_of(self, year: int, last_month: int) -> list[MonthlyUsage]:
        return [
            u
            for m, u in self.monthly.items()
            if m.year == year and m.month <= last_month
        ]

    def comparison(self) -> dict[str, Any] | None:
        """Compare the current year with the same months of the previous year.

        "Current year" is the year of the latest billed month, up to that month:
        bills arrive a month late, so in January this still compares the year
        just closed with the one before it.

        Besides the totals, the cost is split into the fixed monthly fee and the
        variable part (everything else, taxes included): when consumption drops a
        lot, e.g. after adding solar panels, the fixed fee weighs more on the
        average price, while the variable price per unit shows the real trend.
        """
        last = self.last_month
        if last is None:
            return None
        year, upto = last.month.year, last.month.month
        cur_all = self._months_of(year, upto)
        prev_all = self._months_of(year - 1, upto)
        # Percentages compare like with like: only the months billed in both years
        # (e.g. a contract started in February has no January to compare).
        common = [
            m
            for m in range(1, upto + 1)
            if date(year, m, 1) in self.monthly and date(year - 1, m, 1) in self.monthly
        ]
        cur = [self.monthly[date(year, m, 1)] for m in common]
        prev = [self.monthly[date(year - 1, m, 1)] for m in common]

        def total(months: list[MonthlyUsage], attr: str) -> float:
            return round(sum(getattr(u, attr) for u in months), 3)

        def price(months: list[MonthlyUsage], attr: str) -> float | None:
            qty = total(months, "quantity")
            return round(total(months, attr) / qty, 4) if qty else None

        has_prev = bool(prev_all)
        return {
            "year": year,
            "up_to_month": upto,
            "quantity": round(total(cur_all, "quantity"), 3),
            "cost": round(total(cur_all, "cost"), 2),
            "fixed_cost": round(total(cur_all, "fixed_cost"), 2),
            "variable_cost": round(total(cur_all, "variable_cost"), 2),
            "months": len(cur_all),
            "previous_quantity": round(total(prev_all, "quantity"), 3)
            if has_prev
            else None,
            "previous_cost": round(total(prev_all, "cost"), 2) if has_prev else None,
            "previous_fixed_cost": round(total(prev_all, "fixed_cost"), 2)
            if has_prev
            else None,
            "previous_variable_cost": round(total(prev_all, "variable_cost"), 2)
            if has_prev
            else None,
            "previous_months": len(prev_all),
            "compared_months": len(common),
            "cost_change_pct": _pct(total(cur, "cost"), total(prev, "cost")),
            "quantity_change_pct": _pct(
                total(cur, "quantity"), total(prev, "quantity")
            ),
            "variable_cost_change_pct": _pct(
                total(cur, "variable_cost"), total(prev, "variable_cost")
            ),
            "fixed_cost_change_pct": _pct(
                total(cur, "fixed_cost"), total(prev, "fixed_cost")
            ),
            # Prices per unit on the compared months only.
            "unit_price": price(cur, "cost"),
            "previous_unit_price": price(prev, "cost"),
            "variable_unit_price": price(cur, "variable_cost"),
            "previous_variable_unit_price": price(prev, "variable_cost"),
            "variable_unit_price_change_pct": _pct(
                price(cur, "variable_cost") or 0, price(prev, "variable_cost") or 0
            ),
        }

    def previous_year_series(self) -> list[tuple[date, float, float]]:
        """Return (month, quantity, cost) of a year before, moved forward 12 months.

        Plotted next to the real months it puts every month beside the same
        month of the previous year. It stops at the latest billed month.
        """
        last = self.last_month
        if last is None:
            return []
        return [
            (shifted, u.quantity, u.cost)
            for u in self.months_sorted()
            if (shifted := u.month.replace(year=u.month.year + 1)) <= last.month
        ]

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

    # Consumption of the bill's own period: a bill may also re-bill an earlier
    # month (its old charge is reversed by a credit), which is not counted here.
    period_from = _date(raw.get("fromDate"))
    first_month = period_from.replace(day=1) if period_from else None
    quantity: float | None = None
    unit: str | None = None
    for tx in _transactions(raw):
        cons = tx.get("consumption")
        if tx.get("__typename") == "BillCharge" and cons:
            start = _date(cons.get("startDate"))
            if first_month and start and start < first_month:
                continue
            quantity = round((quantity or 0) + float(cons.get("quantity") or 0), 3)
            unit = cons.get("unit") or unit

    return Bill(
        id=str(raw.get("id")),
        identifier=identifier,
        commodity=_commodity_of(raw, identifier),
        bill_type=str(raw.get("billType") or ""),
        issued=_date(raw.get("issuedDate")),
        period_from=period_from,
        period_to=_date(raw.get("toDate")),
        charges=charges,
        credits=credits,
        taxes=taxes,
        quantity=quantity,
        unit=unit,
        annulled=bool(raw.get("isAnnulled")),
    )


def _add_extra(
    extras: dict[str, dict[date, tuple[float, float]]],
    bill: Bill,
    tx: dict[str, Any],
) -> None:
    """Add an energy charge without consumption to the month of its bill.

    Some tariffs bill part of the energy on a separate line without kWh (the
    Octopus Go "energy consumption" line): it belongs to the month the bill
    covers. TV licence lines and their ledger transfers are not energy.
    """
    reason = str(tx.get("reasonCode") or "")
    if reason.startswith(NON_ENERGY_REASON_PREFIXES) or bill.period_from is None:
        return
    if bill.commodity is None:
        return
    amounts = tx.get("amounts") or {}
    month = bill.period_from.replace(day=1)
    months = extras.setdefault(bill.commodity, {})
    gross, net = months.get(month, (0.0, 0.0))
    months[month] = (
        gross + _cents(amounts.get("gross")),
        net + _cents(amounts.get("net")),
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
    # (month) -> (gross, net) of energy charges without consumption, per commodity
    extras: dict[str, dict[date, tuple[float, float]]] = {}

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
            if tx.get("__typename") != "BillCharge":
                continue
            if not cons:
                _add_extra(extras, bill, tx)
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
        monthly = {
            month: usage for month, (_, usage) in best.get(commodity, {}).items()
        }
        for month, (gross, net) in extras.get(commodity, {}).items():
            if (usage := monthly.get(month)) is not None:
                monthly[month] = replace(
                    usage,
                    cost=round(usage.cost + gross, 2),
                    net_cost=round(usage.net_cost + net, 2),
                    extra_cost=round(usage.extra_cost + gross, 2),
                )
        supply.monthly = monthly
    return supplies
