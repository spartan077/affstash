-- Affiliate Auto-Pilot Database Schema
-- Run this in your Supabase SQL Editor

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Jobs table: stores video analysis jobs
CREATE TABLE IF NOT EXISTS jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ DEFAULT now(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending',
    input_type TEXT NOT NULL, -- 'youtube_url' or 'upload'
    input_value TEXT NOT NULL, -- the URL or upload filename
    transcript TEXT,
    stt_source TEXT, -- 'subtitles' | 'whisper_local' | 'whisper_groq'
    extracted_entities JSONB,
    affiliate_report JSONB,
    error_message TEXT
);

-- Create index on user_id for faster queries
CREATE INDEX IF NOT EXISTS idx_jobs_user_id ON jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);

-- Uploads table: stores uploaded video file metadata
CREATE TABLE IF NOT EXISTS uploads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ DEFAULT now(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    temp_path TEXT NOT NULL,
    processed BOOLEAN DEFAULT false
);

-- Create index on user_id
CREATE INDEX IF NOT EXISTS idx_uploads_user_id ON uploads(user_id);

-- Enable Row Level Security
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE uploads ENABLE ROW LEVEL SECURITY;

-- RLS Policies: Users can only access their own data
CREATE POLICY "Users can view own jobs"
    ON jobs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own jobs"
    ON jobs FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own jobs"
    ON jobs FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own jobs"
    ON jobs FOR DELETE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can view own uploads"
    ON uploads FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own uploads"
    ON uploads FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own uploads"
    ON uploads FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own uploads"
    ON uploads FOR DELETE
    USING (auth.uid() = user_id);

-- Grant necessary permissions
GRANT ALL ON jobs TO authenticated;
GRANT ALL ON uploads TO authenticated;
GRANT USAGE, SELECT ON SEQUENCE uuid_ossp_seq TO authenticated;
