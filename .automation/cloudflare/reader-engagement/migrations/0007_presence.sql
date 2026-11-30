-- Short-lived, daily domain-separated browser hashes only. No account, raw browser
-- identifier, IP, URL or per-article history. Presence is an activity-window estimate.
CREATE TABLE metrics_presence (
  visitor_hash TEXT PRIMARY KEY,
  seen_at INTEGER NOT NULL CHECK(seen_at>=0),
  expires_at INTEGER NOT NULL CHECK(expires_at>seen_at)
);
CREATE INDEX metrics_presence_expiry ON metrics_presence(expires_at);
