const API_BASE = '/api';

export async function fetchApi(endpoint, options = {}) {
    const token = localStorage.getItem('token');

    const config = {
        headers: {
            'Content-Type': 'application/json',
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
            ...options.headers,
        },
        ...options,
    };

    const response = await fetch(`${API_BASE}${endpoint}`, config);

    if (response.status === 401) {
        // Only redirect to login if this is a protected route (token existed but was rejected)
        // For the login endpoint itself, just throw the error so the form can display it
        if (token && endpoint !== '/login') {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            window.location.href = '/login';
            throw new Error('Unauthorized');
        }
    }

    if (!response.ok) {
        const error = await response.json().catch(() => ({ error: 'Invalid credentials' }));
        throw new Error(error.error || 'Request failed');
    }

    // Handle CSV downloads
    const contentType = response.headers.get('content-type');
    if (contentType && contentType.includes('text/csv')) {
        return response;
    }

    return response.json();
}

export function login(email, password) {
    return fetchApi('/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
    });
}

export function getSensorData() {
    return fetchApi('/sensor-data');
}

export function toggleDevice() {
    return fetchApi('/toggle-device', { method: 'POST' });
}

export function getAnalytics(range = 'today') {
    return fetchApi(`/analytics?range=${range}`);
}

export async function exportCSV() {
    const response = await fetchApi('/export-csv');
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'energy_logs.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
}

export function getMyLoginHistory() {
    return fetchApi('/my-login-history');
}

export function getSystemLoginHistory() {
    return fetchApi('/system-login-history');
}

export function register(full_name, email, mobile_number, password) {
    return fetchApi('/register', {
        method: 'POST',
        body: JSON.stringify({ full_name, email, mobile_number, password })
    });
}
