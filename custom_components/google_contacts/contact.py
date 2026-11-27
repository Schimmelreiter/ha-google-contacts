"""People API person → the flat contact format shown in Home Assistant (versioned, see README)."""

from __future__ import annotations

from datetime import date
from typing import Any

from .const import CONTACT_URL

FORMAT_VERSION = 1


def _primary(items: list[dict[str, Any]] | None) -> dict[str, Any]:
    items = items or []
    for it in items:
        if (it.get("metadata") or {}).get("primary"):
            return it
    return items[0] if items else {}


def _values(items: list[dict[str, Any]] | None, key: str = "value") -> list[dict[str, str]]:
    out = []
    for it in items or []:
        v = it.get(key)
        if v:
            out.append({"value": str(v), "type": str(it.get("formattedType") or it.get("type") or "")})
    return out


def birthday_of(person: dict[str, Any]) -> tuple[int | None, int, int] | None:
    """(year or None, month, day) of the birthday, if known."""
    for b in person.get("birthdays") or []:
        d = b.get("date") or {}
        if d.get("month") and d.get("day"):
            return (d.get("year"), int(d["month"]), int(d["day"]))
    return None


def to_contact(person: dict[str, Any], group_names: dict[str, str]) -> dict[str, Any] | None:
    rid = str(person.get("resourceName") or "")
    if not rid.startswith("people/"):
        return None
    pid = rid.split("/", 1)[1]
    name = _primary(person.get("names"))
    photo = _primary([p for p in person.get("photos") or [] if not p.get("default")])
    org = _primary(person.get("organizations"))
    addr = _primary(person.get("addresses"))
    bday = birthday_of(person)
    groups = []
    for m in person.get("memberships") or []:
        g = (m.get("contactGroupMembership") or {}).get("contactGroupResourceName")
        if g and g in group_names:
            groups.append(group_names[g])
    display = name.get("displayName") or _primary(person.get("nicknames")).get("value") or \
        (_primary(person.get("emailAddresses")).get("value")) or (_primary(person.get("phoneNumbers")).get("value")) or ""
    if not display:
        return None
    photo_url = photo.get("url") or ""
    return {
        "v": FORMAT_VERSION,
        "id": pid,
        "name": display,
        "given": name.get("givenName") or "",
        "family": name.get("familyName") or "",
        "nickname": _primary(person.get("nicknames")).get("value") or "",
        "image": photo_url.replace("=s100", "=s400") if photo_url else "",
        "emails": _values(person.get("emailAddresses")),
        "phones": _values(person.get("phoneNumbers"), "canonicalForm") or _values(person.get("phoneNumbers")),
        "address": addr.get("formattedValue") or "",
        "city": addr.get("city") or "",
        "organization": org.get("name") or "",
        "title": org.get("title") or "",
        "birthday": (f"{bday[0]:04d}-{bday[1]:02d}-{bday[2]:02d}" if bday and bday[0] else
                     f"--{bday[1]:02d}-{bday[2]:02d}" if bday else ""),
        "note": (_primary(person.get("biographies")).get("value") or "")[:500],
        "urls": [u["value"] for u in _values(person.get("urls"))],
        "groups": sorted(groups),
        "url": CONTACT_URL.format(id=pid),
    }


def next_birthday(bday: tuple[int | None, int, int], today: date) -> date:
    """Next date of the birthday on or after today (29 Feb → 28 Feb in other years)."""
    for year in (today.year, today.year + 1, today.year + 2):
        try:
            d = date(year, bday[1], bday[2])
        except ValueError:
            d = date(year, 2, 28)
        if d >= today:
            return d
    return today
