-- Run in the SQL Editor of a dedicated Supabase research project.
-- No public Data API access: all reads/writes are via the Python backend.
BEGIN;
CREATE SCHEMA IF NOT EXISTS signova_private;
REVOKE ALL ON SCHEMA signova_private FROM PUBLIC, anon, authenticated;
CREATE TABLE IF NOT EXISTS signova_private.sv_participants (id TEXT PRIMARY KEY, created BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS signova_private.sv_responses (id TEXT NOT NULL REFERENCES signova_private.sv_participants(id), mode TEXT NOT NULL CHECK(mode IN ('Pilot','Actual')), payload TEXT NOT NULL, PRIMARY KEY(id,mode));
CREATE TABLE IF NOT EXISTS signova_private.sv_drafts (id TEXT NOT NULL REFERENCES signova_private.sv_participants(id), mode TEXT NOT NULL CHECK(mode IN ('Pilot','Actual')), idx INTEGER NOT NULL CHECK(idx BETWEEN 0 AND 64), payload TEXT NOT NULL, PRIMARY KEY(id,mode));
CREATE TABLE IF NOT EXISTS signova_private.sv_sessions (token TEXT PRIMARY KEY, username TEXT NOT NULL, expires BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS signova_private.sv_failures (bucket TEXT PRIMARY KEY, attempts INTEGER NOT NULL, expires BIGINT NOT NULL);
REVOKE ALL ON ALL TABLES IN SCHEMA signova_private FROM PUBLIC, anon, authenticated;
ALTER TABLE signova_private.sv_participants ENABLE ROW LEVEL SECURITY;
ALTER TABLE signova_private.sv_responses ENABLE ROW LEVEL SECURITY;
ALTER TABLE signova_private.sv_drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE signova_private.sv_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE signova_private.sv_failures ENABLE ROW LEVEL SECURITY;
COMMIT;
