# Changelog

Semua perubahan signifikan pada **LibreNMS Custom API** akan dicatat di sini.

Format berdasarkan [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] - 2026-06-12

### Added
- **Endpoint `/devices`** — List semua devices dengan filter status, limit, offset. 60 devices terdata.
- **Endpoint `/devices/{id}`** — Detail lengkap device (hostname, sysName, hardware, os, uptime, purpose, dll).
- **Endpoint `/devices/{id}/ports`** — Daftar port/interface perangkat (ifName, ifOperStatus, traffic, dll).
- **Endpoint `/alerts`** — Riwayat alert monitoring (state, timestamp, device info).
- **Endpoint `/stats`** — Statistik ringkas (total devices online/offline, ports, active alerts, events 24h).
- **Endpoint `/health`** — Health check API.
- **Endpoint `/`** — Root info service.
- **Autentikasi Bearer Token** — Semua endpoint data diamankan dengan API key.
- **systemd Service** — Auto-restart via `librenms-api.service`, mulai otomatis saat boot.
- **Konfigurasi `.env`** — API key dan koneksi database via environment variables.
- **Python 3.8+ support** — Kompatibel dengan Ubuntu 20.04 LTS (Python 3.8.10).

### Notes
- Database: LibreNMS MySQL — 60 devices, 2008 ports.
- Server: pde-noc (172.16.61.55), Ubuntu 20.04.
- Port: 8500, listen di semua interface (0.0.0.0).
