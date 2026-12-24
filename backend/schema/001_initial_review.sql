-- REVIEW ONLY. Empty dedicated PostgreSQL database; not an upgrade script.
-- Apply manually once ONLY after schema approval. No application runs this file.
BEGIN;
CREATE TABLE users (
	id SERIAL NOT NULL, 
	email VARCHAR(254), 
	password TEXT, 
	external_issuer VARCHAR(512), 
	external_subject VARCHAR(255), 
	PRIMARY KEY (id), 
	CONSTRAINT uq_users_external_identity UNIQUE (external_issuer, external_subject), 
	CONSTRAINT ck_users_identity_mode CHECK ((external_issuer IS NULL AND external_subject IS NULL AND email IS NOT NULL AND password IS NOT NULL) OR (external_issuer IS NOT NULL AND external_subject IS NOT NULL AND password IS NULL)), 
	UNIQUE (email)
);

CREATE TABLE items (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	kind VARCHAR(20) NOT NULL, 
	payload JSONB NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_items_user_id ON items (user_id);

CREATE TABLE career_entries (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	type VARCHAR(30) NOT NULL, 
	archived_at TIMESTAMP WITHOUT TIME ZONE, 
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_career_entries_user_id ON career_entries (user_id);

CREATE TABLE career_profiles (
	user_id INTEGER NOT NULL, 
	first_name TEXT NOT NULL, 
	last_name TEXT NOT NULL, 
	middle_name TEXT, 
	headline TEXT, 
	summary TEXT, 
	email TEXT, 
	phone TEXT, 
	country TEXT, 
	region TEXT, 
	city TEXT, 
	postal_code TEXT, 
	address TEXT, 
	website TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE skill_groups (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	name TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id, name), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_skill_groups_user_id ON skill_groups (user_id);

CREATE TABLE experiences (
	entry_id INTEGER NOT NULL, 
	description TEXT, 
	start_date TEXT NOT NULL, 
	end_date TEXT, 
	is_current BOOLEAN, 
	job_title TEXT NOT NULL, 
	company_name TEXT NOT NULL, 
	employment_type TEXT, 
	workplace_type TEXT, 
	city TEXT, 
	country TEXT, 
	company_url TEXT, 
	company_description TEXT, 
	responsibilities JSONB, 
	achievements JSONB, 
	PRIMARY KEY (entry_id), 
	FOREIGN KEY(entry_id) REFERENCES career_entries (id) ON DELETE CASCADE
);

CREATE TABLE educations (
	entry_id INTEGER NOT NULL, 
	description TEXT, 
	start_date TEXT, 
	end_date TEXT, 
	is_current BOOLEAN, 
	institution_name TEXT NOT NULL, 
	degree TEXT NOT NULL, 
	field_of_study TEXT, 
	education_level TEXT, 
	location TEXT, 
	grade TEXT, 
	grading_scale TEXT, 
	institution_url TEXT, 
	achievements JSONB, 
	PRIMARY KEY (entry_id), 
	FOREIGN KEY(entry_id) REFERENCES career_entries (id) ON DELETE CASCADE
);

CREATE TABLE projects (
	entry_id INTEGER NOT NULL, 
	description TEXT, 
	start_date TEXT, 
	end_date TEXT, 
	is_current BOOLEAN, 
	name TEXT NOT NULL, 
	role TEXT, 
	project_type TEXT, 
	status TEXT, 
	short_description TEXT, 
	responsibilities JSONB, 
	achievements JSONB, 
	repository_url TEXT, 
	live_url TEXT, 
	PRIMARY KEY (entry_id), 
	FOREIGN KEY(entry_id) REFERENCES career_entries (id) ON DELETE CASCADE
);

CREATE TABLE certifications (
	entry_id INTEGER NOT NULL, 
	description TEXT, 
	name TEXT NOT NULL, 
	issuer TEXT NOT NULL, 
	issue_date TEXT, 
	expiration_date TEXT, 
	does_not_expire BOOLEAN, 
	credential_id TEXT, 
	credential_url TEXT, 
	issuer_url TEXT, 
	PRIMARY KEY (entry_id), 
	FOREIGN KEY(entry_id) REFERENCES career_entries (id) ON DELETE CASCADE
);

CREATE TABLE languages (
	entry_id INTEGER NOT NULL, 
	description TEXT, 
	name TEXT NOT NULL, 
	proficiency TEXT NOT NULL, 
	PRIMARY KEY (entry_id), 
	FOREIGN KEY(entry_id) REFERENCES career_entries (id) ON DELETE CASCADE
);

CREATE TABLE profile_links (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	label TEXT NOT NULL, 
	url TEXT NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES career_profiles (user_id) ON DELETE CASCADE
);

CREATE TABLE skills (
	id SERIAL NOT NULL, 
	group_id INTEGER NOT NULL, 
	name TEXT NOT NULL, 
	proficiency TEXT, 
	first_used TEXT, 
	last_used TEXT, 
	description TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (group_id, name), 
	FOREIGN KEY(group_id) REFERENCES skill_groups (id)
);

CREATE INDEX ix_skills_group_id ON skills (group_id);

CREATE TABLE legacy_entry_links (
	block_id INTEGER NOT NULL, 
	original_payload TEXT, 
	user_id INTEGER NOT NULL, 
	resource VARCHAR(30) NOT NULL, 
	resource_id INTEGER NOT NULL, 
	PRIMARY KEY (block_id), 
	UNIQUE (user_id, resource, resource_id), 
	FOREIGN KEY(block_id) REFERENCES items (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE career_entry_skills (
	entry_id INTEGER NOT NULL, 
	skill_id INTEGER NOT NULL, 
	PRIMARY KEY (entry_id, skill_id), 
	FOREIGN KEY(entry_id) REFERENCES career_entries (id) ON DELETE CASCADE, 
	FOREIGN KEY(skill_id) REFERENCES skills (id) ON DELETE CASCADE
);
COMMIT;
