import io
import csv
import random
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, Response
from auth import token_required
from models import get_db
from simulator import get_device_status, set_device_status
from config import THRESHOLDS

api_bp = Blueprint("api", __name__)

# In-memory activity log (ring buffer, last 50 events)
_activity_log = []

def log_activity(event_type, message, severity="info"):
    """Append to in-memory activity log."""
    _activity_log.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "type": event_type,
        "message": message,
        "severity": severity,
    })
    if len(_activity_log) > 50:
        _activity_log.pop(0)


@api_bp.route("/api/sensor-data", methods=["GET"])
@token_required
def sensor_data():
    """Get latest sensor reading with alerts, KPIs, health, and status."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM energy_logs ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()

    if row is None:
        conn.close()
        return jsonify({"error": "No data available yet"}), 404

    today_start = datetime.now().strftime("%Y-%m-%d 00:00:00")
    cursor.execute(
        """SELECT
             COALESCE(SUM(power * 2.0 / 3600000), 0) as today_energy_kwh,
             COALESCE(AVG(power), 0) as avg_power,
             COUNT(*) * 2 as runtime_seconds
           FROM energy_logs
           WHERE timestamp >= ? AND device_status = 'ON'""",
        (today_start,),
    )
    kpis = cursor.fetchone()

    # Yesterday energy for trend comparison
    yesterday_start = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d 00:00:00")
    yesterday_end   = datetime.now().strftime("%Y-%m-%d 00:00:00")
    cursor.execute(
        """SELECT COALESCE(SUM(power * 2.0 / 3600000), 0) as yesterday_kwh
           FROM energy_logs WHERE timestamp >= ? AND timestamp < ?""",
        (yesterday_start, yesterday_end),
    )
    yesterday = cursor.fetchone()
    conn.close()

    data = dict(row)

    # Alert classification: info / warning / critical
    alerts = []
    if data["power"] > THRESHOLDS["power_high"]:
        alerts.append({"level": "critical", "message": f"High power spike detected — {data['power']:.0f}W"})
        log_activity("power_spike", f"Power spike: {data['power']:.0f}W", "critical")
    if data["temperature"] > THRESHOLDS["temperature_high"]:
        alerts.append({"level": "critical", "message": f"Temperature critical — {data['temperature']:.1f}°C"})
        log_activity("temp_high", f"High temperature: {data['temperature']:.1f}°C", "critical")
    if data.get("voltage") and (
        data["voltage"] < THRESHOLDS["voltage_low"] or data["voltage"] > THRESHOLDS["voltage_high"]
    ):
        alerts.append({"level": "warning", "message": f"Voltage out of range — {data['voltage']:.1f}V"})
    if data["device_status"] == "OFF":
        alerts.append({"level": "warning", "message": "Main energy unit is currently offline"})
    if not alerts:
        alerts.append({"level": "success", "message": "All systems operating normally"})

    voltage = data.get("voltage", 230)
    voltage_stability  = max(0, 100 - abs(voltage - 230) * 5)
    temp_safety        = max(0, 100 - max(0, data["temperature"] - 40) * 2.5)
    current_stability  = max(0, 100 - max(0, data["current"] - 15) * 5)

    today_kwh     = kpis["today_energy_kwh"]
    yesterday_kwh = yesterday["yesterday_kwh"] or 0
    trend_pct = 0
    if yesterday_kwh > 0:
        trend_pct = round(((today_kwh - yesterday_kwh) / yesterday_kwh) * 100, 1)

    return jsonify({
        "sensor": data,
        "kpis": {
            "today_energy_kwh": round(today_kwh, 3),
            "avg_power": round(kpis["avg_power"], 1),
            "runtime_seconds": kpis["runtime_seconds"],
            "yesterday_energy_kwh": round(yesterday_kwh, 3),
            "trend_pct": trend_pct,
        },
        "alerts": alerts,
        "health": {
            "voltage_stability": round(voltage_stability, 1),
            "temperature_safety": round(temp_safety, 1),
            "current_stability": round(current_stability, 1),
        },
        "device_status": get_device_status(),
        "last_updated": data.get("timestamp", ""),
    })


@api_bp.route("/api/toggle-device", methods=["POST"])
@token_required
def toggle_device():
    """Toggle device ON/OFF. Operators only."""
    if request.user.get("role") != "user":
        return jsonify({"error": "Only operators can toggle the device"}), 403

    current    = get_device_status()
    new_status = "OFF" if current == "ON" else "ON"
    set_device_status(new_status)
    user = request.user.get("username", "operator")
    log_activity("device_toggle", f"Device turned {new_status} by {user}", "warning" if new_status == "OFF" else "info")
    return jsonify({"device_status": new_status, "message": f"Device turned {new_status}"})


@api_bp.route("/api/analytics", methods=["GET"])
@token_required
def analytics():
    """Advanced analytics for managers only."""
    if request.user.get("role") != "manager":
        return jsonify({"error": "Access denied"}), 403

    range_type = request.args.get("range", "today")
    conn = get_db()
    cursor = conn.cursor()

    now = datetime.now()
    if range_type == "week":
        start = (now - timedelta(days=7)).strftime("%Y-%m-%d 00:00:00")
    elif range_type == "month":
        start = (now - timedelta(days=30)).strftime("%Y-%m-%d 00:00:00")
    else:
        start = now.strftime("%Y-%m-%d 00:00:00")

    cursor.execute(
        """SELECT timestamp, power, temperature, current, voltage
           FROM energy_logs WHERE timestamp >= ? ORDER BY timestamp ASC""",
        (start,),
    )
    timeline = [dict(r) for r in cursor.fetchall()]

    # Weekly daily totals
    cursor.execute(
        """SELECT DATE(timestamp) as day, SUM(power * 2.0 / 3600000) as energy_kwh
           FROM energy_logs WHERE timestamp >= ?
           GROUP BY DATE(timestamp) ORDER BY day ASC""",
        ((now - timedelta(days=7)).strftime("%Y-%m-%d 00:00:00"),),
    )
    weekly = [dict(r) for r in cursor.fetchall()]

    # Peak power
    cursor.execute(
        "SELECT MAX(power) as peak_power, timestamp as peak_time FROM energy_logs WHERE timestamp >= ?",
        (start,),
    )
    peak = dict(cursor.fetchone())

    # Efficiency trend
    cursor.execute(
        """SELECT strftime('%%H', timestamp) as hour, AVG(power) as avg_power
           FROM energy_logs WHERE timestamp >= ?
           GROUP BY strftime('%%H', timestamp) ORDER BY hour""",
        (start,),
    )
    efficiency = [dict(r) for r in cursor.fetchall()]

    # Health score
    cursor.execute(
        """SELECT AVG(temperature) as avg_temp, AVG(voltage) as avg_voltage
           FROM energy_logs WHERE timestamp >= ? AND device_status = 'ON'""",
        (start,),
    )
    health_row = cursor.fetchone()

    # Today vs yesterday KWh comparison
    today_start     = now.strftime("%Y-%m-%d 00:00:00")
    yesterday_start = (now - timedelta(days=1)).strftime("%Y-%m-%d 00:00:00")
    cursor.execute(
        "SELECT COALESCE(SUM(power * 2.0 / 3600000), 0) as kwh FROM energy_logs WHERE timestamp >= ?",
        (today_start,),
    )
    today_kwh = cursor.fetchone()["kwh"]

    cursor.execute(
        "SELECT COALESCE(SUM(power * 2.0 / 3600000), 0) as kwh FROM energy_logs WHERE timestamp >= ? AND timestamp < ?",
        (yesterday_start, today_start),
    )
    yesterday_kwh = cursor.fetchone()["kwh"]
    conn.close()

    # Trend
    trend_pct = 0
    if yesterday_kwh > 0:
        trend_pct = round(((today_kwh - yesterday_kwh) / yesterday_kwh) * 100, 1)

    # Simple next-day prediction: use today's rate extrapolated to 24h + small random noise
    hour_of_day = now.hour + now.minute / 60.0
    daily_rate = (today_kwh / hour_of_day * 24) if hour_of_day > 0 else 0
    predicted_kwh = round(daily_rate * (1 + random.uniform(-0.05, 0.05)), 3)

    avg_temp    = health_row["avg_temp"]    or 40
    avg_voltage = health_row["avg_voltage"] or 230
    health_score = max(0, min(100, 100 - abs(avg_voltage - 230) * 2 - max(0, avg_temp - 45) * 1.5))

    return jsonify({
        "timeline": timeline,
        "weekly": weekly,
        "peak": peak,
        "efficiency": efficiency,
        "health_score": round(health_score, 1),
        "range": range_type,
        "trend": {
            "today_kwh": round(today_kwh, 3),
            "yesterday_kwh": round(yesterday_kwh, 3),
            "change_pct": trend_pct,
        },
        "predicted_kwh": predicted_kwh,
    })


@api_bp.route("/api/activity-log", methods=["GET"])
@token_required
def activity_log():
    """Return recent system activity log."""

    # Supplement with some DB-derived events if log is sparse
    events = list(reversed(_activity_log[-20:]))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT timestamp, device_status, power, temperature
           FROM energy_logs
           ORDER BY id DESC LIMIT 100"""
    )
    rows = cursor.fetchall()
    conn.close()

    # Detect state changes in recent DB rows
    db_events = []
    prev_status = None
    for row in reversed(rows):
        st = row["device_status"]
        if prev_status is not None and st != prev_status:
            db_events.append({
                "timestamp": row["timestamp"],
                "type": "device_change",
                "message": f"Device turned {st}",
                "severity": "warning" if st == "OFF" else "info",
            })
        if row["power"] and row["power"] > THRESHOLDS["power_high"]:
            db_events.append({
                "timestamp": row["timestamp"],
                "type": "power_spike",
                "message": f"Power spike: {row['power']:.0f}W",
                "severity": "critical",
            })
        if row["temperature"] and row["temperature"] > THRESHOLDS["temperature_high"]:
            db_events.append({
                "timestamp": row["timestamp"],
                "type": "temp_high",
                "message": f"High temp: {row['temperature']:.1f}°C",
                "severity": "critical",
            })
        prev_status = st

    combined = sorted(events + db_events, key=lambda x: x["timestamp"], reverse=True)[:20]
    return jsonify({"events": combined})


