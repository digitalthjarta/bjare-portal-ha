"""Client for the Bjäre Kraft customer portal (portal.bjarekraft.se).

The portal has no login. It identifies the connection from the caller's public
IP address, so every call must be made from the network of the house.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any

import aiohttp

BASE_URL = "https://portal.bjarekraft.se/api/portal/1.0"
ACCESS_URL = f"{BASE_URL}/access/"
PREPAID_URL = f"{BASE_URL}/prepaid/"

ACTION_ACTIVATE = "activate"
ACTION_DEACTIVATE = "deactivate"
ACTION_UPDATE = "update"

TIMEOUT = aiohttp.ClientTimeout(total=30)


class BjareError(Exception):
    """Generic portal error."""


class BjareNotIdentified(BjareError):
    """The portal could not identify the connection (wrong network)."""


class BjareClient:
    """Small async wrapper around the two portal endpoints."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def get_access(self) -> dict[str, Any]:
        """Return the access record for the connection we are calling from."""
        try:
            async with self._session.get(ACCESS_URL, timeout=TIMEOUT) as resp:
                return await self._parse(resp)
        except aiohttp.ClientError as err:
            raise BjareError(f"Could not reach the portal: {err}") from err

    async def set_prepaid(self, action: str, end_date: date | None) -> dict[str, Any]:
        """Activate, deactivate or move the end date of high speed.

        The response has the same shape as get_access().
        """
        body = {
            "action": action,
            "endDate": end_date.isoformat() if end_date else "",
        }
        # Sent exactly like the portal's own page does (XHR with a string body).
        try:
            async with self._session.post(
                PREPAID_URL,
                data=json.dumps(body),
                headers={"Content-Type": "text/plain;charset=UTF-8"},
                timeout=TIMEOUT,
            ) as resp:
                return await self._parse(resp)
        except aiohttp.ClientError as err:
            raise BjareError(f"Could not reach the portal: {err}") from err

    @staticmethod
    async def _parse(resp: aiohttp.ClientResponse) -> dict[str, Any]:
        if resp.status == 404:
            raise BjareNotIdentified(
                "The portal could not identify the connection. Home Assistant must "
                "reach the internet through the Bjäre fiber connection in the house."
            )
        if resp.status != 200:
            text = await resp.text()
            raise BjareError(f"Portal returned HTTP {resp.status}: {text[:200]}")
        try:
            data = json.loads(await resp.text())
        except ValueError as err:
            raise BjareError("Portal returned invalid JSON") from err
        if not isinstance(data, dict):
            raise BjareError("Portal returned an unexpected response")
        return data


def address_string(data: dict[str, Any]) -> str:
    """Format the address the same way the portal does."""
    street = f"{data.get('streetName', '')} {data.get('streetNumber', '')}{data.get('streetLittera') or ''}"
    city = f"{data.get('postalCode', '')} {data.get('city', '')}".strip()
    return ", ".join(part.strip() for part in (street, city) if part.strip())
