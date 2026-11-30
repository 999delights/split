-- app_kit 0.1.0: identity tables for a new app (MySQL 8, utf8mb4). Additive, run through the checksum runner.
CREATE TABLE app_users (
 id CHAR(36) NOT NULL PRIMARY KEY,
 email VARCHAR(320) NULL,
 display_name VARCHAR(120) NOT NULL,
 status VARCHAR(24) NOT NULL DEFAULT 'active',
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 last_login_at DATETIME NULL,
 last_login_provider VARCHAR(24) NULL,
 deletion_requested_at BIGINT NULL,
 KEY app_user_deletion(deletion_requested_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_identities (
 id CHAR(36) NOT NULL PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 provider VARCHAR(32) COLLATE utf8mb4_bin NOT NULL,
 subject VARCHAR(255) COLLATE utf8mb4_bin NOT NULL,
 email VARCHAR(320) NULL,
 email_verified BOOLEAN NULL,
 created_at DATETIME NULL,
 last_login_at DATETIME NULL,
 UNIQUE KEY identity_provider_subject(provider,subject),
 KEY identity_user(user_id),
 CONSTRAINT fk_auth_identities_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_email_addresses (
 user_id CHAR(36) NOT NULL,
 email VARCHAR(254) NOT NULL,
 verified_at BIGINT NULL,
 confirmed_at BIGINT NULL,
 verification_source VARCHAR(24) NOT NULL,
 PRIMARY KEY(user_id,email),
 UNIQUE KEY auth_email_unique(email),
 CONSTRAINT fk_auth_email_addresses_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_passwords (
 user_id CHAR(36) NOT NULL PRIMARY KEY,
 password_hash VARCHAR(255) NOT NULL,
 changed_at BIGINT NOT NULL,
 CONSTRAINT fk_auth_passwords_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_actions (
 token_hash CHAR(64) NOT NULL PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 email VARCHAR(254) NOT NULL,
 purpose VARCHAR(24) NOT NULL,
 expires_at BIGINT NOT NULL,
 consumed_at BIGINT NULL,
 pending_password_hash VARCHAR(255) NULL,
 KEY action_user(user_id,purpose),
 CONSTRAINT fk_auth_actions_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE user_devices (
 id CHAR(36) NOT NULL PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 installation_id CHAR(36) NOT NULL,
 platform VARCHAR(32) NOT NULL,
 name VARCHAR(120) NULL,
 model VARCHAR(120) NULL,
 app_version VARCHAR(40) NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 last_seen_at DATETIME NULL,
 revoked_at DATETIME NULL,
 UNIQUE KEY device_owner(id,user_id),
 UNIQUE KEY user_installation(user_id,installation_id),
 CONSTRAINT fk_user_devices_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_sessions (
 id CHAR(36) NOT NULL PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 token_hash CHAR(64) NOT NULL,
 family_id CHAR(36) NOT NULL,
 device_label VARCHAR(120) NOT NULL,
 provider VARCHAR(24) NOT NULL,
 device_id CHAR(36) NULL,
 expires_at BIGINT NOT NULL,
 created_at BIGINT NOT NULL,
 consumed_at BIGINT NULL,
 revoked_at BIGINT NULL,
 UNIQUE KEY session_token(token_hash),
 KEY session_family(family_id),
 KEY session_user(user_id),
 CONSTRAINT fk_auth_sessions_user FOREIGN KEY(user_id) REFERENCES app_users(id),
 CONSTRAINT auth_session_device FOREIGN KEY(device_id,user_id) REFERENCES user_devices(id,user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_challenges (
 nonce_hash CHAR(64) NOT NULL PRIMARY KEY,
 expires_at BIGINT NOT NULL,
 consumed_at BIGINT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_rate_buckets (
 bucket CHAR(64) NOT NULL PRIMARY KEY,
 attempts INT NOT NULL,
 expires_at BIGINT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_email_outbox (
 id CHAR(36) NOT NULL PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 recipient VARCHAR(254) NOT NULL,
 template VARCHAR(64) NOT NULL,
 payload_encrypted TEXT NOT NULL,
 dedupe_key VARCHAR(191) NOT NULL,
 status VARCHAR(24) NOT NULL,
 attempts INT NOT NULL,
 next_attempt_at BIGINT NOT NULL,
 created_at BIGINT NOT NULL,
 lease_until BIGINT NULL,
 sent_at BIGINT NULL,
 error_code VARCHAR(64) NULL,
 UNIQUE KEY email_dedupe(dedupe_key),
 KEY email_ready(status,next_attempt_at),
 KEY email_user(user_id),
 CONSTRAINT fk_auth_email_outbox_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_security_events (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 event_type VARCHAR(64) NOT NULL,
 provider VARCHAR(24) NULL,
 created_at BIGINT NOT NULL,
 KEY security_user(user_id,created_at),
 CONSTRAINT fk_auth_security_events_user FOREIGN KEY(user_id) REFERENCES app_users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_email_templates (
 template_key VARCHAR(64) NOT NULL PRIMARY KEY,
 subject VARCHAR(200) NOT NULL,
 body TEXT NOT NULL,
 revision INT NOT NULL,
 updated_at BIGINT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE auth_template_revisions (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 template_key VARCHAR(64) NOT NULL,
 revision INT NOT NULL,
 subject VARCHAR(200) NOT NULL,
 body TEXT NOT NULL,
 updated_at BIGINT NOT NULL,
 actor VARCHAR(120) NOT NULL,
 UNIQUE KEY template_revision(template_key,revision)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