@api_bp.route("/api/export-csv", methods=["GET"])
@token_required
def export_csv():
    """Export energy logs as CSV. Manager only."""
    if request.user.get("role") != "manager":
        return jsonify({"error": "Access denied"}), 403

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, timestamp, temperature, humidity, current, power, voltage, device_status "
        "FROM energy_logs ORDER BY timestamp DESC LIMIT 5000"
    )
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID","Timestamp","Temperature(°C)","Humidity(%)","Current(A)","Power(W)","Voltage(V)","Device Status"])
    for row in rows:
        writer.writerow([row["id"], row["timestamp"], row["temperature"],
                         row["humidity"], row["current"], row["power"],
                         row["voltage"], row["device_status"]])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=energy_logs.csv"},
    )


@api_bp.route("/api/my-login-history", methods=["GET"])
@token_required
def my_login_history():
    """Return personal login activity for the authenticated user."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM login_history WHERE username = ? ORDER BY id DESC LIMIT 50",
        (request.user.get("username"),)
    )
    rows = cursor.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@api_bp.route("/api/system-login-history", methods=["GET"])
@token_required
def system_login_history():
    """Return system-wide login activity (Managers only)."""
    if request.user.get("role") != "manager":
        return jsonify({"error": "Access denied"}), 403

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM login_history ORDER BY id DESC LIMIT 100"
    )
    rows = cursor.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
