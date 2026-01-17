-- ============================================
-- SEO Dashboard - Supabase Database Schema
-- ============================================
-- Run this SQL in your Supabase SQL Editor to create the required tables

-- Keywords table: tracks all keywords and their status
CREATE TABLE IF NOT EXISTS keywords (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE,
    status TEXT DEFAULT 'seed' CHECK (status IN ('seed', 'pending', 'research completed', 'ready_for_content', 'published', 'failed')),
    source TEXT DEFAULT '01-seed-keywords',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Research data table: stores SEO research results
CREATE TABLE IF NOT EXISTS research_data (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE REFERENCES keywords(keyword) ON DELETE CASCADE,
    search_intent TEXT,
    topic_summary TEXT,
    long_tail_keywords JSONB DEFAULT '[]'::jsonb,
    semantic_subtopics JSONB DEFAULT '[]'::jsonb,
    people_also_ask JSONB DEFAULT '[]'::jsonb,
    top_competitors JSONB DEFAULT '[]'::jsonb,
    content_gaps JSONB DEFAULT '[]'::jsonb,
    competitor_analysis JSONB DEFAULT '{}'::jsonb,
    content_outline JSONB DEFAULT '{}'::jsonb,
    estimated_word_count INTEGER DEFAULT 2000,
    suggested_format TEXT DEFAULT 'guide',
    status TEXT DEFAULT 'completed',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Content briefs table: stores content specifications for writing
CREATE TABLE IF NOT EXISTS content_briefs (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE REFERENCES keywords(keyword) ON DELETE CASCADE,
    main_keyword TEXT,
    secondary_keyword TEXT,
    topic TEXT,
    wordcounts INTEGER DEFAULT 2200,
    specific TEXT,
    status TEXT DEFAULT 'ready',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Blog results table: tracks published blog posts
CREATE TABLE IF NOT EXISTS blog_results (
    id SERIAL PRIMARY KEY,
    keyword TEXT NOT NULL UNIQUE REFERENCES keywords(keyword) ON DELETE CASCADE,
    topic TEXT,
    shopify_blog_id TEXT,
    shopify_url TEXT,
    shopify_handle TEXT,
    word_count INTEGER DEFAULT 0,
    status TEXT DEFAULT 'published',
    published_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- API settings table: stores API keys and configuration
CREATE TABLE IF NOT EXISTS api_settings (
    id SERIAL PRIMARY KEY,
    setting_key TEXT NOT NULL UNIQUE,
    setting_value TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================
-- INDEXES for better query performance
-- ============================================

CREATE INDEX IF NOT EXISTS idx_keywords_status ON keywords(status);
CREATE INDEX IF NOT EXISTS idx_keywords_created ON keywords(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_research_keyword ON research_data(keyword);
CREATE INDEX IF NOT EXISTS idx_briefs_keyword ON content_briefs(keyword);
CREATE INDEX IF NOT EXISTS idx_results_keyword ON blog_results(keyword);
CREATE INDEX IF NOT EXISTS idx_settings_key ON api_settings(setting_key);

-- ============================================
-- TRIGGER: Auto-update updated_at timestamp
-- ============================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply trigger to all tables
DROP TRIGGER IF EXISTS update_keywords_updated_at ON keywords;
CREATE TRIGGER update_keywords_updated_at
    BEFORE UPDATE ON keywords
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_research_data_updated_at ON research_data;
CREATE TRIGGER update_research_data_updated_at
    BEFORE UPDATE ON research_data
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_content_briefs_updated_at ON content_briefs;
CREATE TRIGGER update_content_briefs_updated_at
    BEFORE UPDATE ON content_briefs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_blog_results_updated_at ON blog_results;
CREATE TRIGGER update_blog_results_updated_at
    BEFORE UPDATE ON blog_results
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_api_settings_updated_at ON api_settings;
CREATE TRIGGER update_api_settings_updated_at
    BEFORE UPDATE ON api_settings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- ROW LEVEL SECURITY (Optional but recommended)
-- ============================================
-- Uncomment these if you want to enable RLS

-- ALTER TABLE keywords ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE research_data ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE content_briefs ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE blog_results ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE api_settings ENABLE ROW LEVEL SECURITY;

-- Create policies to allow all operations (adjust as needed)
-- CREATE POLICY "Allow all" ON keywords FOR ALL USING (true);
-- CREATE POLICY "Allow all" ON research_data FOR ALL USING (true);
-- CREATE POLICY "Allow all" ON content_briefs FOR ALL USING (true);
-- CREATE POLICY "Allow all" ON blog_results FOR ALL USING (true);
-- CREATE POLICY "Allow all" ON api_settings FOR ALL USING (true);

-- ============================================
-- SAMPLE DATA (Optional - for testing)
-- ============================================

-- INSERT INTO keywords (keyword, status, source) VALUES
-- ('best dog food for senior dogs', 'seed', '01-seed-keywords'),
-- ('cat carrier for travel', 'seed', '01-seed-keywords'),
-- ('how to train a puppy', 'seed', '01-seed-keywords');
