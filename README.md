# LibreNMS Custom API

API REST kustom untuk akses data monitoring dari database LibreNMS.

Dibangun dengan **FastAPI** + **PyMySQL**, jalan sebagai **systemd service** di server LibreNMS.

## 📋 Daftar Endpoint

### Root

```http
GET /
```

Response:
```json
{
  "service": "LibreNMS Custom API",
  "version": "1.0.0",
  "status": "ok"
}
```

### Health Check

```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2026-06-12T11:35:35"
}
```

### Statistik

```http
GET /stats
```

Response:
```json
{
  "devices": {
    "total": 60,
    "online": 60,
    "offline": 0
  },
  "ports": { "total": 2008 },
  "alerts": { "active": 0 },
  "events_24h": 2855
}
```

### Daftar Devices

```http
GET /devices?limit=50&offset=0&status=1
```

| Parameter | Tipe | Default | Keterangan |
|-----------|------|---------|------------|
| `limit` | int | 50 | Maks 500 |
| `offset` | int | 0 | Pagination |
| `status` | int | - | Filter: 1=online, 0=offline |

### Detail Device

```http
GET /devices/{device_id}
```

Response mencakup: hostname, sysName, sysDescr, version, hardware, os, status, uptime, last_polled, location_id, ip, community, snmpver, purpose, type

### Ports Device

```http
GET /devices/{device_id}/ports?limit=50&offset=0
```

### Alerts

```http
GET /alerts?limit=50&state=0
```

| Parameter | Tipe | Default | Keterangan |
|-----------|------|---------|------------|
| `limit` | int | 50 | Maks 500 |
| `state` | int | - | Filter state alert |

## 🔐 Autentikasi

Semua endpoint (kecuali `/` dan `/health`) membutuhkan **Bearer token**.

```
Authorization: Bearer <API_KEY>
```

API Key disimpan di file `.env` pada direktori project.

## 🚀 Instalasi & Deploy

### Prasyarat
- Python 3.8+
- MySQL/MariaDB (database LibreNMS)

### Setup

```bash
# Clone / buat direktori
mkdir -p /opt/librenms-api
cd /opt/librenms-api

# Buat virtual environment
python3 -m venv venv

# Install dependencies
venv/bin/pip install fastapi uvicorn pymysql python-dotenv

# Copy file aplikasi
# app.py, .env, requirements.txt
```

### Konfigurasi `.env`

```
API_KEY=<generate_token_anda>
DB_HOST=localhost
DB_PORT=3306
DB_USER=librenms
DB_PASS=<password_db>
DB_NAME=librenms
```

### Menjalankan

```bash
# Development
venv/bin/uvicorn app:app --host 0.0.0.0 --port 8500 --reload

# Production (systemd)
sudo systemctl start librenms-api
sudo systemctl enable librenms-api
```

### systemd Service

File: `/etc/systemd/system/librenms-api.service`

```ini
[Unit]
Description=LibreNMS Custom API
After=network.target mysql.service

[Service]
Type=simple
User=pde
WorkingDirectory=/opt/librenms-api
ExecStart=/opt/librenms-api/venv/bin/uvicorn app:app --host 0.0.0.0 --port 8500 --app-dir /opt/librenms-api
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

## 🔧 Maintenance

**Restart service**
```bash
sudo systemctl restart librenms-api
```

**Cek log**
```bash
sudo journalctl -u librenms-api -n 50 --no-pager
```

**Cek status**
```bash
systemctl status librenms-api
```

## 🛡️ Keamanan

- API Key disimpan di `.env` — jangan commit ke repository
- MySQL hanya binding ke localhost — koneksi DB aman
- Port API (8500) tidak diekspos ke public tanpa firewall / reverse proxy
- Gunakan SSH tunnel atau reverse proxy (nginx) untuk akses dari luar
