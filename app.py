"""
LibreNMS Custom API - FastAPI
Akses data monitoring langsung dari database LibreNMS
"""
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import pymysql
from dotenv import load_dotenv

load_dotenv()

# --- Config ---
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "librenms")
DB_PASS = os.getenv("DB_PASS", "password")
DB_NAME = os.getenv("DB_NAME", "librenms")
API_KEY = os.getenv("API_KEY", "change-me")

app = FastAPI(
    title="LibreNMS Custom API",
    version="1.0.0",
    description="API kustom untuk akses data monitoring LibreNMS",
)
security = HTTPBearer(auto_error=False)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Database ---
def get_db():
    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER,
        password=DB_PASS, database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        yield conn
    finally:
        conn.close()


# --- Auth ---
def verify_api_key(authorization: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if authorization is None:
        raise HTTPException(status_code=401, detail="API key required")
    if authorization.credentials != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return authorization.credentials


# --- Endpoints ---

@app.get("/")
def root():
    return {"service": "LibreNMS Custom API", "version": "1.0.0", "status": "ok"}


@app.get("/devices")
def get_devices(
    status: Optional[int] = None,
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0, ge=0),
    auth=Depends(verify_api_key),
    db=Depends(get_db),
):
    """Daftar semua devices"""
    where = "WHERE 1=1"
    params = []
    if status is not None:
        where += " AND status = %s"
        params.append(status)

    with db.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) as total FROM devices {where}", params)
        total = cur.fetchone()["total"]

        cur.execute(
            f"SELECT device_id, hostname, sysName, sysDescr, version, "
            f"hardware, os, status, uptime, last_polled, location_id "
            f"FROM devices {where} ORDER BY device_id LIMIT %s OFFSET %s",
            params + [limit, offset],
        )
        devices = cur.fetchall()

    for d in devices:
        if d["uptime"]:
            d["uptime_readable"] = str(timedelta(seconds=d["uptime"]))
        if d["last_polled"]:
            d["last_polled"] = d["last_polled"].isoformat() if d["last_polled"] else None
        if d.get("location_id"):
            d["location_id"] = str(d["location_id"])

    return {"total": total, "limit": limit, "offset": offset, "devices": devices}


@app.get("/devices/{device_id}")
def get_device(
    device_id: int,
    auth=Depends(verify_api_key),
    db=Depends(get_db),
):
    """Detail satu device"""
    with db.cursor() as cur:
        cur.execute(
            "SELECT device_id, hostname, sysName, sysDescr, version, "
            "hardware, os, status, uptime, last_polled, location_id, "
            "ip, community, snmpver, port, transport, timeout, "
            "retries, snmp_disable, bgpLocalAs, purpose, type "
            "FROM devices WHERE device_id = %s",
            (device_id,),
        )
        device = cur.fetchone()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    if device["uptime"]:
        device["uptime_readable"] = str(timedelta(seconds=device["uptime"]))
    if device["last_polled"]:
        device["last_polled"] = device["last_polled"].isoformat()

    return device


@app.get("/devices/{device_id}/ports")
def get_device_ports(
    device_id: int,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    auth=Depends(verify_api_key),
    db=Depends(get_db),
):
    """Ports dari suatu device"""
    with db.cursor() as cur:
        cur.execute(
            "SELECT port_id, ifName, ifDescr, ifAlias, ifSpeed, "
            "ifOperStatus, ifAdminStatus, ifInOctets, ifOutOctets, "
            "ifInErrors, ifOutErrors, ifType, ifPhysAddress "
            "FROM ports WHERE device_id = %s "
            "ORDER BY ifName LIMIT %s OFFSET %s",
            (device_id, limit, offset),
        )
        ports = cur.fetchall()
    return {"device_id": device_id, "count": len(ports), "ports": ports}


@app.get("/alerts")
def get_alerts(
    state: Optional[int] = None,
    limit: int = Query(default=50, le=500),
    auth=Depends(verify_api_key),
    db=Depends(get_db),
):
    """Riwayat alerts"""
    where = "WHERE 1=1"
    params = []
    if state is not None:
        where += " AND a.state = %s"
        params.append(state)

    with db.cursor() as cur:
        cur.execute(
            f"SELECT a.id, a.device_id, d.hostname, d.sysName, "
            f"a.rule_id, a.state, a.open, a.timestamp, a.info "
            f"FROM alerts a "
            f"LEFT JOIN devices d ON a.device_id = d.device_id "
            f"{where} ORDER BY a.timestamp DESC LIMIT %s",
            params + [limit],
        )
        alerts = cur.fetchall()

    for a in alerts:
        if a["timestamp"]:
            a["timestamp"] = a["timestamp"].isoformat()

    return {"count": len(alerts), "alerts": alerts}


@app.get("/stats")
def get_stats(
    auth=Depends(verify_api_key),
    db=Depends(get_db),
):
    """Statistik ringkas"""
    with db.cursor() as cur:
        cur.execute("SELECT COUNT(*) as total FROM devices")
        total_devices = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) as total FROM devices WHERE status = 1")
        online = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) as total FROM devices WHERE status = 0")
        offline = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) as total FROM ports")
        total_ports = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) as total FROM alerts WHERE state = 1")
        active_alerts = cur.fetchone()["total"]
        cur.execute(
            "SELECT COUNT(*) as total FROM eventlog "
            "WHERE datetime > NOW() - INTERVAL 24 HOUR"
        )
        events_24h = cur.fetchone()["total"]

    return {
        "devices": {
            "total": total_devices,
            "online": online,
            "offline": offline,
        },
        "ports": {"total": total_ports},
        "alerts": {"active": active_alerts},
        "events_24h": events_24h,
    }


@app.get("/health")
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}
