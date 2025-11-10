import React, { useState, useEffect } from 'react';
import { useApi } from '../hooks/use-api';

interface Alert {
    id: string;
    user_id: string;
    user_email: string;
    user_name: string;
    alert_type: 'RISK_SCORE_INCREASE' | 'SENSITIVE_PAGE_ACCESS' | 'SUSPICIOUS_ACTIVITY' | 'SYSTEM_ANOMALY';
    severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
    title: string;
    description: string;
    metadata: Record<string, any>;
    status: 'active' | 'acknowledged' | 'resolved' | 'archived';
    acknowledged_by?: string;
    acknowledged_at?: string;
    resolved_by?: string;
    resolved_at?: string;
    created_at: string;
    updated_at: string;
}

interface AlertCounts {
    total: number;
    active: number;
    high_priority: number;
    unacknowledged: number;
}

interface AlertsResponse {
    alerts: Alert[];
    total_count: number;
    page: number;
    limit: number;
    has_more: boolean;
}

const AlertsPage: React.FC = () => {
    const { getClient, isReady } = useApi();
    const [alerts, setAlerts] = useState<Alert[]>([]);
    const [counts, setCounts] = useState<AlertCounts>({ total: 0, active: 0, high_priority: 0, unacknowledged: 0 });
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [filters, setFilters] = useState({
        status: '',
        severity: '',
        alert_type: ''
    });
    const [currentPage, setCurrentPage] = useState(1);
    const [hasMore, setHasMore] = useState(false);
    const limit = 20;

    useEffect(() => {
        if (isReady) {
            loadAlerts();
            loadCounts();
        }
    }, [filters, currentPage, isReady]);

    const loadAlerts = async () => {
        if (!isReady) {
            console.log('API not ready, skipping loadAlerts');
            return;
        }

        try {
            setLoading(true);
            const api = getClient();
            const offset = (currentPage - 1) * limit;

            const apiParams = {
                limit,
                offset,
                ...(filters.status && { status: filters.status }),
                ...(filters.severity && { severity: filters.severity }),
                ...(filters.alert_type && { alert_type: filters.alert_type })
            };

            console.log('Making alerts API call with params:', apiParams);
            const response = await api.getAlerts(apiParams);
            console.log('Alerts API response:', response);

            if (!response.error && response.data) {
                const alertsData = response.data as AlertsResponse;
                console.log('Parsed alerts data:', alertsData);
                setAlerts(alertsData.alerts || []);
                setHasMore(alertsData.has_more || false);
            } else {
                setError('Failed to load alerts');
                console.error('Alerts API error:', response);
            }
        } catch (err) {
            setError('Error loading alerts');
            console.error('Error loading alerts:', err);
        } finally {
            setLoading(false);
        }
    };

    const loadCounts = async () => {
        if (!isReady) {
            console.log('API not ready, skipping loadCounts');
            return;
        }

        try {
            const api = getClient();
            const response = await api.getAlertCounts();
            if (!response.error && response.data) {
                setCounts(response.data as AlertCounts);
            }
        } catch (err) {
            console.error('Error loading alert counts:', err);
        }
    };

    const handleAcknowledge = async (alertId: string) => {
        if (!isReady) {
            setError('API not ready');
            return;
        }

        try {
            const api = getClient();
            const response = await api.acknowledgeAlert(alertId);

            if (!response.error) {
                loadAlerts(); // Refresh the list
                loadCounts(); // Refresh counts
            } else {
                setError('Failed to acknowledge alert');
            }
        } catch (err) {
            setError('Error acknowledging alert');
            console.error('Error acknowledging alert:', err);
        }
    };

    const handleResolve = async (alertId: string) => {
        if (!isReady) {
            setError('API not ready');
            return;
        }

        try {
            const api = getClient();
            const response = await api.resolveAlert(alertId);

            if (!response.error) {
                loadAlerts(); // Refresh the list
                loadCounts(); // Refresh counts
            } else {
                setError('Failed to resolve alert');
            }
        } catch (err) {
            setError('Error resolving alert');
            console.error('Error resolving alert:', err);
        }
    };

    const getSeverityColor = (severity: string) => {
        switch (severity) {
            case 'CRITICAL': return 'bg-red-100 text-red-800 border-red-200';
            case 'HIGH': return 'bg-orange-100 text-orange-800 border-orange-200';
            case 'MEDIUM': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
            case 'LOW': return 'bg-blue-100 text-blue-800 border-blue-200';
            default: return 'bg-gray-100 text-gray-800 border-gray-200';
        }
    };

    const getSeverityIcon = (severity: string) => {
        switch (severity) {
            case 'CRITICAL': return '🔴';
            case 'HIGH': return '🟠';
            case 'MEDIUM': return '🟡';
            case 'LOW': return '🔵';
            default: return '⚪';
        }
    };

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'active': return 'bg-red-100 text-red-800';
            case 'acknowledged': return 'bg-yellow-100 text-yellow-800';
            case 'resolved': return 'bg-green-100 text-green-800';
            case 'archived': return 'bg-gray-100 text-gray-800';
            default: return 'bg-gray-100 text-gray-800';
        }
    };

    const formatRelativeTime = (timestamp: string) => {
        const now = new Date();
        const alertTime = new Date(timestamp);
        const diffMs = now.getTime() - alertTime.getTime();
        const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
        const diffDays = Math.floor(diffHours / 24);

        if (diffDays > 0) {
            return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
        } else if (diffHours > 0) {
            return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
        } else {
            const diffMinutes = Math.floor(diffMs / (1000 * 60));
            return `${diffMinutes} minute${diffMinutes > 1 ? 's' : ''} ago`;
        }
    };

    const handleFilterChange = (filterType: string, value: string) => {
        setFilters(prev => ({ ...prev, [filterType]: value }));
        setCurrentPage(1); // Reset to first page when filtering
    };

    if (!isReady || (loading && alerts.length === 0)) {
        return (
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
                    <p className="mt-4 text-gray-600">
                        {!isReady ? 'Initializing API...' : 'Loading alerts...'}
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gray-50">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-gray-900 mb-2">Security Alerts</h1>
                    <p className="text-gray-600">Monitor and manage security alerts and suspicious activities</p>
                </div>

                {/* Summary Cards */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                    <div className="bg-white rounded-lg shadow p-6">
                        <div className="flex items-center">
                            <div className="flex-shrink-0">
                                <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                                    <span className="text-blue-600 font-semibold">📊</span>
                                </div>
                            </div>
                            <div className="ml-4">
                                <p className="text-sm font-medium text-gray-500">Total Alerts</p>
                                <p className="text-2xl font-semibold text-gray-900">{counts.total}</p>
                            </div>
                        </div>
                    </div>

                    <div className="bg-white rounded-lg shadow p-6">
                        <div className="flex items-center">
                            <div className="flex-shrink-0">
                                <div className="w-8 h-8 bg-red-100 rounded-full flex items-center justify-center">
                                    <span className="text-red-600 font-semibold">🚨</span>
                                </div>
                            </div>
                            <div className="ml-4">
                                <p className="text-sm font-medium text-gray-500">Active</p>
                                <p className="text-2xl font-semibold text-gray-900">{counts.active}</p>
                            </div>
                        </div>
                    </div>

                    <div className="bg-white rounded-lg shadow p-6">
                        <div className="flex items-center">
                            <div className="flex-shrink-0">
                                <div className="w-8 h-8 bg-orange-100 rounded-full flex items-center justify-center">
                                    <span className="text-orange-600 font-semibold">⚠️</span>
                                </div>
                            </div>
                            <div className="ml-4">
                                <p className="text-sm font-medium text-gray-500">High Priority</p>
                                <p className="text-2xl font-semibold text-gray-900">{counts.high_priority}</p>
                            </div>
                        </div>
                    </div>

                    <div className="bg-white rounded-lg shadow p-6">
                        <div className="flex items-center">
                            <div className="flex-shrink-0">
                                <div className="w-8 h-8 bg-yellow-100 rounded-full flex items-center justify-center">
                                    <span className="text-yellow-600 font-semibold">🔔</span>
                                </div>
                            </div>
                            <div className="ml-4">
                                <p className="text-sm font-medium text-gray-500">Unacknowledged</p>
                                <p className="text-2xl font-semibold text-gray-900">{counts.unacknowledged}</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Filters */}
                <div className="bg-white rounded-lg shadow mb-6 p-6">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">Status</label>
                            <select
                                value={filters.status}
                                onChange={(e) => handleFilterChange('status', e.target.value)}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            >
                                <option value="">All Statuses</option>
                                <option value="active">Active</option>
                                <option value="acknowledged">Acknowledged</option>
                                <option value="resolved">Resolved</option>
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">Severity</label>
                            <select
                                value={filters.severity}
                                onChange={(e) => handleFilterChange('severity', e.target.value)}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            >
                                <option value="">All Severities</option>
                                <option value="CRITICAL">Critical</option>
                                <option value="HIGH">High</option>
                                <option value="MEDIUM">Medium</option>
                                <option value="LOW">Low</option>
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">Type</label>
                            <select
                                value={filters.alert_type}
                                onChange={(e) => handleFilterChange('alert_type', e.target.value)}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            >
                                <option value="">All Types</option>
                                <option value="RISK_SCORE_INCREASE">Risk Score Increase</option>
                                <option value="SENSITIVE_PAGE_ACCESS">Sensitive Page Access</option>
                                <option value="SUSPICIOUS_ACTIVITY">Suspicious Activity</option>
                                <option value="SYSTEM_ANOMALY">System Anomaly</option>
                            </select>
                        </div>
                    </div>
                </div>

                {/* Error Message */}
                {error && (
                    <div className="bg-red-50 border border-red-200 rounded-md p-4 mb-6">
                        <div className="flex">
                            <div className="flex-shrink-0">
                                <span className="text-red-400">⚠️</span>
                            </div>
                            <div className="ml-3">
                                <p className="text-sm text-red-800">{error}</p>
                            </div>
                            <div className="ml-auto pl-3">
                                <button
                                    onClick={() => setError(null)}
                                    className="text-red-400 hover:text-red-600"
                                >
                                    ✕
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Alerts List */}
                <div className="bg-white rounded-lg shadow">
                    {alerts.length === 0 ? (
                        <div className="p-8 text-center">
                            <div className="text-gray-400 text-6xl mb-4">🔍</div>
                            <h3 className="text-lg font-medium text-gray-900 mb-2">No alerts found</h3>
                            <p className="text-gray-500">No alerts match your current filters.</p>
                        </div>
                    ) : (
                        <div className="divide-y divide-gray-200">
                            {alerts.map((alert) => (
                                <div key={alert.id} className="p-6 hover:bg-gray-50">
                                    <div className="flex items-start justify-between">
                                        <div className="flex-1">
                                            <div className="flex items-center space-x-3 mb-2">
                                                <span className="text-2xl">{getSeverityIcon(alert.severity)}</span>
                                                <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${getSeverityColor(alert.severity)}`}>
                                                    {alert.severity}
                                                </span>
                                                <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusColor(alert.status)}`}>
                                                    {alert.status.toUpperCase()}
                                                </span>
                                                <span className="text-sm text-gray-500">{formatRelativeTime(alert.created_at)}</span>
                                            </div>

                                            <h3 className="text-lg font-medium text-gray-900 mb-1">{alert.title}</h3>
                                            <p className="text-gray-600 mb-2">{alert.description}</p>

                                            <div className="flex items-center text-sm text-gray-500">
                                                <span className="font-medium">{alert.user_name || alert.user_email}</span>
                                                <span className="mx-2">•</span>
                                                <span>{alert.alert_type.replace(/_/g, ' ')}</span>
                                            </div>

                                            {/* Metadata */}
                                            {alert.metadata && Object.keys(alert.metadata).length > 0 && (
                                                <div className="mt-3 p-3 bg-gray-50 rounded-md">
                                                    <p className="text-xs font-medium text-gray-700 mb-1">Additional Details:</p>
                                                    <div className="text-xs text-gray-600">
                                                        {Object.entries(alert.metadata).map(([key, value]) => (
                                                            <div key={key} className="flex">
                                                                <span className="font-medium capitalize">{key.replace(/_/g, ' ')}:</span>
                                                                <span className="ml-2">{typeof value === 'object' ? JSON.stringify(value) : String(value)}</span>
                                                            </div>
                                                        ))}
                                                    </div>
                                                </div>
                                            )}
                                        </div>

                                        {/* Actions */}
                                        <div className="flex flex-col space-y-2 ml-6">
                                            {alert.status === 'active' && (
                                                <>
                                                    <button
                                                        onClick={() => handleAcknowledge(alert.id)}
                                                        className="px-3 py-1 text-xs font-medium text-yellow-700 bg-yellow-100 border border-yellow-300 rounded hover:bg-yellow-200 focus:outline-none focus:ring-2 focus:ring-yellow-500"
                                                    >
                                                        Acknowledge
                                                    </button>
                                                    <button
                                                        onClick={() => handleResolve(alert.id)}
                                                        className="px-3 py-1 text-xs font-medium text-green-700 bg-green-100 border border-green-300 rounded hover:bg-green-200 focus:outline-none focus:ring-2 focus:ring-green-500"
                                                    >
                                                        Resolve
                                                    </button>
                                                </>
                                            )}
                                            {alert.status === 'acknowledged' && (
                                                <button
                                                    onClick={() => handleResolve(alert.id)}
                                                    className="px-3 py-1 text-xs font-medium text-green-700 bg-green-100 border border-green-300 rounded hover:bg-green-200 focus:outline-none focus:ring-2 focus:ring-green-500"
                                                >
                                                    Resolve
                                                </button>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Pagination */}
                {alerts.length > 0 && (
                    <div className="mt-6 flex items-center justify-between">
                        <div className="text-sm text-gray-700">
                            Page {currentPage} {hasMore && '(more available)'}
                        </div>
                        <div className="flex space-x-2">
                            <button
                                onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                                disabled={currentPage === 1}
                                className="px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                Previous
                            </button>
                            <button
                                onClick={() => setCurrentPage(prev => prev + 1)}
                                disabled={!hasMore}
                                className="px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                Next
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
};

export default AlertsPage;