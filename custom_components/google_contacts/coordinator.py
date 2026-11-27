"""Fetches all contacts once an hour."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import GoogleContactsAuthError, GoogleContactsError, PeopleApi
from .const import CONF_GROUPS, CONF_PHOTO_ONLY, DOMAIN, UPDATE_INTERVAL
from .contact import birthday_of, to_contact

_LOGGER = logging.getLogger(__name__)


@dataclass
class ContactsData:
    contacts: list[dict[str, Any]] = field(default_factory=list)  # filtered by the options, sorted by name
    birthdays: list[tuple[dict[str, Any], tuple[int | None, int, int]]] = field(default_factory=list)
    groups: dict[str, str] = field(default_factory=dict)  # resource name → label (user groups and "starred")


type GoogleContactsConfigEntry = ConfigEntry[GoogleContactsCoordinator]


class GoogleContactsCoordinator(DataUpdateCoordinator[ContactsData]):
    config_entry: GoogleContactsConfigEntry

    def __init__(self, hass: HomeAssistant, entry: GoogleContactsConfigEntry, api: PeopleApi) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.api = api

    async def _async_update_data(self) -> ContactsData:
        try:
            groups = await self.api.groups()
            people = await self.api.connections()
        except GoogleContactsAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except GoogleContactsError as err:
            raise UpdateFailed(str(err)) from err
        names = {g["resourceName"]: g.get("formattedName") or g.get("name") or "" for g in groups
                 if g.get("resourceName") and (g.get("groupType") == "USER_CONTACT_GROUP" or g["resourceName"] == "contactGroups/starred")}
        wanted = set(self.config_entry.options.get(CONF_GROUPS) or [])
        photo_only = bool(self.config_entry.options.get(CONF_PHOTO_ONLY))
        data = ContactsData(groups=names)
        for person in people:
            member_of = {(m.get("contactGroupMembership") or {}).get("contactGroupResourceName") for m in person.get("memberships") or []}
            if wanted and not wanted & member_of:
                continue
            c = to_contact(person, names)
            if c is None or (photo_only and not c["image"]):
                continue
            data.contacts.append(c)
            b = birthday_of(person)
            if b:
                data.birthdays.append((c, b))
        data.contacts.sort(key=lambda c: c["name"].casefold())
        return data
