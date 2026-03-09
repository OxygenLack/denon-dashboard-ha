# CLAUDE.md — Denon Dashboard HA Integration

This file provides context for AI assistants working on this project.

## Project Overview

A Home Assistant custom integration (`custom_components/denon_avr_telnet/`) that creates `media_player` entities by polling the Denon Dashboard REST API.

## Architecture

```
custom_components/denon_avr_telnet/
├── __init__.py       → Entry setup: creates API client, fetches device info, forwards to platform
├── api_client.py     → DenonDashboardClient: aiohttp wrapper for all /api/v1/* endpoints
├── config_flow.py    → Config flow: asks for Dashboard URL, validates connection
├── const.py          → Constants: domain, defaults, media source list
├── manifest.json     → HA integration manifest
├── media_player.py   → Two MediaPlayerEntity instances (main zone + zone 2)
├── strings.json      → Config flow strings
└── translations/
    └── en.json       → English translations
```

## Data Flow

1. **Setup**: `__init__.py` creates `DenonDashboardClient` with the dashboard URL, fetches `/api/v1/device` for config
2. **Platform**: `media_player.py` creates two entities — main zone and zone 2
3. **Polling**: HA calls `async_update()` every 3 seconds → `GET /api/v1/status` + `GET /api/v1/media/now-playing`
4. **Commands**: User actions call `async_turn_on()`, `async_set_volume_level()`, etc. → `POST` to dashboard API

## Key Design Decisions

- **API client, not direct connection**: All receiver communication goes through the dashboard. No telnet/HEOS code in the integration.
- **Polling, not WebSocket**: HA's entity model works naturally with polling. 3-second interval balances responsiveness vs load.
- **Two entities from one config entry**: Both zones share the same API client and status response.
- **Source reverse lookup**: `async_select_source()` maps display name → protocol code using the source list from `/api/v1/device`.

## Dashboard API Endpoints Used

| Integration Action | API Call |
|---|---|
| State update | `GET /api/v1/status` |
| Device/source config | `GET /api/v1/device` |
| Now playing | `GET /api/v1/media/now-playing` |
| Power | `POST /api/v1/power/{on,off}` or `/zone2/power/{on,off}` |
| Volume | `POST /api/v1/volume` or `/zone2/volume` |
| Source | `POST /api/v1/source` or `/zone2/source` |
| Media | `POST /api/v1/media/{play,pause,stop,next,previous}` |
| Surround | `POST /api/v1/surround` |
| Mute | `POST /api/v1/mute/{on,off}` or `/zone2/mute/{on,off}` |

## Common Tasks

- **Add a new feature**: Add method to `api_client.py`, add property/command to `media_player.py`
- **Change polling interval**: Edit `SCAN_INTERVAL_SECONDS` in `const.py`
- **Add config options**: Extend `config_flow.py` and `const.py`
- **Add extra attributes**: Add to `extra_state_attributes` property in `media_player.py`

## Zone Handling

The `/api/v1/status` response contains both zones' data in one response:
- Main zone: `power`, `volume`, `muted`, `source`, `surround_mode`, etc.
- Zone 2: `z2_power`, `z2_volume`, `z2_muted`, `z2_source`

Each entity reads its own fields from the same status dict.

## Media Sources

Sources that support HEOS media controls (play/pause/next/prev):
`NET`, `MPLAY`, `BT`, `USB`, `USB/IPOD`, `SPOTIFY`, `PANDORA`, `SIRIUSXM`, `IRADIO`, `SERVER`, `FAVORITES`

When the current source is in this set, `supported_features` includes media transport flags.
