-- ================================================
-- AI Call Logs Table for Supabase
-- Links to existing leads and stores AI analysis
-- ================================================

-- Create AI Call Logs Table
CREATE TABLE IF NOT EXISTS public.ai_call_logs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    
    -- Link to existing leads table
    lead_id UUID REFERENCES public.leads(id) ON DELETE SET NULL,
    
    -- Call Metadata
    phone_number TEXT NOT NULL,
    company_name TEXT,
    call_direction TEXT CHECK (call_direction IN ('inbound', 'outbound')) DEFAULT 'outbound',
    
    -- Timestamps
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    duration_seconds INTEGER DEFAULT 0,
    
    -- AI-Generated Content
    transcript TEXT,
    summary TEXT,
    sentiment_score DECIMAL(3,2) CHECK (sentiment_score BETWEEN -1.00 AND 1.00),
    customer_intent TEXT,
    
    -- Call Outcome
    outcome TEXT,
    urgency_level TEXT CHECK (urgency_level IN ('low', 'medium', 'high')),
    
    -- Additional Data
    key_topics TEXT[], -- Array of keywords
    action_items JSONB, -- Structured action items
    objections_raised TEXT[],
    buying_signals TEXT[],
    
    -- Recording
    recording_url TEXT,
    
    -- Metadata
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_ai_call_logs_phone ON public.ai_call_logs(phone_number);
CREATE INDEX idx_ai_call_logs_lead_id ON public.ai_call_logs(lead_id);
CREATE INDEX idx_ai_call_logs_timestamp ON public.ai_call_logs(timestamp DESC);
CREATE INDEX idx_ai_call_logs_sentiment ON public.ai_call_logs(sentiment_score);

-- Create updated_at trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_ai_call_logs_updated_at
    BEFORE UPDATE ON public.ai_call_logs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Enable Row Level Security (RLS)
ALTER TABLE public.ai_call_logs ENABLE ROW LEVEL SECURITY;

-- Create policies (adjust based on your auth setup)
CREATE POLICY "Enable read access for all users" ON public.ai_call_logs
    FOR SELECT USING (true);

CREATE POLICY "Enable insert for service role" ON public.ai_call_logs
    FOR INSERT WITH CHECK (true);

-- Grant permissions
GRANT ALL ON public.ai_call_logs TO service_role;
GRANT SELECT ON public.ai_call_logs TO anon, authenticated;

-- Verify table creation
SELECT 'ai_call_logs table created successfully!' AS status;
