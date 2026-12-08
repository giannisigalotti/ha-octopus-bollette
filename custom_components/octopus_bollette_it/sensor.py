"""Sensors of the Octopus Energy Italia bills integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import BILLS_IN_ATTRIBUTES, DOMAIN, ELECTRICITY
from .coordinator import (
    OctopusBillsConfigEntry,
    OctopusBillsCoordinator,
    month_label,
    statistic_id,
)
from .models import SupplyData
from .views import signed_pdf_path

PARALLEL_UPDATES = 0

# Kind of unit a description needs; resolved per supply.
CURRENCY = "currency"
QUANTITY = "quantity"
PRICE = "price"
PERCENT = "percent"


@dataclass(frozen=True, kw_only=True)
class OctopusSensorDescription(SensorEntityDescription):
    """Describe one bills sensor."""

    value_fn: Callable[[SupplyData], Any]
    attrs_fn: Callable[[SupplyData], dict[str, Any]] | None = None
    unit_kind: str | None = None
    pdf_links: bool = False


def _cmp(key: str) -> Callable[[SupplyData], Any]:
    def get(supply: SupplyData) -> Any:
        comparison = supply.comparison()
        return comparison.get(key) if comparison else None

    return get


def _cmp_attrs(supply: SupplyData) -> dict[str, Any]:
    comparison = supply.comparison() or {}
    return {
        "anno": comparison.get("year"),
        "fino_al_mese": comparison.get("up_to_month"),
        "mesi_fatturati": comparison.get("months"),
        "mesi_anno_precedente": comparison.get("previous_months"),
        "mesi_confrontati": comparison.get("compared_months"),
        "quota_fissa": comparison.get("fixed_cost"),
        "quota_fissa_anno_precedente": comparison.get("previous_fixed_cost"),
        "spesa_senza_quota_fissa": comparison.get("variable_cost"),
        "spesa_senza_quota_fissa_anno_precedente": comparison.get(
            "previous_variable_cost"
        ),
        "variazione_spesa_senza_quota_fissa": comparison.get(
            "variable_cost_change_pct"
        ),
        "prezzo_medio": comparison.get("unit_price"),
        "prezzo_medio_anno_precedente": comparison.get("previous_unit_price"),
        "prezzo_senza_quota_fissa": comparison.get("variable_unit_price"),
        "prezzo_senza_quota_fissa_anno_precedente": comparison.get(
            "previous_variable_unit_price"
        ),
        "variazione_prezzo_senza_quota_fissa": comparison.get(
            "variable_unit_price_change_pct"
        ),
    }


def _last_bill(supply: SupplyData) -> float | None:
    bill = supply.last_bill
    return bill.amount if bill else None


def _last_bill_attrs(supply: SupplyData) -> dict[str, Any]:
    bill = supply.last_bill
    attrs: dict[str, Any] = bill.as_attribute() if bill else {}
    # Identify the supply and its statistics, so the dashboard strategy can
    # build the cards without guessing entity ids.
    attrs["conto"] = supply.account_number
    attrs["fornitura"] = supply.commodity
    for kind in ("consumption", "cost"):
        stat = statistic_id(supply.account_number, supply.commodity, kind)
        attrs[f"statistica_{kind}"] = stat
        attrs[f"statistica_{kind}_anno_precedente"] = f"{stat}_previous_year"
    attrs["bollette"] = [b.as_attribute() for b in supply.bills[:BILLS_IN_ATTRIBUTES]]
    return attrs


def _last_month_attrs(supply: SupplyData) -> dict[str, Any]:
    usage = supply.last_month
    if usage is None:
        return {}
    return {
        "mese": month_label(usage.month),
        "dal": usage.start.isoformat(),
        "al": usage.end.isoformat(),
        "costo_energia_netto": usage.energy_cost,
        "quota_fissa_netta": usage.fixed_cost,
        "bolletta": usage.bill_identifier,
    }


def _monthly_attrs(supply: SupplyData) -> dict[str, Any]:
    return {
        "mesi": [
            {
                "mese": month_label(u.month),
                "consumo": u.quantity,
                "costo": u.cost,
                "fisso": u.fixed_cost,
            }
            for u in supply.months_sorted()[-BILLS_IN_ATTRIBUTES:]
        ]
    }


def _unit_price(supply: SupplyData) -> float | None:
    usage = supply.last_month
    if usage is None or not usage.quantity:
        return None
    return round(usage.cost / usage.quantity, 4)


def _variable_unit_price(supply: SupplyData) -> float | None:
    usage = supply.last_month
    if usage is None or not usage.quantity:
        return None
    return round(usage.variable_cost / usage.quantity, 4)


SENSORS: tuple[OctopusSensorDescription, ...] = (
    OctopusSensorDescription(
        key="last_bill",
        translation_key="last_bill",
        device_class=SensorDeviceClass.MONETARY,
        unit_kind=CURRENCY,
        suggested_display_precision=2,
        value_fn=_last_bill,
        attrs_fn=_last_bill_attrs,
        pdf_links=True,
    ),
    OctopusSensorDescription(
        key="last_month_consumption",
        translation_key="last_month_consumption",
        unit_kind=QUANTITY,
        suggested_display_precision=0,
        value_fn=lambda s: s.last_month.quantity if s.last_month else None,
        attrs_fn=_last_month_attrs,
    ),
    OctopusSensorDescription(
        key="last_month_cost",
        translation_key="last_month_cost",
        device_class=SensorDeviceClass.MONETARY,
        unit_kind=CURRENCY,
        suggested_display_precision=2,
        value_fn=lambda s: s.last_month.cost if s.last_month else None,
        attrs_fn=_monthly_attrs,
    ),
    OctopusSensorDescription(
        key="unit_price",
        translation_key="unit_price",
        unit_kind=PRICE,
        suggested_display_precision=4,
        value_fn=_unit_price,
    ),
    OctopusSensorDescription(
        key="variable_unit_price",
        translation_key="variable_unit_price",
        unit_kind=PRICE,
        suggested_display_precision=4,
        value_fn=_variable_unit_price,
    ),
    OctopusSensorDescription(
        key="year_variable_unit_price",
        translation_key="year_variable_unit_price",
        unit_kind=PRICE,
        suggested_display_precision=4,
        value_fn=_cmp("variable_unit_price"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="previous_year_variable_unit_price",
        translation_key="previous_year_variable_unit_price",
        unit_kind=PRICE,
        suggested_display_precision=4,
        value_fn=_cmp("previous_variable_unit_price"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="year_fixed_cost",
        translation_key="year_fixed_cost",
        device_class=SensorDeviceClass.MONETARY,
        unit_kind=CURRENCY,
        suggested_display_precision=2,
        value_fn=_cmp("fixed_cost"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="year_cost",
        translation_key="year_cost",
        device_class=SensorDeviceClass.MONETARY,
        unit_kind=CURRENCY,
        suggested_display_precision=2,
        value_fn=_cmp("cost"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="previous_year_cost",
        translation_key="previous_year_cost",
        device_class=SensorDeviceClass.MONETARY,
        unit_kind=CURRENCY,
        suggested_display_precision=2,
        value_fn=_cmp("previous_cost"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="year_cost_change",
        translation_key="year_cost_change",
        unit_kind=PERCENT,
        suggested_display_precision=1,
        value_fn=_cmp("cost_change_pct"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="year_consumption",
        translation_key="year_consumption",
        unit_kind=QUANTITY,
        suggested_display_precision=0,
        value_fn=_cmp("quantity"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="previous_year_consumption",
        translation_key="previous_year_consumption",
        unit_kind=QUANTITY,
        suggested_display_precision=0,
        value_fn=_cmp("previous_quantity"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="year_consumption_change",
        translation_key="year_consumption_change",
        unit_kind=PERCENT,
        suggested_display_precision=1,
        value_fn=_cmp("quantity_change_pct"),
        attrs_fn=_cmp_attrs,
    ),
    OctopusSensorDescription(
        key="last_12_months_cost",
        translation_key="last_12_months_cost",
        device_class=SensorDeviceClass.MONETARY,
        unit_kind=CURRENCY,
        suggested_display_precision=2,
        value_fn=lambda s: s.last_12_months()[1] if s.monthly else None,
    ),
    OctopusSensorDescription(
        key="last_12_months_consumption",
        translation_key="last_12_months_consumption",
        unit_kind=QUANTITY,
        suggested_display_precision=0,
        value_fn=lambda s: s.last_12_months()[0] if s.monthly else None,
    ),
    OctopusSensorDescription(
        key="bills_count",
        translation_key="bills_count",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda s: len(s.bills),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OctopusBillsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create sensors for every supply, adding new ones when they appear."""
    coordinator = entry.runtime_data
    known: set[tuple[str, str]] = set()

    @callback
    def add_new_supplies() -> None:
        new: list[OctopusBillSensor] = []
        for account in coordinator.data.values():
            for commodity in account.supplies:
                if (account.number, commodity) in known:
                    continue
                known.add((account.number, commodity))
                new.extend(
                    OctopusBillSensor(coordinator, account.number, commodity, desc)
                    for desc in SENSORS
                )
        if new:
            async_add_entities(new)

    add_new_supplies()
    entry.async_on_unload(coordinator.async_add_listener(add_new_supplies))


