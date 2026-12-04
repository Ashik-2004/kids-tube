-- Kids.tube Cloudflare D1 Full Schema (mirrors migrations/0001_init.sql)
-- Privacy rule: NEVER store child name, child age, IP address, cookies, email, or PII.
-- Child profile preferences remain strictly in browser localStorage only.

CREATE TABLE IF NOT EXISTS video_reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  video_id TEXT NOT NULL,
  video_title TEXT NOT NULL DEFAULT '',
  channel_name TEXT NOT NULL DEFAULT '',
  reason TEXT NOT NULL CHECK (reason IN ('Not safe', 'Wrong age', 'Broken video', 'Other')),
  parent_note TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'reviewed', 'resolved', 'dismissed')),
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_video_reports_video_id ON video_reports (video_id);
CREATE INDEX IF NOT EXISTS idx_video_reports_status_created ON video_reports (status, created_at);

CREATE TABLE IF NOT EXISTS parent_feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  category TEXT NOT NULL DEFAULT 'Other',
  message TEXT NOT NULL,
  page_path TEXT NOT NULL DEFAULT '/',
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_parent_feedback_created ON parent_feedback (created_at);

CREATE TABLE IF NOT EXISTS video_status (
  video_id TEXT PRIMARY KEY,
  status TEXT NOT NULL DEFAULT 'ok' CHECK (status IN ('ok', 'reported_broken', 'unavailable', 'removed')),
  last_checked_at TEXT NOT NULL DEFAULT (datetime('now')),
  check_note TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_video_status_status ON video_status (status);
