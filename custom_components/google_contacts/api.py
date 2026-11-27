"""Minimal People API client (read only) on top of the Home Assistant OAuth2 session."""

from __future__ import annotations

from typing import Any

from aiohttp import ClientError, ClientResponseError, ClientSession
from homeassistant.const import CONF_ACCESS_TOKEN
from homeassistant.helpers import config_entry_oauth2_flow

from .const import PAGE_SIZE, PEOPLE_API, PERSON_FIELDS


class GoogleContactsError(Exception):
    """Talking to Google failed."""


class GoogleContactsAuthError(GoogleContactsError):
    """The grant is no longer valid (reauthentication needed)."""


class PeopleApi:
    def __init__(self, websession: ClientSession, session: config_entry_oauth2_flow.OAuth2Session) -> None:
        self._web = websession
        self._session = session

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            await self._session.async_ensure_token_valid()
        except ClientResponseError as err:
            if err.status in (400, 401):
                raise GoogleContactsAuthError("token refresh failed") from err
            raise GoogleContactsError(str(err)) from err
        headers = {"Authorization": f"Bearer {self._session.token[CONF_ACCESS_TOKEN]}"}
        try:
            async with self._web.get(f"{PEOPLE_API}/{path}", params=params, headers=headers) as resp:
                if resp.status in (401, 403):
                    raise GoogleContactsAuthError(f"People API answered {resp.status}")
                if resp.status >= 400:
                    raise GoogleContactsError(f"People API answered {resp.status}")
                return await resp.json()
        except ClientError as err:
            raise GoogleContactsError(str(err)) from err

    async def connections(self) -> list[dict[str, Any]]:
        """All contacts of the account (all pages)."""
        out: list[dict[str, Any]] = []
        token: str | None = None
        while True:
            params: dict[str, Any] = {"personFields": PERSON_FIELDS, "pageSize": PAGE_SIZE, "sortOrder": "FIRST_NAME_ASCENDING"}
            if token:
                params["pageToken"] = token
            data = await self._get("people/me/connections", params)
            out.extend(data.get("connections") or [])
            token = data.get("nextPageToken")
            if not token:
                return out

    async def groups(self) -> list[dict[str, Any]]:
        """Contact groups (labels)."""
        data = await self._get("contactGroups", {"pageSize": 1000, "groupFields": "name,groupType,memberCount"})
        return data.get("contactGroups") or []
