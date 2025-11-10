-- Migration: Add page_visits table for behavioral monitoring
-- Run this script on existing databases to add the new page_visits table

-- Create page_visits table
CREATE TABLE IF NOT EXISTS page_visits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    page_path TEXT NOT NULL,
    visit_timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- Add indexes for optimal query performance
CREATE INDEX IF NOT EXISTS idx_page_visits_user_timestamp ON page_visits(user_id, visit_timestamp);
CREATE INDEX IF NOT EXISTS idx_page_visits_path ON page_visits(page_path);

-- Enable Row Level Security
ALTER TABLE page_visits ENABLE ROW LEVEL SECURITY;

-- Add RLS policies for page_visits table
DO $$
BEGIN
    -- Policy: Users can view own page visits
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies 
        WHERE tablename = 'page_visits' 
        AND policyname = 'Users can view own page visits'
    ) THEN
        CREATE POLICY "Users can view own page visits" ON page_visits
            FOR SELECT USING (
                user_id IN (
                    SELECT id FROM users WHERE email = auth.jwt() ->> 'email'
                )
            );
    END IF;

    -- Policy: Users can insert own page visits
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies 
        WHERE tablename = 'page_visits' 
        AND policyname = 'Users can insert own page visits'
    ) THEN
        CREATE POLICY "Users can insert own page visits" ON page_visits
            FOR INSERT WITH CHECK (
                user_id IN (
                    SELECT id FROM users WHERE email = auth.jwt() ->> 'email'
                )
            );
    END IF;

    -- Policy: Admin can view all page visits
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies 
        WHERE tablename = 'page_visits' 
        AND policyname = 'Admin can view all page visits'
    ) THEN
        CREATE POLICY "Admin can view all page visits" ON page_visits
            FOR ALL USING (
                EXISTS (
                    SELECT 1 FROM users 
                    WHERE email = auth.jwt() ->> 'email' 
                    AND role = 'admin'
                )
            );
    END IF;

    -- Policy: Service role full access
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies 
        WHERE tablename = 'page_visits' 
        AND policyname = 'Service role full access page visits'
    ) THEN
        CREATE POLICY "Service role full access page visits" ON page_visits
            FOR ALL USING (auth.role() = 'service_role');
    END IF;
END
$$;

-- Verify the table was created successfully
SELECT 
    'page_visits table created successfully' as status,
    COUNT(*) as existing_records
FROM page_visits;