# Complete Alerts System Setup Guide

## 🚨 Step 1: Create Alerts Table in Supabase

1. **Go to your Supabase Dashboard**
2. **Navigate to SQL Editor**
3. **Execute this SQL:**

```sql
-- Create alerts table
CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    metadata JSONB DEFAULT '{}',
    status VARCHAR(20) DEFAULT 'active',
    acknowledged_by UUID REFERENCES users(id),
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    resolved_by UUID REFERENCES users(id),
    resolved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_alerts_user_id ON alerts(user_id);
CREATE INDEX idx_alerts_created_at ON alerts(created_at DESC);
CREATE INDEX idx_alerts_status ON alerts(status);
CREATE INDEX idx_alerts_severity ON alerts(severity);
CREATE INDEX idx_alerts_type ON alerts(alert_type);

-- Insert sample alerts based on existing users
INSERT INTO alerts (user_id, alert_type, severity, title, description, metadata, status, created_at)
SELECT 
    u.id,
    CASE 
        WHEN rs.score >= 40 THEN 'RISK_SCORE_INCREASE'
        WHEN rs.score >= 30 THEN 'SENSITIVE_PAGE_ACCESS'
        ELSE 'SUSPICIOUS_ACTIVITY'
    END,
    CASE 
        WHEN rs.score >= 45 THEN 'CRITICAL'
        WHEN rs.score >= 35 THEN 'HIGH'
        WHEN rs.score >= 25 THEN 'MEDIUM'
        ELSE 'LOW'
    END,
    CASE 
        WHEN rs.score >= 40 THEN 'Critical Risk Score: ' || rs.score::text || '/50'
        WHEN rs.score >= 30 THEN 'Sensitive Page Access Detected'
        ELSE 'Suspicious Activity Detected'
    END,
    CASE 
        WHEN rs.score >= 40 THEN 'User ' || u.email || ' has a critical risk score of ' || rs.score::text || '/50'
        WHEN rs.score >= 30 THEN 'User ' || u.email || ' accessed administrative pages'
        ELSE 'User ' || u.email || ' exhibited unusual behavior patterns'
    END,
    jsonb_build_object(
        'user_email', u.email,
        'risk_score', rs.score,
        'detection_time', NOW()::text,
        'confidence', (random() * 0.25 + 0.75)::numeric(3,2)
    ),
    CASE 
        WHEN random() < 0.7 THEN 'active'
        WHEN random() < 0.9 THEN 'acknowledged'
        ELSE 'resolved'
    END,
    NOW() - (random() * interval '7 days')
FROM users u
JOIN risk_scores rs ON u.id = rs.user_id
WHERE rs.score >= 25
ORDER BY rs.score DESC
LIMIT 15;
```

## 📧 Step 2: Set up EmailJS for Real Email Notifications

### 2.1 Create EmailJS Account
1. Go to [EmailJS.com](https://www.emailjs.com/)
2. Sign up for a free account
3. Verify your email address

### 2.2 Create Email Service
1. In EmailJS dashboard, go to **Email Services**
2. Click **Add New Service**
3. Choose **Gmail** (recommended) or another provider
4. Follow the setup instructions to connect your Gmail account
5. **Copy the Service ID** (e.g., `service_abc123`)

### 2.3 Create Email Template
1. Go to **Email Templates**
2. Click **Create New Template**
3. Use this template content:

**Template Name:** `high_risk_alert`

**Subject:** `🚨 HIGH RISK ALERT: {{user_email}} (Score: {{risk_score}})`

**Content:**
```html
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
    <div style="background: linear-gradient(135deg, #ff6b6b, #ee5a24); color: white; padding: 20px; border-radius: 10px; text-align: center;">
        <h1 style="margin: 0;">🚨 HIGH RISK ALERT</h1>
        <p style="margin: 10px 0 0 0;">Insider Threat Dashboard</p>
    </div>
    
    <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; margin: 20px 0;">
        <h2 style="color: #e74c3c;">User Risk Score Exceeded Threshold</h2>
        
        <div style="background: white; padding: 15px; border-radius: 8px; border-left: 4px solid #e74c3c;">
            <p><strong>User:</strong> {{user_name}}</p>
            <p><strong>Email:</strong> {{user_email}}</p>
            <p><strong>Risk Score:</strong> <span style="color: #e74c3c; font-weight: bold;">{{risk_score}}/50</span></p>
            <p><strong>Risk Level:</strong> <span style="color: #e74c3c; font-weight: bold;">{{risk_level}}</span></p>
            <p><strong>Alert Time:</strong> {{alert_time}}</p>
        </div>
        
        <h3>Risk Factors:</h3>
        <p style="background: white; padding: 15px; border-radius: 8px;">{{risk_factors}}</p>
        
        <h3>Message:</h3>
        <p style="background: #fff3cd; padding: 15px; border-radius: 8px;">{{message}}</p>
        
        <div style="text-align: center; margin-top: 20px;">
            <a href="{{dashboard_url}}" style="background: #3498db; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px;">
                View Dashboard
            </a>
        </div>
    </div>
    
    <p style="text-align: center; color: #666; font-size: 12px;">
        This is an automated alert from the Insider Threat Dashboard
    </p>
</div>
```

4. **Copy the Template ID** (e.g., `template_xyz789`)

### 2.4 Get API Keys
1. Go to **Account** → **API Keys**
2. **Copy the Public Key** (e.g., `user_abc123xyz`)
3. **Copy the Private Key** (e.g., `abc123xyz789`)

## 🔧 Step 3: Add EmailJS Configuration to .env

Add these lines to your `.env` file in the project root:

```env
# EmailJS Configuration
EMAILJS_SERVICE_ID=service_abc123
EMAILJS_TEMPLATE_ID=template_xyz789
EMAILJS_PUBLIC_KEY=user_abc123xyz
EMAILJS_PRIVATE_KEY=abc123xyz789
```

**Replace the values with your actual EmailJS credentials from steps above.**

## 🧪 Step 4: Test the System

1. **Restart the backend server:**
   ```bash
   # Stop current process and restart
   python api/main.py
   ```

2. **Test alerts page:**
   - Visit `http://localhost:3000/alerts`
   - You should see sample alerts

3. **Test email notifications:**
   ```bash
   python test_email_notification.py
   ```

## ✅ Step 5: Verify Everything Works

After completing all steps:

1. **Alerts Page:** Should show sample alerts with filtering options
2. **Email Notifications:** Should send real emails when risk scores exceed 40
3. **Risk Score Increases:** Accessing `/db-admin` should generate alerts and emails

## 🚀 Ready to Use!

Your complete alerts system with real email notifications is now set up:

- ✅ Alerts table created with sample data
- ✅ Real email notifications via EmailJS
- ✅ Automatic alerts when risk scores exceed 40
- ✅ Admin dashboard for managing alerts
- ✅ Email notifications to `shaikraiyan2005@gmail.com`

## 📧 Email Notification Triggers

Emails will be automatically sent when:
- Any user's risk score increases to 40 or above
- User accesses `/db-admin` page (increases risk score by 2)
- Risk score is manually increased via API

The system will send a professional HTML email with:
- User details and risk score
- Risk factors and recommendations
- Direct link to the dashboard
- Timestamp and alert details