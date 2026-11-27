"""Sensor: number of contacts, the contacts themselves as attribute (not recorded)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .contact import FORMAT_VERSION
from .coordinator import GoogleContactsConfigEntry
from .entity import GoogleContactsEntity


async def async_setup_entry(hass: HomeAssistant, entry: GoogleContactsConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([ContactsSensor(entry.runtime_data, "contacts")])


class ContactsSensor(GoogleContactsEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"contacts", "groups", "format"})

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data.contacts)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data
        return {"format": FORMAT_VERSION, "groups": sorted(d.groups.values(), key=str.casefold), "contacts": d.contacts}
