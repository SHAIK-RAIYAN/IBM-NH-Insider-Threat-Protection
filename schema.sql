-- Insider Threat Dashboard Database Schema
-- Run this script in your Supabase SQL editor

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table - populated by Clerk webhook
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    clerk_id TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    name TEXT,
    role TEXT DEFAULT 'employee',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- User features table - stores ML model input data
CREATE TABLE user_features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    O INTEGER NOT NULL,  -- Openness (OCEAN personality trait)
    C INTEGER NOT NULL,  -- Conscientiousness
    E INTEGER NOT NULL,  -- Extraversion
    A INTEGER NOT NULL,  -- Agreeableness
    N INTEGER NOT NULL,  -- Neuroticism
    total_external_emails INTEGER NOT NULL,
    total_emails_sent INTEGER NOT NULL,
    total_attachments INTEGER NOT NULL,
    avg_email_size FLOAT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Risk scores table - stores ML model output
CREATE TABLE risk_scores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    score FLOAT NOT NULL CHECK (score >= 5 AND score <= 50),
    top_risk_factors JSONB NOT NULL,
    recommendations JSONB NOT NULL,
    last_updated TIMESTAMPTZ DEFAULT NOW()
);

-- Page visits table - tracks user access to sensitive pages for behavioral analysis
CREATE TABLE page_visits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    page_path TEXT NOT NULL,
    visit_timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for optimal query performance
CREATE INDEX idx_users_clerk_id ON users(clerk_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_user_features_user_id ON user_features(user_id);
CREATE INDEX idx_risk_scores_user_id ON risk_scores(user_id);
CREATE INDEX idx_risk_scores_score ON risk_scores(score);
CREATE INDEX idx_risk_scores_last_updated ON risk_scores(last_updated);
CREATE INDEX idx_page_visits_user_timestamp ON page_visits(user_id, visit_timestamp);
CREATE INDEX idx_page_visits_path ON page_visits(page_path);

-- Unique constraint to ensure one feature record per user
ALTER TABLE user_features ADD CONSTRAINT unique_user_features UNIQUE (user_id);

-- Unique constraint to ensure one risk score record per user
ALTER TABLE risk_scores ADD CONSTRAINT unique_user_risk_score UNIQUE (user_id);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger to automatically update updated_at in user_features
CREATE TRIGGER update_user_features_updated_at 
    BEFORE UPDATE ON user_features 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Row Level Security (RLS) policies for data protection
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_features ENABLE ROW LEVEL SECURITY;
ALTER TABLE risk_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE page_visits ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see their own data (employees)
CREATE POLICY "Users can view own data" ON users
    FOR SELECT USING (auth.jwt() ->> 'email' = email);

CREATE POLICY "Users can view own features" ON user_features
    FOR SELECT USING (
        user_id IN (
            SELECT id FROM users WHERE email = auth.jwt() ->> 'email'
        )
    );

CREATE POLICY "Users can view own risk scores" ON risk_scores
    FOR SELECT USING (
        user_id IN (
            SELECT id FROM users WHERE email = auth.jwt() ->> 'email'
        )
    );

CREATE POLICY "Users can view own page visits" ON page_visits
    FOR SELECT USING (
        user_id IN (
            SELECT id FROM users WHERE email = auth.jwt() ->> 'email'
        )
    );

CREATE POLICY "Users can insert own page visits" ON page_visits
    FOR INSERT WITH CHECK (
        user_id IN (
            SELECT id FROM users WHERE email = auth.jwt() ->> 'email'
        )
    );

-- Policy: Admin can see all data
CREATE POLICY "Admin can view all users" ON users
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM users 
            WHERE email = auth.jwt() ->> 'email' 
            AND role = 'admin'
        )
    );

CREATE POLICY "Admin can view all features" ON user_features
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM users 
            WHERE email = auth.jwt() ->> 'email' 
            AND role = 'admin'
        )
    );

CREATE POLICY "Admin can view all risk scores" ON risk_scores
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM users 
            WHERE email = auth.jwt() ->> 'email' 
            AND role = 'admin'
        )
    );

CREATE POLICY "Admin can view all page visits" ON page_visits
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM users 
            WHERE email = auth.jwt() ->> 'email' 
            AND role = 'admin'
        )
    );

-- Service role policies for backend operations
CREATE POLICY "Service role full access users" ON users
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role full access features" ON user_features
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role full access risk scores" ON risk_scores
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role full access page visits" ON page_visits
    FOR ALL USING (auth.role() = 'service_role');