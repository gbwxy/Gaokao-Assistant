CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wechat_openid TEXT UNIQUE NOT NULL,
  nickname TEXT NOT NULL,
  avatar_url TEXT,
  phone TEXT,
  membership_level TEXT NOT NULL DEFAULT 'normal',
  membership_cycle TEXT NOT NULL DEFAULT 'free',
  quota_daily INTEGER NOT NULL DEFAULT 10,
  quota_used INTEGER NOT NULL DEFAULT 0,
  api_ak TEXT UNIQUE NOT NULL,
  api_sk_hash TEXT NOT NULL,
  api_sk_preview TEXT NOT NULL,
  api_status TEXT NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS student_profiles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  province TEXT NOT NULL,
  exam_year INTEGER NOT NULL,
  subject_combo TEXT NOT NULL,
  score INTEGER NOT NULL,
  rank INTEGER NOT NULL,
  batch TEXT NOT NULL,
  preferred_cities TEXT[] NOT NULL DEFAULT '{}',
  preferred_majors TEXT[] NOT NULL DEFAULT '{}',
  risk_preference TEXT NOT NULL DEFAULT 'steady',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS assessments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type TEXT NOT NULL,
  result_code TEXT NOT NULL,
  scores JSONB NOT NULL,
  confidence NUMERIC NOT NULL DEFAULT 0.8,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS schools (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  province TEXT NOT NULL,
  city TEXT NOT NULL,
  level_tags TEXT[] NOT NULL DEFAULT '{}',
  ownership TEXT NOT NULL,
  school_type TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'gaokao-vault',
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS majors (
  id TEXT PRIMARY KEY,
  code TEXT NOT NULL,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  degree TEXT NOT NULL,
  duration_years INTEGER NOT NULL,
  future_directions TEXT[] NOT NULL DEFAULT '{}',
  source TEXT NOT NULL DEFAULT 'gaokao-vault',
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS school_majors (
  id TEXT PRIMARY KEY,
  school_id TEXT NOT NULL REFERENCES schools(id),
  major_id TEXT NOT NULL REFERENCES majors(id),
  subject_requirement TEXT NOT NULL,
  tuition INTEGER NOT NULL,
  campus TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'gaokao-vault',
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS enrollment_plans (
  id TEXT PRIMARY KEY,
  school_id TEXT NOT NULL REFERENCES schools(id),
  major_id TEXT NOT NULL REFERENCES majors(id),
  province TEXT NOT NULL,
  year INTEGER NOT NULL,
  batch TEXT NOT NULL,
  subject_combo TEXT NOT NULL,
  plan_count INTEGER NOT NULL,
  source TEXT NOT NULL DEFAULT 'gaokao-vault',
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS score_lines (
  id TEXT PRIMARY KEY,
  school_id TEXT NOT NULL REFERENCES schools(id),
  major_id TEXT NOT NULL REFERENCES majors(id),
  province TEXT NOT NULL,
  year INTEGER NOT NULL,
  min_score INTEGER NOT NULL,
  min_rank INTEGER NOT NULL,
  avg_score INTEGER,
  source TEXT NOT NULL DEFAULT 'gaokao-vault',
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS score_segments (
  id TEXT PRIMARY KEY,
  province TEXT NOT NULL,
  year INTEGER NOT NULL,
  score INTEGER NOT NULL,
  cumulative_rank INTEGER NOT NULL,
  source TEXT NOT NULL DEFAULT 'gaokao-vault',
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS charters (
  id TEXT PRIMARY KEY,
  school_id TEXT NOT NULL REFERENCES schools(id),
  year INTEGER NOT NULL,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  source_url TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'gaokao-vault',
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS policy_documents (
  id TEXT PRIMARY KEY,
  province TEXT NOT NULL,
  year INTEGER NOT NULL,
  title TEXT NOT NULL,
  source_url TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS policy_clauses (
  id TEXT PRIMARY KEY,
  document_id TEXT NOT NULL REFERENCES policy_documents(id),
  clause_type TEXT NOT NULL,
  body TEXT NOT NULL,
  risk_level TEXT NOT NULL DEFAULT 'medium'
);

CREATE TABLE IF NOT EXISTS expert_skills (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  persona_type TEXT NOT NULL,
  positioning TEXT NOT NULL,
  heuristic TEXT NOT NULL,
  disclaimer TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS llm_providers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT UNIQUE NOT NULL,
  base_url TEXT NOT NULL,
  api_key_ciphertext TEXT NOT NULL,
  models TEXT[] NOT NULL DEFAULT '{}',
  health_status TEXT NOT NULL DEFAULT 'healthy',
  route_tags TEXT[] NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS api_clients (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  ak TEXT UNIQUE NOT NULL,
  sk_hash TEXT NOT NULL,
  qps INTEGER NOT NULL DEFAULT 5,
  daily_limit INTEGER NOT NULL DEFAULT 100,
  status TEXT NOT NULL DEFAULT 'active',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS usage_ledger (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  event_type TEXT NOT NULL,
  amount INTEGER NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS orders (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  plan TEXT NOT NULL,
  cycle TEXT NOT NULL,
  amount_cents INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'paid',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS offline_sync_jobs (
  id TEXT PRIMARY KEY,
  mode TEXT NOT NULL,
  status TEXT NOT NULL,
  stage TEXT NOT NULL,
  progress_current INTEGER NOT NULL DEFAULT 0,
  progress_total INTEGER NOT NULL DEFAULT 0,
  command TEXT NOT NULL,
  logs TEXT[] NOT NULL DEFAULT '{}',
  checkpoint TEXT,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_schools_name ON schools USING gin (to_tsvector('simple', name));
CREATE INDEX IF NOT EXISTS idx_majors_name ON majors USING gin (to_tsvector('simple', name));
CREATE INDEX IF NOT EXISTS idx_plans_lookup ON enrollment_plans (province, year, subject_combo);
CREATE INDEX IF NOT EXISTS idx_score_lines_lookup ON score_lines (province, year, min_rank);
