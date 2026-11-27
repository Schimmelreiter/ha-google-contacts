"""Calendar: birthdays of the contacts (all-day events, with the contact picture in the description)."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .contact import next_birthday
from .coordinator import GoogleContactsConfigEntry
from .entity import GoogleContactsEntity


async def async_setup_entry(hass: HomeAssistant, entry: GoogleContactsConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([BirthdayCalendar(entry.runtime_data, "birthdays")])


def _event(contact: dict, bday: tuple[int | None, int, int], day: date) -> CalendarEvent:
    age = f" ({day.year - bday[0]})" if bday[0] else ""
    desc = "\n".join(x for x in (contact.get("image") or "", contact.get("url") or "") if x)
    return CalendarEvent(start=day, end=day + timedelta(days=1), summary=f"{contact['name']}{age}", description=desc or None,
                         uid=f"{contact['id']}-{day.isoformat()}")


class BirthdayCalendar(GoogleContactsEntity, CalendarEntity):
    @property
    def event(self) -> CalendarEvent | None:
        today = dt_util.now().date()
        best = None
        for c, b in self.coordinator.data.birthdays:
            d = next_birthday(b, today)
            if best is None or d < best[2]:
                best = (c, b, d)
        return _event(*best) if best else None

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        start, end = dt_util.as_local(start_date).date(), dt_util.as_local(end_date).date()
        out = []
        for c, b in self.coordinator.data.birthdays:
            d = next_birthday(b, start - timedelta(days=1))
            while d < end:
                if d + timedelta(days=1) > start:
                    out.append(_event(c, b, d))
                d = next_birthday(b, d + timedelta(days=1))
        out.sort(key=lambda e: e.start)
        return out
