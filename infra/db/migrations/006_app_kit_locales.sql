-- app_kit 0.2.1 (its 004_locales.sql): a language per account (NULL = follow the phone) and the email templates and
-- their revisions per language. The two template tables are rebuilt under a new name with their rows (every Admin
-- edit made before is English) and take the old name back, so nothing reads a second copy. Nothing else changes.
ALTER TABLE app_users ADD COLUMN locale VARCHAR(8) NULL;
CREATE TABLE auth_email_templates_v2 (
 template_key VARCHAR(64) NOT NULL,
 locale VARCHAR(8) NOT NULL,
 subject VARCHAR(200) NOT NULL,
 body TEXT NOT NULL,
 revision INT NOT NULL,
 updated_at BIGINT NOT NULL,
 PRIMARY KEY(template_key,locale)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
INSERT INTO auth_email_templates_v2(template_key,locale,subject,body,revision,updated_at)
 SELECT template_key,'en',subject,body,revision,updated_at FROM auth_email_templates;
DROP TABLE auth_email_templates;
ALTER TABLE auth_email_templates_v2 RENAME TO auth_email_templates;
CREATE TABLE auth_template_revisions_v2 (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 template_key VARCHAR(64) NOT NULL,
 locale VARCHAR(8) NOT NULL,
 revision INT NOT NULL,
 subject VARCHAR(200) NOT NULL,
 body TEXT NOT NULL,
 updated_at BIGINT NOT NULL,
 actor VARCHAR(120) NOT NULL,
 UNIQUE KEY template_locale_revision(template_key,locale,revision)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
INSERT INTO auth_template_revisions_v2(id,template_key,locale,revision,subject,body,updated_at,actor)
 SELECT id,template_key,'en',revision,subject,body,updated_at,actor FROM auth_template_revisions;
DROP TABLE auth_template_revisions;
ALTER TABLE auth_template_revisions_v2 RENAME TO auth_template_revisions;
