# RFID Access Controller — Embedded + API

[![CI](https://github.com/MeirG9/rfid-access-controller/actions/workflows/lint.yml/badge.svg)](https://github.com/MeirG9/rfid-access-controller/actions/workflows/lint.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Arduino%20%7C%20ESP8266-blue)
![Backend](https://img.shields.io/badge/backend-FastAPI-green)
![Docker](https://img.shields.io/badge/deployment-Docker-orange)

Hardware-to-API access control bridge connecting an **Arduino Nano** (RDM6300 RFID reader) to an **ESP8266 gateway**, verifying tag UIDs against a containerized **FastAPI + SQLite** backend, and triggering an **ESP-01S relay** pulse on authorized scans.

---

## Architecture

```mermaid
flowchart LR
    Reader["RDM6300 RFID"] --> Nano["Arduino Nano (ATmega328P)"]
    Nano -->|"UART frame"| ESP["ESP8266 Gateway"]
    ESP -->|"POST /api/scan"| API["FastAPI + SQLite (Docker, non-root)"]
    ESP -->|"GET /relay_open (on ok)"| Relay["ESP-01S Relay"]
    UI["Live Dashboard (/)"] -->|"GET /api/recent"| API
```

- **`arduino/Nano/Nano.ino`** — ATmega328P: PWM status LED, ADC-based tick rate, INT0 Turbo button, UART bridge to ESP8266.
- **`arduino/ESP8266/ESP8266.ino`** — Parses UID frames (`STX=0x02` + 10 ASCII-HEX + `ETX=0x03`), calls `/api/scan`, and triggers the relay.
- **`arduino/ESP01S_Relay/ESP01S_Relay.ino`** — Minimal HTTP relay controller (`/relay_on`, `/relay_off`, `/relay_open`).
- **`arduino/config.example.h`** — Safe configuration template (copy to `arduino/config.h`; gitignored).
- **`api/main.py`** — FastAPI backend with strict hex UID validation, optional `X-API-Key` auth, SQLite WAL persistence, and `/health` endpoint.
- **`api/public/dashboard.html`** — Live scan feed using safe DOM `textContent` rendering (XSS-safe).

---

## Quick Start (Backend)

```bash
cd api
# Optional: enable API key protection
export API_KEY="your-strong-random-key"
docker compose up --build -d

# Health check
curl http://localhost:8000/health

# Add a sample UID to allowlist (replace with your own 10-hex-char tag)
curl -X POST http://localhost:8000/api/allow \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{"uid":"A1B2C3D4E5"}'
```

Dashboard: `http://localhost:8000/`

---

## Firmware Setup

1. Copy `arduino/config.example.h` → `arduino/config.h` and fill Wi-Fi credentials and LAN endpoints.
2. Flash each sketch to its board:
   - `arduino/Nano/Nano.ino` → Arduino Nano/Uno (ATmega328P)
   - `arduino/ESP8266/ESP8266.ino` → NodeMCU/ESP8266
   - `arduino/ESP01S_Relay/ESP01S_Relay.ino` → ESP-01S

---

## Security Notes

- **Never commit `arduino/config.h`** or `.env` files — both are excluded via `.gitignore`.
- Set `API_KEY` in the environment to enforce constant-time `X-API-Key` verification on `/api/allow`, `/api/scan`, and `/api/recent`.
- All UID inputs are strictly validated against `^[0-9A-F]{10}$`, and the dashboard renders data strictly via `textContent`.
- Deploy behind a reverse proxy with TLS if used beyond an isolated LAN. See [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
