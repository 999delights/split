-- app_kit 0.1.0: notification tables (list, per-kind/per-object settings, phones). Additive.
CREATE TABLE notifications (
 id CHAR(36) NOT NULL PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 kind VARCHAR(64) NOT NULL,
 scope VARCHAR(64) NOT NULL DEFAULT '',
 title VARCHAR(120) NOT NULL,
 subject VARCHAR(160) NULL,
 body VARCHAR(500) NOT NULL,
 payload_json TEXT NULL,
 dedupe_key VARCHAR(190) NOT NULL,
 created_at BIGINT NOT NULL,
 read_at BIGINT NULL,
 hidden_at BIGINT NULL,
 UNIQUE KEY notification_once(user_id,dedupe_key),
 KEY notification_user(user_id,created_at),
 CONSTRAINT fk_notifications_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE notification_settings (
 user_id CHAR(36) NOT NULL,
 kind VARCHAR(64) NOT NULL,
 scope VARCHAR(64) NOT NULL DEFAULT '',
 push_on BOOLEAN NOT NULL,
 email_on BOOLEAN NOT NULL DEFAULT FALSE,
 updated_at BIGINT NOT NULL,
 PRIMARY KEY(user_id,kind,scope),
 CONSTRAINT fk_notification_settings_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE notification_devices (
 token_hash CHAR(64) NOT NULL PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 platform VARCHAR(16) NOT NULL,
 locale VARCHAR(8) NOT NULL DEFAULT 'en',
 token TEXT NOT NULL,
 device_id CHAR(36) NULL,
 created_at BIGINT NOT NULL,
 updated_at BIGINT NOT NULL,
 KEY notification_device_user(user_id),
 CONSTRAINT fk_notification_devices_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