class OctopusBillSensor(CoordinatorEntity[OctopusBillsCoordinator], SensorEntity):
    """A value computed from the bills of one supply."""

    _attr_has_entity_name = True
    _unrecorded_attributes = frozenset({"bollette", "mesi", "pdf"})
    entity_description: OctopusSensorDescription

    def __init__(
        self,
        coordinator: OctopusBillsCoordinator,
        account_number: str,
        commodity: str,
        description: OctopusSensorDescription,
    ) -> None:
        """Bind the sensor to a supply of an account."""
        super().__init__(coordinator)
        self.entity_description = description
        self._account = account_number
        self._commodity = commodity
        slug = f"{account_number.lower()}_{commodity}"
        self._attr_unique_id = f"{slug}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, slug)},
            translation_key=commodity,
            translation_placeholders={"account": account_number},
            manufacturer="Octopus Energy Italia",
            model="Luce" if commodity == ELECTRICITY else "Gas",
            serial_number=account_number,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://octopusenergy.it/dashboard",
        )
        self._set_unit()

    def _set_unit(self) -> None:
        electricity = self._commodity == ELECTRICITY
        quantity_unit = (
            UnitOfEnergy.KILO_WATT_HOUR if electricity else UnitOfVolume.CUBIC_METERS
        )
        currency = self.coordinator.hass.config.currency
        match self.entity_description.unit_kind:
            case "currency":
                self._attr_native_unit_of_measurement = currency
            case "quantity":
                self._attr_native_unit_of_measurement = quantity_unit
                self._attr_device_class = (
                    SensorDeviceClass.ENERGY if electricity else SensorDeviceClass.GAS
                )
            case "price":
                self._attr_native_unit_of_measurement = f"{currency}/{quantity_unit}"
            case "percent":
                self._attr_native_unit_of_measurement = PERCENTAGE

    @property
    def _supply(self) -> SupplyData | None:
        account = (self.coordinator.data or {}).get(self._account)
        return account.supplies.get(self._commodity) if account else None

    @property
    def available(self) -> bool:
        """Available while the supply is present in the latest data."""
        return super().available and self._supply is not None

    @property
    def native_value(self) -> Any:
        """Value computed from the supply."""
        supply = self._supply
        return self.entity_description.value_fn(supply) if supply else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Details of the value."""
        supply = self._supply
        if supply is None or self.entity_description.attrs_fn is None:
            return None
        attrs = self.entity_description.attrs_fn(supply)
        if self.entity_description.pdf_links:
            self._add_pdf_links(attrs)
        return attrs

    def _add_pdf_links(self, attrs: dict[str, Any]) -> None:
        """Add a signed link that opens the PDF, for the bill and the list."""
        entry_id = self.coordinator.config_entry.entry_id

        def link(bill_id: str | None) -> str | None:
            return signed_pdf_path(self.hass, entry_id, bill_id) if bill_id else None

        if "id" in attrs:
            attrs["pdf"] = link(attrs["id"])
        for item in attrs.get("bollette", []):
            item["pdf"] = link(item.get("id"))
