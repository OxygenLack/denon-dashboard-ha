# Denon AVR Dashboard — Home Assistant Integration

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![HACS: Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)

> **Disclaimer:** This is an unofficial, community-developed project. Not affiliated with or endorsed by Denon, Marantz, Sound United/Masimo, or the Home Assistant project.

A custom Home Assistant integration for controlling Denon AVR receivers through the [Denon Dashboard](https://github.com/OxygenLack/denon-dashboard) API. Creates `media_player` entities for Main Zone and Zone 2 with full control.


> **Related:** [Denon Dashboard](https://github.com/OxygenLack/denon-dashboard) — the web UI and API backend this integration connects to.

## How It Works

```
Home Assistant  ──HTTP polling──►  Denon Dashboard  ──telnet──►  Denon AVR
(this integration)                 (FastAPI app)     ──HEOS───►  Receiver
```

This integration does **not** connect directly to the receiver. Instead, it talks to the Denon Dashboard's REST API, which handles all the telnet/HEOS communication. This means:

- Single point of control (no connection conflicts)
- Dashboard handles reconnections and protocol details
- You get both the web UI and HA integration from one backend

## Prerequisites

- A running [Denon Dashboard](https://github.com/OxygenLack/denon-dashboard) instance accessible from your HA server
- The dashboard must be configured and connected to your receiver

## Installation

### Manual Install (Recommended for Self-Hosted GitLab)

1. Copy the `custom_components/denon_avr_telnet/` folder to your HA's `config/custom_components/` directory:

   ```bash
   # If HA config is at /path/to/ha/config/
   cp -r custom_components/denon_avr_telnet /path/to/ha/config/custom_components/
   ```

2. Restart Home Assistant

3. Go to **Settings → Devices & Services → Add Integration**

4. Search for **"Denon AVR Dashboard"**

5. Enter your Dashboard URL (e.g., `http://YOUR_HOST:8080`)

### Via HACS (GitHub Repos Only)

Add this GitHub repository as a custom repository in HACS.

## Configuration

The setup wizard asks for just one thing:

| Field | Example | Description |
|---|---|---|
| **Dashboard URL** | `http://YOUR_HOST:8080` | URL of your running Denon Dashboard |

Everything else (device name, zone names, source names) is pulled automatically from the dashboard's configuration.

## Entities Created

The integration creates two `media_player` entities:

| Entity | Description |
|---|---|
| `media_player.<zone1_name>` | Main Zone (e.g., "Klipsch") |
| `media_player.<zone2_name>` | Zone 2 (e.g., "Kitchen") |

### Supported Features

#### Both Zones
- ✅ Power on/off (independent per zone)
- ✅ Volume set / step up / step down
- ✅ Mute / unmute
- ✅ Select input source (with custom names from dashboard config)
- ✅ Media controls (play/pause/stop/next/previous) — when on a streaming source

#### Main Zone Only
- ✅ Select surround/sound mode
- ✅ Extra attributes (see below)

### Extra State Attributes (Main Zone)

The main zone entity exposes these as attributes for use in automations, templates, and dashboards:

| Attribute | Example | Description |
|---|---|---|
| `raw_source` | `"MPLAY"` | Protocol source code |
| `tone_control` | `false` | Tone controls enabled |
| `bass` | `50` | Bass level (44–56, 50=0dB) |
| `treble` | `50` | Treble level (44–56, 50=0dB) |
| `subwoofer_level` | `50` | Subwoofer trim (38–62, 50=0dB) |
| `multeq` | `"AUDYSSEY"` | MultEQ mode |
| `dynamic_eq` | `true` | Dynamic EQ enabled |
| `dynamic_volume` | `"MED"` | Dynamic Volume mode |
| `eco_mode` | `"AUTO"` | Eco mode |
| `channel_volumes` | `{"FL": 50, ...}` | Per-channel trim levels |
| `speaker_calibration` | `{"FR": -4.5, ...}` | Audyssey calibration offsets |
| `surround_mode` | `"DOLBY AUDIO-DSUR"` | Current surround mode |

### Media Information

When playing from a streaming source (HEOS, Spotify, etc.):

| Attribute | Description |
|---|---|
| `media_title` | Song name |
| `media_artist` | Artist |
| `media_album_name` | Album |
| `media_image_url` | Album art URL |
| `media_content_type` | `music` |

## Automation Examples

### Turn off receiver when leaving home

```yaml
automation:
  - alias: "Receiver off when away"
    trigger:
      - platform: state
        entity_id: person.yourself
        to: "not_home"
        for: "00:10:00"
    action:
      - service: media_player.turn_off
        target:
          entity_id:
          - media_player.main_zone
          - media_player.zone_2
```

### Switch to TV input when TV turns on

```yaml
automation:
  - alias: "TV → eARC input"
    trigger:
      - platform: state
        entity_id: media_player.lg_tv
        to: "on"
    action:
      - service: media_player.select_source
        target:
          entity_id: media_player.main_zone
        data:
          source: "LG eARC"
```

### Morning radio in the kitchen

```yaml
automation:
  - alias: "Morning Kitchen Radio"
    trigger:
      - platform: time
        at: "07:00:00"
    condition:
      - condition: state
        entity_id: person.yourself
        state: "home"
    action:
      - service: media_player.turn_on
        target:
          entity_id: media_player.zone_2
      - service: media_player.select_source
        target:
          entity_id: media_player.zone_2
        data:
          source: "HEOS Music"
      - service: media_player.volume_set
        target:
          entity_id: media_player.zone_2
        data:
          volume_level: 0.25
```

## Troubleshooting

### Integration won't connect

- Verify the dashboard is running: `curl http://YOUR_HOST:8080/api/v1/health`
- Check that HA can reach the dashboard URL (same network / Tailscale)
- Check HA logs for `denon_avr_telnet` errors

### Entities show "unavailable"

- The dashboard may have lost its telnet connection to the receiver
- Check dashboard logs: `docker logs denon-dashboard`
- The receiver might be powered off at the wall (telnet needs standby power)

### Source names don't match

- Source names come from the dashboard's `DENON_SOURCE_NAMES` environment variable
- Update the dashboard config, restart its container, then reload the HA integration

### Polling interval

The integration polls the dashboard every 3 seconds. This is not configurable yet but provides near-real-time state in HA while keeping API load low.

## License

MIT
