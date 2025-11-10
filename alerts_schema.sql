-- Alerts Table Schema for Insider Threat Dashboard
-- Execute this SQL in your Supabase SQL Editor

CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    alert_type VARCHAR(50) NOT NULL CHECK (alert_type IN (
        'RISK_SCORE_INCREASE',
        'SENSITIVE_PAGE_ACCESS', 
        'SUSPICIOUS_ACTIVITY',
        'SYSTEM_ANOMALY'
    )),
    severity VARCHAR(20) NOT NULL CHECK (severity IN (
        'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    )),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    metadata JSONB DEFAULT '{}',
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN (
        'active', 'acknowledged', 'resolved', 'archived'
    )),
    acknowledged_by UUID REFERENCES users(id),
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    resolved_by UUID REFERENCES users(id),
    resolved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_alerts_user_id ON alerts(user_id);
CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON alerts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);
CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts(severity);
CREATE INDEX IF NOT EXISTS idx_alerts_type ON alerts(alert_type);

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_alerts_status_created ON alerts(status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_user_status ON alerts(user_id, status);

-- Insert some sample alerts for testing
INSERT INTO alerts (user_id, alert_type, severity, title, description, metadata) 
SELECT 
    u.id,
    'RISK_SCORE_INCREASE',
    CASE 
        WHEN rs.score >= 40 THEN 'HIGH'
        WHEN rs.score >= 30 THEN 'MEDIUM'
        ELSE 'LOW'
    END,
    'Risk Score Increase Detected',
    'User risk score has increased significantly',
    jsonb_build_object(
        'old_score', rs.score - 5,
        'new_score', rs.score,
        'increase', 5.0,
        'reason', 'DB Admin Page Access'
    )
FROM users u
JOIN risk_scores rs ON u.id = rs.user_id
WHERE rs.score >= 25
LIMIT 5;