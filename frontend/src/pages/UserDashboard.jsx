import { useState, useEffect, useCallback } from 'react';
import Navbar from '../components/Navbar';
import DeviceControl from '../components/DeviceControl';
import LoginHistory from '../components/LoginHistory';
import ActivityLog from '../components/ActivityLog';
import { getSensorData, toggleDevice, getMyLoginHistory } from '../api';

const ALERT_ICONS = { critical: '🔴', warning: '⚠️', success: '✅', info: 'ℹ️' };

function getHealthColor(v) {
    if (v >= 80) return 'var(--color-success)';
    if (v >= 50) return 'var(--color-warning)';
    return 'var(--color-danger)';
}

function formatRuntime(sec) {
    if (!sec) return '0m';
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    return h > 0 ? `${h}h ${m}m` : `${m}m`;
}

function formatTimestamp(ts) {
    if (!ts) return '—';
    try {
        const d = new Date(ts);
        return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch { return ts; }
}

export default function UserDashboard() {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [toggling, setToggling] = useState(false);
    const [error, setError] = useState('');
    const [now, setNow] = useState(new Date());
    const [loginHistory, setLoginHistory] = useState([]);
    const [activityLog, setActivityLog] = useState([]);

    // Clock ticker
    useEffect(() => {
        const t = setInterval(() => setNow(new Date()), 1000);
        return () => clearInterval(t);
    }, []);

    const fetchData = useCallback(async () => {
        try {
            const result = await getSensorData();
            setData(result);
            setError('');
        } catch (err) {
            setError('Sensor connection failed');
        } finally {
            setLoading(false);
        }
    }, []);

    const fetchHistory = useCallback(async () => {
        try {
            const hist = await getMyLoginHistory();
            setLoginHistory(hist);
        } catch (err) {
            console.error('Failed to load login history', err);
        }
    }, []);

    const fetchActivity = useCallback(async () => {
        try {
            const res = await fetch('/api/activity-log', {
                headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
            });
            if (res.ok) {
                const d = await res.json();
                setActivityLog(d.events?.filter(e => e.type !== 'system_login') || []);
            }
        } catch (e) { console.error(e); }
    }, []);

    useEffect(() => {
        fetchData();
        fetchHistory();
        fetchActivity();
        const id = setInterval(fetchData, 2000);
        const aid = setInterval(fetchActivity, 10000);
        return () => { clearInterval(id); clearInterval(aid); };
    }, [fetchData, fetchHistory, fetchActivity]);

    const handleToggle = async () => {
        setToggling(true);
        try {
            await toggleDevice();
            await fetchData();
        } catch { setError('Failed to toggle device'); }
        finally { setToggling(false); }
    };

    if (loading) return (
        <>
            <div className="status-bar"><span>EnergyIQ Platform</span></div>
            <Navbar />
            <div className="loading-container" style={{ minHeight: '60vh' }}>
                <div className="spinner"></div>
                <p className="loading-text">Connecting to sensors...</p>
            </div>
        </>
    );

    const { sensor, kpis, alerts, health, device_status, last_updated } = data || {};
    const isOnline = device_status === 'ON';
    const systemState = error ? 'degraded' : isOnline ? 'normal' : 'warning';

    const criticalCount = (alerts || []).filter(a => a.level === 'critical').length;
    const warningCount = (alerts || []).filter(a => a.level === 'warning').length;

    return (
        <>
            {/* ── System Status Bar ── */}
            <div className="status-bar">
                <div className="status-bar-left">
                    <div className="status-bar-item">
                        <span className={`status-dot ${error ? 'offline' : 'online'}`}></span>
                        <span>System {error ? 'Degraded' : 'Online'}</span>
                    </div>
                    <div className="status-divider"></div>
                    <div className="status-bar-item">
                        <span className={`status-dot ${isOnline ? 'online' : 'offline'}`}></span>
                        <span>Device {device_status}</span>
                    </div>
                    {criticalCount > 0 && <>
                        <div className="status-divider"></div>
                        <div className="status-bar-item" style={{ color: '#fca5a5' }}>
                            <span>⚠ {criticalCount} critical alert{criticalCount > 1 ? 's' : ''}</span>
                        </div>
                    </>}
                </div>
                <div className="status-bar-right">
                    <div className="status-bar-item">
                        <span>Connected Devices: 1</span>
                    </div>
                    <div className="status-divider"></div>
                    <div className="status-bar-item">
                        <span>Last update: {formatTimestamp(last_updated)}</span>
                    </div>
                    <div className="status-divider"></div>
                    <div className="status-bar-item">
                        <span>{now.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}</span>
                    </div>
                </div>
            </div>

            <Navbar />

            <div className="dashboard">
                <div className="dashboard-header">
                    <h1>Operator Dashboard</h1>
                    <p>Real-time IoT monitoring and device control</p>
                </div>

                {error && <div className="form-error" style={{ marginBottom: 'var(--space-6)' }}>⚠️ {error}</div>}

                <div className="dashboard-grid">
                    {/* ── LEFT COLUMN ── */}
                    <div className="dashboard-col">

                        {/* KPIs */}
                        <div className="card">
                            <div className="card-header">
                                <span className="card-title">📈 Key Performance Indicators</span>
                                <span className="live-dot">Live</span>
                            </div>
                            <div className="kpi-grid">
                                <div className="card kpi-card metric-card">
                                    <div className="card-title">Today Energy</div>
                                    <div className="card-value">{kpis?.today_energy_kwh?.toFixed(3) ?? '—'}</div>
                                    <div className="card-unit">kWh</div>
                                    {kpis?.trend_pct !== undefined && (
                                        <div style={{ marginTop: 'var(--space-2)' }}>
                                            <span className={kpis.trend_pct > 0 ? 'trend-up' : kpis.trend_pct < 0 ? 'trend-down' : 'trend-flat'}>
                                                {kpis.trend_pct > 0 ? '▲' : kpis.trend_pct < 0 ? '▼' : '—'} {Math.abs(kpis.trend_pct)}% vs yesterday
                                            </span>
                                        </div>
                                    )}
                                </div>
                                <div className="card kpi-card metric-card">
                                    <div className="card-title">Avg Power</div>
                                    <div className="card-value">{kpis?.avg_power?.toFixed(0) ?? '—'}</div>
                                    <div className="card-unit">W</div>
                                </div>
                                <div className="card kpi-card metric-card">
                                    <div className="card-title">Runtime</div>
                                    <div className="card-value">{formatRuntime(kpis?.runtime_seconds)}</div>
                                    <div className="card-unit">today</div>
                                </div>
                            </div>
                        </div>

                        {/* Live Metrics */}
                        <div className="card">
                            <div className="card-header">
                                <span className="card-title">📡 Live Operational Metrics</span>
                            </div>
                            <div className="metrics-grid">
                                {[
                                    { label: 'Temperature', value: sensor?.temperature?.toFixed(1), unit: '°C', icon: '🌡️', bg: 'var(--color-danger-light)', color: 'var(--color-danger)' },
                                    { label: 'Humidity', value: sensor?.humidity?.toFixed(1), unit: '%', icon: '💧', bg: 'var(--color-info-light)', color: 'var(--color-info)' },
                                    { label: 'Current', value: sensor?.current?.toFixed(2), unit: 'A', icon: '⚡', bg: 'var(--color-warning-light)', color: 'var(--color-warning)' },
                                    { label: 'Live Power', value: sensor?.power?.toFixed(0), unit: 'W', icon: '🔋', bg: 'var(--color-success-light)', color: 'var(--color-success)' },
                                ].map(({ label, value, unit, icon, bg, color }) => (
                                    <div key={label} className="card metric-card">
                                        <div className="card-icon" style={{ background: bg, color }}>{icon}</div>
                                        <div className="card-title" style={{ marginTop: 'var(--space-3)' }}>{label}</div>
                                        <div className="card-value">{value ?? '—'}<span className="card-unit"> {unit}</span></div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Device Control */}
                        <DeviceControl
                            isOnline={isOnline}
                            device_status={device_status}
                            sensor={sensor}
                            onToggle={handleToggle}
                            toggling={toggling}
                        />
                    </div>

                    {/* ── RIGHT COLUMN ── */}
                    <div className="dashboard-col">

                        {/* System Health */}
                        <div className="card">
                            <div className="card-header">
                                <span className="card-title">🛡️ System Health</span>
                                <span className="badge badge-primary">
                                    {(() => {
                                        const avg = ((health?.voltage_stability || 0) + (health?.temperature_safety || 0) + (health?.current_stability || 0)) / 3;
                                        return `${avg.toFixed(0)}% Overall`;
                                    })()}
                                </span>
                            </div>
                            <div className="health-grid">
                                {[
                                    { label: 'Voltage Stability', value: health?.voltage_stability },
                                    { label: 'Temp Safety', value: health?.temperature_safety },
                                    { label: 'Current Stability', value: health?.current_stability },
                                ].map(({ label, value }) => (
                                    <div key={label} className="health-item">
                                        <div className="health-label">{label}</div>
                                        <div className="health-bar-track">
                                            <div className="health-bar-fill" style={{ width: `${value ?? 0}%`, background: getHealthColor(value) }}></div>
                                        </div>
                                        <div className="health-value" style={{ color: getHealthColor(value) }}>
                                            {value?.toFixed(0) ?? 0}%
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Alerts */}
                        <div className="card">
                            <div className="card-header">
                                <span className="card-title">🚨 Active Alerts</span>
                                {criticalCount > 0 && <span className="badge badge-danger">{criticalCount} critical</span>}
                                {criticalCount === 0 && warningCount > 0 && <span className="badge badge-warning">{warningCount} warning</span>}
                            </div>
                            <div className="alert-list">
                                {(alerts || []).length > 0 ? (
                                    (alerts || []).map((a, i) => (
                                        <div key={i} className={`alert-item ${a.level}`}>
                                            <span className="alert-icon">{ALERT_ICONS[a.level] || 'ℹ️'}</span>
                                            <span className="alert-text">{a.message}</span>
                                        </div>
                                    ))
                                ) : (
                                    <div className="alert-item success">
                                        <span className="alert-icon">✅</span>
                                        <span className="alert-text">All systems operating normally</span>
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Today Trend */}
                        <div className="card trend-card">
                            <div className="card-header">
                                <span className="card-title">📊 Energy Trend</span>
                            </div>
                            <div className="trend-row">
                                <span className="trend-label">Today so far</span>
                                <span className="trend-value">{kpis?.today_energy_kwh?.toFixed(3) ?? '—'} kWh</span>
                            </div>
                            <div className="trend-row">
                                <span className="trend-label">Yesterday total</span>
                                <span className="trend-value">{kpis?.yesterday_energy_kwh?.toFixed(3) ?? '—'} kWh</span>
                            </div>
                            <div className="trend-row">
                                <span className="trend-label">Change vs yesterday</span>
                                <span className={kpis?.trend_pct > 0 ? 'trend-change-up' : 'trend-change-down'}>
                                    {kpis?.trend_pct > 0 ? '▲' : '▼'} {Math.abs(kpis?.trend_pct ?? 0)}%
                                </span>
                            </div>
                            <div className="trend-row">
                                <span className="trend-label">Active time today</span>
                                <span className="trend-value">{formatRuntime(kpis?.runtime_seconds)}</span>
                            </div>
                        </div>

                        {/* Activity Log */}
                        <ActivityLog events={activityLog} />

                    </div>
                </div>

                <hr className="section-divider" />

                <LoginHistory historyData={loginHistory} title="My Login Activity" />

            </div>
        </>
    );
}
