"""Base entity: one service device per Google account."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import GoogleContactsCoordinator


class GoogleContactsEntity(CoordinatorEntity[GoogleContactsCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: GoogleContactsCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=f"Google Contacts {entry.title}",
                                            manufacturer="Google", model="Contacts", entry_type=DeviceEntryType.SERVICE)
