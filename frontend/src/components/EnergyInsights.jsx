import React from 'react';

export default function EnergyInsights({ analytics }) {
    if (!analytics) return null;

    const { trend, peak, predicted_kwh } = analytics;

    const formatTime = (ts) => {
        if (!ts) return '—';
        try {
            return new Date(ts).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
        } catch {
            return ts;
        }
    };

    const isUp = trend?.change_pct > 0;
    const changeTxt = isUp ? 'increased' : 'decreased';
    const pct = Math.abs(trend?.change_pct || 0);

    return (
        <div className="card insights-card">
            <div className="card-header">
                <span className="card-title">💡 Strategic Energy Insights</span>
            </div>
            <div className="insights-list" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>

                <div className="insight-item" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', background: 'var(--color-surface-2)', padding: 'var(--space-3)', borderRadius: 'var(--radius-md)' }}>
                    <div className="insight-icon" style={{ fontSize: '1.5rem', background: 'var(--color-primary-light)', color: 'var(--color-primary)', width: '40px', height: '40px', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: 'var(--radius-sm)' }}>
                        {isUp ? '📈' : '📉'}
                    </div>
                    <div className="insight-text" style={{ fontSize: 'var(--font-sm)', color: 'var(--color-text-secondary)', lineHeight: '1.4' }}>
                        Energy usage has <strong>{changeTxt} by {pct}%</strong> compared to yesterday.
                    </div>
                </div>

                <div className="insight-item" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', background: 'var(--color-surface-2)', padding: 'var(--space-3)', borderRadius: 'var(--radius-md)' }}>
                    <div className="insight-icon" style={{ fontSize: '1.5rem', background: 'var(--color-warning-light)', color: 'var(--color-warning)', width: '40px', height: '40px', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: 'var(--radius-sm)' }}>
                        ⚡
                    </div>
                    <div className="insight-text" style={{ fontSize: 'var(--font-sm)', color: 'var(--color-text-secondary)', lineHeight: '1.4' }}>
                        Peak energy usage occurred at <strong>{formatTime(peak?.peak_time)}</strong>, hitting a high of <strong>{peak?.peak_power}W</strong>.
                    </div>
                </div>

                <div className="insight-item" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', background: 'var(--color-surface-2)', padding: 'var(--space-3)', borderRadius: 'var(--radius-md)' }}>
                    <div className="insight-icon" style={{ fontSize: '1.5rem', background: 'var(--color-success-light)', color: 'var(--color-success)', width: '40px', height: '40px', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: 'var(--radius-sm)' }}>
                        🔮
                    </div>
                    <div className="insight-text" style={{ fontSize: 'var(--font-sm)', color: 'var(--color-text-secondary)', lineHeight: '1.4' }}>
                        Predicted energy consumption for tomorrow is approximately <strong>{predicted_kwh?.toFixed(2) || '—'} kWh</strong>.
                    </div>
                </div>

            </div>
        </div>
    );
}
