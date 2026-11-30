-- app_kit 0.2.1 (docs/ADOPTION.md, Split): an account deletion waits 7 days (epoch seconds) before the purge removes
-- it. Additive: every existing account gets NULL (no deletion pending).
ALTER TABLE app_users ADD COLUMN deletion_requested_at BIGINT NULL, ADD KEY app_user_deletion(deletion_requested_at);
