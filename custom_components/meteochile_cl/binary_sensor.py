"""Problem sensor of an EMA station (stale data or out of service)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MeteoChileConfigEntry
from .const import ATTRIBUTION
from .coordinator import StationCoordinator
from .sensor import station_device


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoChileConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the status sensor of a station."""
    coordinator: StationCoordinator = entry.runtime_data
    async_add_entities([StationProblemSensor(coordinator)])


class StationProblemSensor(CoordinatorEntity[StationCoordinator], BinarySensorEntity):
    """On when the station reports stale data or is out of service."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True
    _attr_translation_key = "station_problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: StationCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"station_{coordinator.station_id}_problem"
        self._attr_device_info = station_device(coordinator)

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        return None if data is None else data.stale or data.out_of_service

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data
        if data is None:
            return None
        return {"stale": data.stale, "out_of_service": data.out_of_service}
