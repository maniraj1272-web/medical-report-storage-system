-- Medical Report Storage System PostgreSQL Reference DDL (Generated from SQLAlchemy 2.0 metadata)

CREATE TABLE feature_flags (
	id VARCHAR(36) NOT NULL, 
	key VARCHAR(100) NOT NULL, 
	description VARCHAR(255) NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (key)
);

CREATE TABLE hospitals (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	registration_number VARCHAR(120) NOT NULL, 
	hfr_id VARCHAR(120), 
	city VARCHAR(120) NOT NULL, 
	state VARCHAR(120) NOT NULL, 
	address TEXT, 
	phone VARCHAR(32), 
	email VARCHAR(255), 
	departments JSON NOT NULL, 
	verification_status VARCHAR(40) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (registration_number)
);

CREATE INDEX ix_hospitals_name ON hospitals (name);

CREATE INDEX ix_hospitals_verification_status ON hospitals (verification_status);

CREATE TABLE integration_configs (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	mode VARCHAR(40) NOT NULL, 
	is_enabled BOOLEAN NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	config_public JSON NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE laboratory_tests (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(80) NOT NULL, 
	canonical_name VARCHAR(150) NOT NULL, 
	loinc_code VARCHAR(40), 
	standard_unit VARCHAR(40) NOT NULL, 
	category VARCHAR(80) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE INDEX ix_laboratory_tests_canonical_name ON laboratory_tests (canonical_name);

CREATE TABLE permissions (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(100) NOT NULL, 
	description VARCHAR(255) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE roles (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(50) NOT NULL, 
	description VARCHAR(255) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE users (
	id VARCHAR(36) NOT NULL, 
	email VARCHAR(255) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	full_name VARCHAR(200) NOT NULL, 
	phone VARCHAR(32), 
	role VARCHAR(14) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	is_verified BOOLEAN NOT NULL, 
	email_verified BOOLEAN NOT NULL, 
	phone_verified BOOLEAN NOT NULL, 
	mfa_enabled BOOLEAN NOT NULL, 
	mfa_secret_encrypted TEXT, 
	preferred_language VARCHAR(10) NOT NULL, 
	failed_login_attempts INTEGER NOT NULL, 
	locked_until TIMESTAMP WITH TIME ZONE, 
	last_login_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE INDEX ix_users_role ON users (role);

CREATE TABLE caregivers (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	relationship_notes VARCHAR(255), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE doctors (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	hospital_id VARCHAR(36), 
	registration_number VARCHAR(120) NOT NULL, 
	hpr_id VARCHAR(120), 
	specialization VARCHAR(150) NOT NULL, 
	qualifications VARCHAR(255), 
	experience_years INTEGER NOT NULL, 
	verification_status VARCHAR(40) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL, 
	UNIQUE (registration_number)
);

CREATE INDEX ix_doctors_hospital_id ON doctors (hospital_id);

CREATE INDEX ix_doctors_verification_status ON doctors (verification_status);

CREATE TABLE hospital_staff (
	id VARCHAR(36) NOT NULL, 
	hospital_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	staff_role VARCHAR(80) NOT NULL, 
	department VARCHAR(120), 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_hospital_user UNIQUE (hospital_id, user_id), 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_hospital_staff_hospital_id ON hospital_staff (hospital_id);

CREATE INDEX ix_hospital_staff_user_id ON hospital_staff (user_id);

CREATE TABLE laboratories (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	accreditation_number VARCHAR(120) NOT NULL, 
	city VARCHAR(120) NOT NULL, 
	state VARCHAR(120) NOT NULL, 
	phone VARCHAR(32), 
	email VARCHAR(255), 
	admin_user_id VARCHAR(36), 
	verification_status VARCHAR(40) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (accreditation_number), 
	FOREIGN KEY(admin_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_laboratories_name ON laboratories (name);

CREATE INDEX ix_laboratories_verification_status ON laboratories (verification_status);

CREATE TABLE login_history (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	email_attempted VARCHAR(255) NOT NULL, 
	success BOOLEAN NOT NULL, 
	failure_reason VARCHAR(255), 
	ip_address VARCHAR(64), 
	user_agent VARCHAR(500), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_login_history_created_at ON login_history (created_at);

CREATE INDEX ix_login_history_email_attempted ON login_history (email_attempted);

CREATE INDEX ix_login_history_user_id ON login_history (user_id);

CREATE TABLE notification_preferences (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	in_app_enabled BOOLEAN NOT NULL, 
	email_enabled BOOLEAN NOT NULL, 
	push_enabled BOOLEAN NOT NULL, 
	medication_reminders BOOLEAN NOT NULL, 
	appointment_reminders BOOLEAN NOT NULL, 
	consent_alerts BOOLEAN NOT NULL, 
	security_alerts BOOLEAN NOT NULL, 
	hide_sensitive_details BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE notifications (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	category VARCHAR(60) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	message TEXT NOT NULL, 
	is_read BOOLEAN NOT NULL, 
	action_url VARCHAR(255), 
	channel VARCHAR(30) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_notifications_created_at ON notifications (created_at);

CREATE INDEX ix_notifications_is_read ON notifications (is_read);

CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE TABLE one_time_action_tokens (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	purpose VARCHAR(40) NOT NULL, 
	token_hash VARCHAR(128) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	used_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_one_time_action_tokens_purpose ON one_time_action_tokens (purpose);

CREATE UNIQUE INDEX ix_one_time_action_tokens_token_hash ON one_time_action_tokens (token_hash);

CREATE INDEX ix_one_time_action_tokens_user_id ON one_time_action_tokens (user_id);

CREATE TABLE patients (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	medical_id VARCHAR(32) NOT NULL, 
	full_name VARCHAR(200) NOT NULL, 
	date_of_birth DATE, 
	gender VARCHAR(32), 
	blood_group VARCHAR(10), 
	blood_group_status VARCHAR(18) NOT NULL, 
	phone VARCHAR(32), 
	address TEXT, 
	city VARCHAR(120), 
	state VARCHAR(120), 
	emergency_contact_name VARCHAR(200), 
	emergency_contact_phone VARCHAR(32), 
	emergency_contact_relation VARCHAR(80), 
	family_history_notes TEXT, 
	is_minor BOOLEAN NOT NULL, 
	guardian_user_id VARCHAR(36), 
	emergency_share_settings JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(guardian_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX ix_patients_medical_id ON patients (medical_id);

CREATE TABLE pharmacists (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	license_number VARCHAR(120) NOT NULL, 
	pharmacy_name VARCHAR(200) NOT NULL, 
	verification_status VARCHAR(40) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	UNIQUE (license_number)
);

CREATE TABLE role_permissions (
	id VARCHAR(36) NOT NULL, 
	role_id VARCHAR(36) NOT NULL, 
	permission_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_role_permission UNIQUE (role_id, permission_id), 
	FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE CASCADE, 
	FOREIGN KEY(permission_id) REFERENCES permissions (id) ON DELETE CASCADE
);

CREATE TABLE support_requests (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	name VARCHAR(200) NOT NULL, 
	email VARCHAR(255) NOT NULL, 
	subject VARCHAR(255) NOT NULL, 
	message TEXT NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE user_sessions (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	refresh_token_hash VARCHAR(128) NOT NULL, 
	device_name VARCHAR(200) NOT NULL, 
	user_agent VARCHAR(500), 
	ip_address VARCHAR(64), 
	is_revoked BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	last_active_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_sessions_refresh_token_hash ON user_sessions (refresh_token_hash);

CREATE INDEX ix_user_sessions_user_id ON user_sessions (user_id);

CREATE TABLE ai_conversations (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	language VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_ai_conversations_patient_id ON ai_conversations (patient_id);

CREATE INDEX ix_ai_conversations_user_id ON ai_conversations (user_id);

CREATE TABLE ai_summaries (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	generated_for_user_id VARCHAR(36) NOT NULL, 
	summary_type VARCHAR(60) NOT NULL, 
	provider_used VARCHAR(60) NOT NULL, 
	content JSON NOT NULL, 
	verification_status VARCHAR(40) NOT NULL, 
	reviewed_by_doctor_id VARCHAR(36), 
	reviewed_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(generated_for_user_id) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(reviewed_by_doctor_id) REFERENCES doctors (id) ON DELETE SET NULL
);

CREATE INDEX ix_ai_summaries_created_at ON ai_summaries (created_at);

CREATE INDEX ix_ai_summaries_patient_id ON ai_summaries (patient_id);

CREATE TABLE appointments (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	doctor_id VARCHAR(36), 
	hospital_id VARCHAR(36), 
	doctor_name VARCHAR(200) NOT NULL, 
	hospital_name VARCHAR(255) NOT NULL, 
	department VARCHAR(120), 
	scheduled_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	reason VARCHAR(500), 
	patient_questions JSON NOT NULL, 
	symptoms_notes TEXT, 
	prep_document_ids JSON NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(doctor_id) REFERENCES doctors (id) ON DELETE SET NULL, 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL
);

CREATE INDEX ix_appointments_patient_id ON appointments (patient_id);

CREATE INDEX ix_appointments_scheduled_at ON appointments (scheduled_at);

CREATE TABLE audit_logs (
	id VARCHAR(36) NOT NULL, 
	actor_user_id VARCHAR(36), 
	actor_name VARCHAR(200), 
	actor_role VARCHAR(50), 
	patient_id VARCHAR(36), 
	action VARCHAR(120) NOT NULL, 
	resource_type VARCHAR(80) NOT NULL, 
	resource_id VARCHAR(36), 
	purpose VARCHAR(255), 
	auth_basis VARCHAR(80), 
	outcome VARCHAR(30) NOT NULL, 
	ip_address VARCHAR(64), 
	details JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE SET NULL
);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE INDEX ix_audit_logs_actor_user_id ON audit_logs (actor_user_id);

CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);

CREATE INDEX ix_audit_logs_patient_id ON audit_logs (patient_id);

CREATE INDEX ix_audit_patient_time ON audit_logs (patient_id, created_at);

CREATE TABLE conflict_records (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	conflict_type VARCHAR(80) NOT NULL, 
	severity VARCHAR(30) NOT NULL, 
	summary VARCHAR(500) NOT NULL, 
	details JSON NOT NULL, 
	source_document_ids JSON NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	reviewed_by_user_id VARCHAR(36), 
	reviewed_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(reviewed_by_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_conflict_records_conflict_type ON conflict_records (conflict_type);

CREATE INDEX ix_conflict_records_patient_id ON conflict_records (patient_id);

CREATE INDEX ix_conflict_records_status ON conflict_records (status);

CREATE TABLE consent_requests (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	requester_user_id VARCHAR(36) NOT NULL, 
	requester_name VARCHAR(200) NOT NULL, 
	requester_role VARCHAR(50) NOT NULL, 
	hospital_id VARCHAR(36), 
	purpose VARCHAR(300) NOT NULL, 
	requested_categories JSON NOT NULL, 
	requested_record_ids JSON NOT NULL, 
	requested_duration_hours INTEGER NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	decision_note VARCHAR(500), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	decided_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(requester_user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL
);

CREATE INDEX ix_consent_requests_patient_id ON consent_requests (patient_id);

CREATE INDEX ix_consent_requests_requester_user_id ON consent_requests (requester_user_id);

CREATE INDEX ix_consent_requests_status ON consent_requests (status);

CREATE TABLE emergency_access_logs (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	accessor_user_id VARCHAR(36), 
	access_type VARCHAR(40) NOT NULL, 
	justification TEXT, 
	ip_address VARCHAR(64), 
	user_agent VARCHAR(500), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(accessor_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_emergency_access_logs_created_at ON emergency_access_logs (created_at);

CREATE INDEX ix_emergency_access_logs_patient_id ON emergency_access_logs (patient_id);

CREATE TABLE emergency_access_tokens (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	token_hash VARCHAR(128) NOT NULL, 
	token_preview VARCHAR(16) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	revoked_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE
);

CREATE INDEX ix_emergency_access_tokens_is_active ON emergency_access_tokens (is_active);

CREATE INDEX ix_emergency_access_tokens_patient_id ON emergency_access_tokens (patient_id);

CREATE UNIQUE INDEX ix_emergency_access_tokens_token_hash ON emergency_access_tokens (token_hash);

CREATE TABLE encounters (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	hospital_id VARCHAR(36), 
	doctor_id VARCHAR(36), 
	hospital_name VARCHAR(255), 
	doctor_name VARCHAR(200), 
	encounter_type VARCHAR(60) NOT NULL, 
	chief_complaint VARCHAR(500), 
	notes TEXT, 
	started_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	ended_at TIMESTAMP WITH TIME ZONE, 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL, 
	FOREIGN KEY(doctor_id) REFERENCES doctors (id) ON DELETE SET NULL
);

CREATE INDEX ix_encounters_hospital_id ON encounters (hospital_id);

CREATE INDEX ix_encounters_patient_id ON encounters (patient_id);

CREATE INDEX ix_encounters_started_at ON encounters (started_at);

CREATE TABLE family_links (
	id VARCHAR(36) NOT NULL, 
	caregiver_user_id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	relation VARCHAR(60) NOT NULL, 
	delegated_permissions JSON NOT NULL, 
	is_guardian BOOLEAN NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	revoked_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_caregiver_patient UNIQUE (caregiver_user_id, patient_id), 
	FOREIGN KEY(caregiver_user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE
);

CREATE INDEX ix_family_links_caregiver_user_id ON family_links (caregiver_user_id);

CREATE INDEX ix_family_links_patient_id ON family_links (patient_id);

CREATE INDEX ix_family_links_status ON family_links (status);

CREATE TABLE patient_identifiers (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	system VARCHAR(80) NOT NULL, 
	value_encrypted TEXT NOT NULL, 
	value_masked VARCHAR(80) NOT NULL, 
	value_hash VARCHAR(128) NOT NULL, 
	is_verified BOOLEAN NOT NULL, 
	issuer VARCHAR(120) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE
);

CREATE INDEX ix_patient_ident_system_val ON patient_identifiers (system, value_hash);

CREATE INDEX ix_patient_identifiers_patient_id ON patient_identifiers (patient_id);

CREATE TABLE patient_observations (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	metric_name VARCHAR(100) NOT NULL, 
	value_numeric FLOAT NOT NULL, 
	unit VARCHAR(40) NOT NULL, 
	notes VARCHAR(255), 
	recorded_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	is_patient_entered BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE
);

CREATE INDEX ix_patient_observations_metric_name ON patient_observations (metric_name);

CREATE INDEX ix_patient_observations_patient_id ON patient_observations (patient_id);

CREATE INDEX ix_patient_observations_recorded_at ON patient_observations (recorded_at);

CREATE TABLE security_events (
	id VARCHAR(36) NOT NULL, 
	event_type VARCHAR(100) NOT NULL, 
	severity VARCHAR(30) NOT NULL, 
	user_id VARCHAR(36), 
	patient_id VARCHAR(36), 
	summary VARCHAR(500) NOT NULL, 
	ip_address VARCHAR(64), 
	resolved BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE SET NULL
);

CREATE INDEX ix_security_events_created_at ON security_events (created_at);

CREATE INDEX ix_security_events_event_type ON security_events (event_type);

CREATE INDEX ix_security_events_severity ON security_events (severity);

CREATE TABLE ai_messages (
	id VARCHAR(36) NOT NULL, 
	conversation_id VARCHAR(36) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	content TEXT NOT NULL, 
	citations JSON NOT NULL, 
	provider_used VARCHAR(60) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(conversation_id) REFERENCES ai_conversations (id) ON DELETE CASCADE
);

CREATE INDEX ix_ai_messages_conversation_id ON ai_messages (conversation_id);

CREATE TABLE consent_grants (
	id VARCHAR(36) NOT NULL, 
	consent_request_id VARCHAR(36), 
	patient_id VARCHAR(36) NOT NULL, 
	grantee_user_id VARCHAR(36) NOT NULL, 
	grantee_name VARCHAR(200) NOT NULL, 
	grantee_role VARCHAR(50) NOT NULL, 
	purpose VARCHAR(300) NOT NULL, 
	allowed_categories JSON NOT NULL, 
	allowed_record_ids JSON NOT NULL, 
	starts_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	revoked_at TIMESTAMP WITH TIME ZONE, 
	revocation_reason VARCHAR(300), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(consent_request_id) REFERENCES consent_requests (id) ON DELETE SET NULL, 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(grantee_user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_consent_active ON consent_grants (patient_id, grantee_user_id, status);

CREATE INDEX ix_consent_grants_expires_at ON consent_grants (expires_at);

CREATE INDEX ix_consent_grants_grantee_user_id ON consent_grants (grantee_user_id);

CREATE INDEX ix_consent_grants_patient_id ON consent_grants (patient_id);

CREATE INDEX ix_consent_grants_status ON consent_grants (status);

CREATE TABLE medical_records (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	encounter_id VARCHAR(36), 
	hospital_id VARCHAR(36), 
	author_user_id VARCHAR(36), 
	record_type VARCHAR(60) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	summary TEXT, 
	record_date TIMESTAMP WITH TIME ZONE NOT NULL, 
	provenance_source VARCHAR(120) NOT NULL, 
	verification_status VARCHAR(18) NOT NULL, 
	is_retained BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(encounter_id) REFERENCES encounters (id) ON DELETE SET NULL, 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL, 
	FOREIGN KEY(author_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_medical_records_hospital_id ON medical_records (hospital_id);

CREATE INDEX ix_medical_records_patient_id ON medical_records (patient_id);

CREATE INDEX ix_medical_records_record_date ON medical_records (record_date);

CREATE INDEX ix_medical_records_record_type ON medical_records (record_type);

CREATE TABLE medical_documents (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	medical_record_id VARCHAR(36), 
	hospital_id VARCHAR(36), 
	laboratory_id VARCHAR(36), 
	uploaded_by_user_id VARCHAR(36) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	category VARCHAR(60) NOT NULL, 
	hospital_name VARCHAR(255), 
	doctor_name VARCHAR(200), 
	document_date DATE, 
	original_filename VARCHAR(255) NOT NULL, 
	storage_key VARCHAR(512) NOT NULL, 
	mime_type VARCHAR(100) NOT NULL, 
	file_size_bytes INTEGER NOT NULL, 
	sha256_hash VARCHAR(64) NOT NULL, 
	version_number INTEGER NOT NULL, 
	is_duplicate BOOLEAN NOT NULL, 
	duplicate_of_id VARCHAR(36), 
	malware_scan_status VARCHAR(30) NOT NULL, 
	malware_scan_detail VARCHAR(255), 
	ocr_status VARCHAR(30) NOT NULL, 
	extracted_text TEXT, 
	extracted_data JSON NOT NULL, 
	extracted_summary TEXT, 
	prompt_injection_flagged BOOLEAN NOT NULL, 
	verification_status VARCHAR(18) NOT NULL, 
	tags JSON NOT NULL, 
	is_archived BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(medical_record_id) REFERENCES medical_records (id) ON DELETE SET NULL, 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL, 
	FOREIGN KEY(laboratory_id) REFERENCES laboratories (id) ON DELETE SET NULL, 
	FOREIGN KEY(uploaded_by_user_id) REFERENCES users (id) ON DELETE SET NULL, 
	UNIQUE (storage_key)
);

CREATE INDEX ix_meddoc_patient_cat ON medical_documents (patient_id, category);

CREATE INDEX ix_medical_documents_category ON medical_documents (category);

CREATE INDEX ix_medical_documents_document_date ON medical_documents (document_date);

CREATE INDEX ix_medical_documents_hospital_id ON medical_documents (hospital_id);

CREATE INDEX ix_medical_documents_laboratory_id ON medical_documents (laboratory_id);

CREATE INDEX ix_medical_documents_ocr_status ON medical_documents (ocr_status);

CREATE INDEX ix_medical_documents_patient_id ON medical_documents (patient_id);

CREATE INDEX ix_medical_documents_sha256_hash ON medical_documents (sha256_hash);

CREATE TABLE ai_source_references (
	id VARCHAR(36) NOT NULL, 
	ai_summary_id VARCHAR(36) NOT NULL, 
	document_id VARCHAR(36), 
	section_name VARCHAR(100) NOT NULL, 
	statement TEXT NOT NULL, 
	excerpt TEXT, 
	verification_status VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(ai_summary_id) REFERENCES ai_summaries (id) ON DELETE CASCADE, 
	FOREIGN KEY(document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_ai_source_references_ai_summary_id ON ai_source_references (ai_summary_id);

CREATE TABLE allergies (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	substance VARCHAR(200) NOT NULL, 
	reaction VARCHAR(255), 
	severity VARCHAR(30) NOT NULL, 
	source_document_id VARCHAR(36), 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_allergies_patient_id ON allergies (patient_id);

CREATE TABLE conditions (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	icd10_code VARCHAR(30), 
	status VARCHAR(40) NOT NULL, 
	onset_date DATE, 
	notes TEXT, 
	source_document_id VARCHAR(36), 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_conditions_patient_id ON conditions (patient_id);

CREATE TABLE document_versions (
	id VARCHAR(36) NOT NULL, 
	document_id VARCHAR(36) NOT NULL, 
	version_number INTEGER NOT NULL, 
	storage_key VARCHAR(512) NOT NULL, 
	sha256_hash VARCHAR(64) NOT NULL, 
	file_size_bytes INTEGER NOT NULL, 
	uploaded_by_user_id VARCHAR(36), 
	change_note VARCHAR(255), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES medical_documents (id) ON DELETE CASCADE, 
	FOREIGN KEY(uploaded_by_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_document_versions_document_id ON document_versions (document_id);

CREATE TABLE immunizations (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	vaccine_name VARCHAR(200) NOT NULL, 
	dose_number VARCHAR(40), 
	administered_date DATE NOT NULL, 
	facility_name VARCHAR(255), 
	lot_number VARCHAR(80), 
	source_document_id VARCHAR(36), 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_immunizations_patient_id ON immunizations (patient_id);

CREATE TABLE insurance_policies (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	provider_name VARCHAR(200) NOT NULL, 
	policy_number_masked VARCHAR(80) NOT NULL, 
	policy_type VARCHAR(80) NOT NULL, 
	sum_insured_inr FLOAT NOT NULL, 
	valid_until DATE, 
	document_id VARCHAR(36), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_insurance_policies_patient_id ON insurance_policies (patient_id);

CREATE TABLE laboratory_results (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	laboratory_id VARCHAR(36), 
	test_id VARCHAR(36), 
	source_document_id VARCHAR(36), 
	test_name VARCHAR(200) NOT NULL, 
	canonical_name VARCHAR(150) NOT NULL, 
	value_numeric FLOAT, 
	value_text VARCHAR(120), 
	unit VARCHAR(50), 
	normalized_value FLOAT, 
	normalized_unit VARCHAR(50), 
	reference_low FLOAT, 
	reference_high FLOAT, 
	reference_range_text VARCHAR(120), 
	source_hospital VARCHAR(255), 
	measured_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	is_patient_entered BOOLEAN NOT NULL, 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(laboratory_id) REFERENCES laboratories (id) ON DELETE SET NULL, 
	FOREIGN KEY(test_id) REFERENCES laboratory_tests (id) ON DELETE SET NULL, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_laboratory_results_canonical_name ON laboratory_results (canonical_name);

CREATE INDEX ix_laboratory_results_measured_at ON laboratory_results (measured_at);

CREATE INDEX ix_laboratory_results_patient_id ON laboratory_results (patient_id);

CREATE INDEX ix_labres_patient_metric_date ON laboratory_results (patient_id, canonical_name, measured_at);

CREATE TABLE medical_expenses (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	category VARCHAR(80) NOT NULL, 
	provider_name VARCHAR(200) NOT NULL, 
	description VARCHAR(300) NOT NULL, 
	amount_inr FLOAT NOT NULL, 
	expense_date DATE NOT NULL, 
	claim_status VARCHAR(40) NOT NULL, 
	document_id VARCHAR(36), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_medical_expenses_expense_date ON medical_expenses (expense_date);

CREATE INDEX ix_medical_expenses_patient_id ON medical_expenses (patient_id);

CREATE TABLE ocr_extraction_jobs (
	id VARCHAR(36) NOT NULL, 
	document_id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	ocr_engine_used VARCHAR(80) NOT NULL, 
	raw_text TEXT, 
	extracted_payload JSON NOT NULL, 
	uncertain_fields JSON NOT NULL, 
	confidence_score FLOAT NOT NULL, 
	reviewed_by_user_id VARCHAR(36), 
	reviewed_at TIMESTAMP WITH TIME ZONE, 
	error_message TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES medical_documents (id) ON DELETE CASCADE, 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(reviewed_by_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_ocr_extraction_jobs_document_id ON ocr_extraction_jobs (document_id);

CREATE INDEX ix_ocr_extraction_jobs_patient_id ON ocr_extraction_jobs (patient_id);

CREATE INDEX ix_ocr_extraction_jobs_status ON ocr_extraction_jobs (status);

CREATE TABLE prescriptions (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	doctor_id VARCHAR(36), 
	hospital_id VARCHAR(36), 
	doctor_name VARCHAR(200), 
	hospital_name VARCHAR(255), 
	prescribed_date DATE NOT NULL, 
	diagnosis_notes TEXT, 
	source_document_id VARCHAR(36), 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(doctor_id) REFERENCES doctors (id) ON DELETE SET NULL, 
	FOREIGN KEY(hospital_id) REFERENCES hospitals (id) ON DELETE SET NULL, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_prescriptions_patient_id ON prescriptions (patient_id);

CREATE TABLE procedures (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	performed_date DATE NOT NULL, 
	hospital_name VARCHAR(255), 
	surgeon_name VARCHAR(200), 
	outcome_notes TEXT, 
	source_document_id VARCHAR(36), 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_procedures_patient_id ON procedures (patient_id);

CREATE TABLE recovery_plans (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	source_document_id VARCHAR(36), 
	created_by_user_id VARCHAR(36), 
	hospital_name VARCHAR(255), 
	discharge_date DATE, 
	status VARCHAR(30) NOT NULL, 
	confirmed_by_user BOOLEAN NOT NULL, 
	clinician_approved BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL, 
	FOREIGN KEY(created_by_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_recovery_plans_patient_id ON recovery_plans (patient_id);

CREATE TABLE medication_items (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	prescription_id VARCHAR(36), 
	medicine_name VARCHAR(200) NOT NULL, 
	active_ingredient VARCHAR(200), 
	dosage VARCHAR(100), 
	frequency VARCHAR(100), 
	route VARCHAR(50) NOT NULL, 
	schedule_times JSON NOT NULL, 
	start_date DATE, 
	end_date DATE, 
	refill_date DATE, 
	status VARCHAR(40) NOT NULL, 
	patient_confirmed BOOLEAN NOT NULL, 
	hospital_name VARCHAR(255), 
	source_document_id VARCHAR(36), 
	verification_status VARCHAR(18) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(prescription_id) REFERENCES prescriptions (id) ON DELETE SET NULL, 
	FOREIGN KEY(source_document_id) REFERENCES medical_documents (id) ON DELETE SET NULL
);

CREATE INDEX ix_medication_items_active_ingredient ON medication_items (active_ingredient);

CREATE INDEX ix_medication_items_patient_id ON medication_items (patient_id);

CREATE TABLE recovery_tasks (
	id VARCHAR(36) NOT NULL, 
	plan_id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	task_type VARCHAR(50) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	instructions TEXT, 
	due_date DATE, 
	is_completed BOOLEAN NOT NULL, 
	completed_at TIMESTAMP WITH TIME ZONE, 
	origin VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(plan_id) REFERENCES recovery_plans (id) ON DELETE CASCADE, 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE
);

CREATE INDEX ix_recovery_tasks_patient_id ON recovery_tasks (patient_id);

CREATE INDEX ix_recovery_tasks_plan_id ON recovery_tasks (plan_id);

CREATE TABLE symptom_diary_entries (
	id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	plan_id VARCHAR(36), 
	symptom VARCHAR(200) NOT NULL, 
	severity INTEGER NOT NULL, 
	notes TEXT, 
	recorded_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE, 
	FOREIGN KEY(plan_id) REFERENCES recovery_plans (id) ON DELETE SET NULL
);

CREATE INDEX ix_symptom_diary_entries_patient_id ON symptom_diary_entries (patient_id);

CREATE TABLE medication_adherence_logs (
	id VARCHAR(36) NOT NULL, 
	medication_id VARCHAR(36) NOT NULL, 
	patient_id VARCHAR(36) NOT NULL, 
	scheduled_time VARCHAR(20) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	logged_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(medication_id) REFERENCES medication_items (id) ON DELETE CASCADE, 
	FOREIGN KEY(patient_id) REFERENCES patients (id) ON DELETE CASCADE
);

CREATE INDEX ix_medication_adherence_logs_medication_id ON medication_adherence_logs (medication_id);

CREATE INDEX ix_medication_adherence_logs_patient_id ON medication_adherence_logs (patient_id);
