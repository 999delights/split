-- app_kit 0.1.1: a push token belongs to the session that registered it, so logout and device revoke remove it.
ALTER TABLE notification_devices ADD COLUMN session_family CHAR(36) NULL,
 ADD KEY notification_device_session(user_id,session_family),
 ADD KEY notification_device_device(user_id,device_id);
