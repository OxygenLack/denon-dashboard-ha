"""API client for the Denon Dashboard backend."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)


class DenonDashboardClient:
    """Client for the Denon Dashboard REST API."""

    def __init__(self, base_url: str, session: aiohttp.ClientSession) -> None:
        self._base = base_url.rstrip("/")
        self._session = session

    async def _get(self, path: str) -> dict[str, Any] | None:
        try:
            async with self._session.get(
                f"{self._base}/api/v1{path}", timeout=aiohttp.ClientTimeout(total=10), ssl=False
            ) as resp:
                if resp.status == 200:
                    return await resp.json()
                _LOGGER.warning("GET %s → %s", path, resp.status)
        except Exception as exc:
            _LOGGER.debug("GET %s error: %s", path, exc)
        return None

    async def _post(self, path: str, data: dict | None = None) -> bool:
        try:
            async with self._session.post(
                f"{self._base}/api/v1{path}",
                json=data or {},
                timeout=aiohttp.ClientTimeout(total=10),
                ssl=False,
            ) as resp:
                return resp.status == 200
        except Exception as exc:
            _LOGGER.debug("POST %s error: %s", path, exc)
            return False

    # -- Read --

    async def get_status(self) -> dict[str, Any] | None:
        return await self._get("/status")

    async def get_device(self) -> dict[str, Any] | None:
        return await self._get("/device")

    async def get_now_playing(self) -> dict[str, Any] | None:
        return await self._get("/media/now-playing")

    # -- Main Zone --

    async def power_on(self) -> bool:
        return await self._post("/power/on")

    async def power_off(self) -> bool:
        return await self._post("/power/off")

    async def set_volume(self, level: float) -> bool:
        return await self._post("/volume", {"level": level})

    async def volume_up(self) -> bool:
        return await self._post("/volume/up")

    async def volume_down(self) -> bool:
        return await self._post("/volume/down")

    async def mute_on(self) -> bool:
        return await self._post("/mute/on")

    async def mute_off(self) -> bool:
        return await self._post("/mute/off")

    async def select_source(self, source: str) -> bool:
        return await self._post("/source", {"source": source})

    async def select_surround(self, mode: str) -> bool:
        return await self._post("/surround", {"mode": mode})

    # -- Zone 2 --

    async def z2_power_on(self) -> bool:
        return await self._post("/zone2/power/on")

    async def z2_power_off(self) -> bool:
        return await self._post("/zone2/power/off")

    async def z2_set_volume(self, level: int) -> bool:
        return await self._post("/zone2/volume", {"level": level})

    async def z2_volume_up(self) -> bool:
        return await self._post("/zone2/volume/up")

    async def z2_volume_down(self) -> bool:
        return await self._post("/zone2/volume/down")

    async def z2_mute_on(self) -> bool:
        return await self._post("/zone2/mute/on")

    async def z2_mute_off(self) -> bool:
        return await self._post("/zone2/mute/off")

    async def z2_select_source(self, source: str) -> bool:
        return await self._post("/zone2/source", {"source": source})

    # -- Media --

    async def media_play(self) -> bool:
        return await self._post("/media/play")

    async def media_pause(self) -> bool:
        return await self._post("/media/pause")

    async def media_stop(self) -> bool:
        return await self._post("/media/stop")

    async def media_next(self) -> bool:
        return await self._post("/media/next")

    async def media_previous(self) -> bool:
        return await self._post("/media/previous")

    # -- Settings --

    async def set_tone(self, **kwargs) -> bool:
        return await self._post("/tone", kwargs)

    async def set_dynamic_eq(self, enabled: bool) -> bool:
        return await self._post("/dynamic-eq", {"enabled": enabled})

    async def set_dynamic_volume(self, mode: str) -> bool:
        return await self._post("/dynamic-volume", {"mode": mode})

    async def set_multeq(self, mode: str) -> bool:
        return await self._post("/multeq", {"mode": mode})

    async def set_eco(self, mode: str) -> bool:
        return await self._post("/eco", {"mode": mode})

    async def send_command(self, command: str) -> bool:
        return await self._post("/command", {"command": command})
