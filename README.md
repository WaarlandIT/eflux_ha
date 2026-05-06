# E-Flux Home Assistant Integration

A HACS-compatible custom integration that pulls your **E-Flux** charging-station data into Home Assistant.

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz/)

---

## What it provides

| Sensor | Description |
|---|---|
| Organisation Name | Your E-Flux account/organisation name |
| Total Charge Locations | Number of charge locations on your account |
| Total Charge Points | Total number of charge points |
| Charge Points Available | Charge points currently free |
| Charge Points In Use | Charge points actively charging |
| Last Session Energy | Energy delivered in the last session (kWh) |
| Last Session Duration | Duration of the last session (minutes) |
| Last Session Cost | Cost of the last session (EUR) |
| Last Session Location | Location name of the last session |
| Last Session Start | Start time of the last session |
| Total Sessions | Cumulative session count |
| Total Energy Delivered | Cumulative energy delivered (kWh) |
| Total Revenue | Cumulative revenue (EUR) |

---

## Requirements

- Home Assistant 2024.1 or newer  
- **E-Flux Enterprise subscription** (the API is an Enterprise-only feature)  
- An E-Flux API key (find it in your dashboard under *Settings → API Access*)

---

## Installation via HACS

1. Open HACS in Home Assistant.  
2. Go to **Integrations** → three-dot menu → **Custom repositories**.  
3. Add the URL of this repository and choose category **Integration**.  
4. Click **Download**.  
5. Restart Home Assistant.

## Manual installation

Copy the `custom_components/e_flux` folder into your Home Assistant `config/custom_components/` directory, then restart.

---

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**.  
2. Search for **E-Flux**.  
3. Enter your API key and click **Submit**.

The integration will create a single device called **E-Flux** with all sensors attached to it.

You can adjust the poll interval (default 5 minutes) via the integration's **Configure** button.

---

## Notes

- The E-Flux API (`dashboard.e-flux.io/api`) requires a Bearer-token in every request.  
- All sensors are updated on a single coordinated poll to respect API rate limits.  
- Sensor values fall back to `None` / `unavailable` if a particular API endpoint returns no data.
