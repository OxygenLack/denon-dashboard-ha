"""Media player platform for Denon AVR Telnet."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api_client import DenonDashboardClient
from .const import DOMAIN, MEDIA_SOURCES, SCAN_INTERVAL_SECONDS, ZONE_MAIN, ZONE_2

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(seconds=SCAN_INTERVAL_SECONDS)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Denon AVR media player entities."""
    data = hass.data[DOMAIN][entry.entry_id]
    client: DenonDashboardClient = data["client"]
    device: dict = data["device"]

    device_name = device.get("device_name", "Denon AVR")
    zone1_name = device.get("zone1_name", "Main Zone")
    zone2_name = device.get("zone2_name", "Zone 2")
    sources = device.get("sources", [])
    source_name_map = device.get("source_name_map", {})

    main_zone = DenonAvrMediaPlayer(
        client, zone1_name, ZONE_MAIN, entry.entry_id, sources, source_name_map, device_name
    )
    zone2 = DenonAvrMediaPlayer(
        client, zone2_name, ZONE_2, entry.entry_id, sources, source_name_map, device_name
    )

    async_add_entities([main_zone, zone2], True)


class DenonAvrMediaPlayer(MediaPlayerEntity):
    """Denon AVR media player entity backed by Dashboard API."""

    _attr_has_entity_name = True
    _attr_should_poll = True

    def __init__(
        self,
        client: DenonDashboardClient,
        name: str,
        zone: str,
        entry_id: str,
        sources: list[dict],
        source_name_map: dict[str, str],
        device_name: str,
    ) -> None:
        self._client = client
        self._zone = zone
        self._attr_name = name
        self._attr_unique_id = f"denon_avr_{entry_id}_{zone}"
        self._sources = sources
        self._source_name_map = source_name_map
        self._device_name = device_name
        self._status: dict[str, Any] = {}
        self._now_playing: dict[str, Any] | None = None
        self._play_state: str | None = None

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, self._attr_unique_id)},
            "name": f"{self._device_name} ({self._attr_name})",
            "manufacturer": "Denon",
            "model": "AVR (via Dashboard)",
        }

    @property
    def supported_features(self) -> MediaPlayerEntityFeature:
        features = (
            MediaPlayerEntityFeature.VOLUME_SET
            | MediaPlayerEntityFeature.VOLUME_MUTE
            | MediaPlayerEntityFeature.VOLUME_STEP
            | MediaPlayerEntityFeature.TURN_ON
            | MediaPlayerEntityFeature.TURN_OFF
            | MediaPlayerEntityFeature.SELECT_SOURCE
        )
        if self._zone == ZONE_MAIN:
            features |= MediaPlayerEntityFeature.SELECT_SOUND_MODE

        src = self._raw_source
        if src in MEDIA_SOURCES:
            features |= (
                MediaPlayerEntityFeature.PLAY
                | MediaPlayerEntityFeature.PAUSE
                | MediaPlayerEntityFeature.STOP
                | MediaPlayerEntityFeature.NEXT_TRACK
                | MediaPlayerEntityFeature.PREVIOUS_TRACK
            )
        return features

    @property
    def _raw_source(self) -> str | None:
        if self._zone == ZONE_MAIN:
            return self._status.get("source")
        return self._status.get("z2_source")

    @property
    def state(self) -> MediaPlayerState:
        if self._zone == ZONE_MAIN:
            power = self._status.get("power")
        else:
            power = self._status.get("z2_power")

        if not power:
            return MediaPlayerState.OFF

        if self._raw_source in MEDIA_SOURCES:
            if self._play_state == "play":
                return MediaPlayerState.PLAYING
            if self._play_state == "pause":
                return MediaPlayerState.PAUSED

        return MediaPlayerState.ON

    @property
    def volume_level(self) -> float | None:
        if self._zone == ZONE_MAIN:
            vol = self._status.get("volume")
            if vol is not None:
                return min(vol / 98.0, 1.0)
        else:
            vol = self._status.get("z2_volume")
            if vol is not None:
                return min(vol / 98.0, 1.0)
        return None

    @property
    def is_volume_muted(self) -> bool | None:
        if self._zone == ZONE_MAIN:
            return self._status.get("muted")
        return self._status.get("z2_muted")

    @property
    def source(self) -> str | None:
        src = self._raw_source
        if src:
            return self._source_name_map.get(src, src)
        return None

    @property
    def source_list(self) -> list[str]:
        return [s["name"] for s in self._sources]

    @property
    def sound_mode(self) -> str | None:
        if self._zone == ZONE_MAIN:
            return self._status.get("surround_mode")
        return None

    @property
    def sound_mode_list(self) -> list[str] | None:
        if self._zone == ZONE_MAIN:
            return [
                "MOVIE", "MUSIC", "GAME", "DIRECT", "PURE DIRECT",
                "STEREO", "AUTO", "MULTI CH STEREO",
            ]
        return None

    @property
    def media_title(self) -> str | None:
        return self._now_playing.get("song") if self._now_playing else None

    @property
    def media_artist(self) -> str | None:
        return self._now_playing.get("artist") if self._now_playing else None

    @property
    def media_album_name(self) -> str | None:
        return self._now_playing.get("album") if self._now_playing else None

    @property
    def media_image_url(self) -> str | None:
        return self._now_playing.get("image_url") if self._now_playing else None

    @property
    def media_content_type(self) -> MediaType | None:
        if self._raw_source in MEDIA_SOURCES:
            return MediaType.MUSIC
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {"raw_source": self._raw_source}
        if self._zone == ZONE_MAIN:
            for key in (
                "tone_control", "bass", "treble", "subwoofer_level",
                "multeq", "dynamic_eq", "dynamic_volume", "eco_mode",
                "channel_volumes", "speaker_calibration", "surround_mode",
            ):
                val = self._status.get(key)
                if val is not None:
                    attrs[key] = val
        return attrs

    # -- Update --

    async def async_update(self) -> None:
        status = await self._client.get_status()
        if status:
            self._status = status

        if self._raw_source in MEDIA_SOURCES:
            np = await self._client.get_now_playing()
            if np:
                self._now_playing = np.get("now_playing")
                self._play_state = np.get("play_state")
            else:
                self._now_playing = None
                self._play_state = None
        else:
            self._now_playing = None
            self._play_state = None

    # -- Commands --

    async def async_turn_on(self) -> None:
        if self._zone == ZONE_MAIN:
            await self._client.power_on()
        else:
            await self._client.z2_power_on()

    async def async_turn_off(self) -> None:
        if self._zone == ZONE_MAIN:
            await self._client.power_off()
        else:
            await self._client.z2_power_off()

    async def async_set_volume_level(self, volume: float) -> None:
        level = round(volume * 98, 1)
        if self._zone == ZONE_MAIN:
            await self._client.set_volume(level)
        else:
            await self._client.z2_set_volume(int(level))

    async def async_volume_up(self) -> None:
        if self._zone == ZONE_MAIN:
            await self._client.volume_up()
        else:
            await self._client.z2_volume_up()

    async def async_volume_down(self) -> None:
        if self._zone == ZONE_MAIN:
            await self._client.volume_down()
        else:
            await self._client.z2_volume_down()

    async def async_mute_volume(self, mute: bool) -> None:
        if self._zone == ZONE_MAIN:
            await (self._client.mute_on() if mute else self._client.mute_off())
        else:
            await (self._client.z2_mute_on() if mute else self._client.z2_mute_off())

    async def async_select_source(self, source: str) -> None:
        # Reverse lookup: display name → protocol code
        code = source
        for s in self._sources:
            if s["name"] == source:
                code = s["id"]
                break
        if self._zone == ZONE_MAIN:
            await self._client.select_source(code)
        else:
            await self._client.z2_select_source(code)

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        if self._zone == ZONE_MAIN:
            await self._client.select_surround(sound_mode)

    async def async_media_play(self) -> None:
        await self._client.media_play()
        self._play_state = "play"

    async def async_media_pause(self) -> None:
        await self._client.media_pause()
        self._play_state = "pause"

    async def async_media_stop(self) -> None:
        await self._client.media_stop()
        self._play_state = "stop"

    async def async_media_next_track(self) -> None:
        await self._client.media_next()

    async def async_media_previous_track(self) -> None:
        await self._client.media_previous()
