-- Esquema v3.9 del CIUMB reducido a lo que el modo directo lee, más algunas columnas sensibles que NO debe leer.
-- Copia para pruebas y demostración (SQLite y MariaDB). El original es docs/db/sql/ciumb_schema_v3.9.sql del backend.
CREATE TABLE `user` (id INTEGER PRIMARY KEY, full_name VARCHAR(200), institutional_email VARCHAR(150), password_hash VARCHAR(255), id_number VARCHAR(30), actor VARCHAR(50) NOT NULL, deleted_at DATETIME);
CREATE TABLE sector (id INTEGER PRIMARY KEY, name VARCHAR(150) NOT NULL);
CREATE TABLE company (id INTEGER PRIMARY KEY, nit VARCHAR(20), name VARCHAR(200), email VARCHAR(150), phone VARCHAR(30), legal_representative VARCHAR(200), city VARCHAR(100) NOT NULL, id_sector INTEGER, size VARCHAR(20) NOT NULL, type VARCHAR(20) NOT NULL, deleted_at DATETIME);
CREATE TABLE macroproject (id INTEGER PRIMARY KEY, project_type VARCHAR(60) NOT NULL, title VARCHAR(400), start_date DATE NOT NULL, funding_type VARCHAR(20) NOT NULL, funding_source VARCHAR(20) NOT NULL, project_value DECIMAL(18,2), deleted_at DATETIME);
CREATE TABLE macroproject_company (id INTEGER PRIMARY KEY, id_macroproject INTEGER NOT NULL, id_company INTEGER NOT NULL);
CREATE TABLE academic_program (id INTEGER PRIMARY KEY, name VARCHAR(200) NOT NULL, level VARCHAR(30) NOT NULL, deleted_at DATETIME);
CREATE TABLE project (id INTEGER PRIMARY KEY, id_macroproject INTEGER, project_kind VARCHAR(30) NOT NULL, id_academic_program INTEGER, title VARCHAR(400), course_year SMALLINT NOT NULL, cohort VARCHAR(50) NOT NULL, modality VARCHAR(20), status VARCHAR(20) NOT NULL, deleted_at DATETIME);
CREATE TABLE project_user (id INTEGER PRIMARY KEY, id_project INTEGER NOT NULL, id_user INTEGER NOT NULL);
CREATE TABLE project_internship_company (id INTEGER PRIMARY KEY, id_project INTEGER NOT NULL, id_company INTEGER NOT NULL, external_tutor_name VARCHAR(200), external_tutor_email VARCHAR(150), deleted_at DATETIME);
CREATE TABLE agreement (id INTEGER PRIMARY KEY, id_company INTEGER NOT NULL, campus VARCHAR(20), practices_contact_name VARCHAR(200), signing_date DATE NOT NULL, end_date DATE NOT NULL, auto_renewal SMALLINT NOT NULL, agreement_type VARCHAR(50) NOT NULL, status VARCHAR(20) NOT NULL, deleted_at DATETIME);
CREATE TABLE agreement_academic_program (id INTEGER PRIMARY KEY, id_agreement INTEGER NOT NULL, id_academic_program INTEGER NOT NULL);
CREATE TABLE research_group (id INTEGER PRIMARY KEY, name VARCHAR(200) NOT NULL, deleted_at DATETIME);
CREATE TABLE consultancy (id INTEGER PRIMARY KEY, id_company INTEGER NOT NULL, id_research_group INTEGER NOT NULL, title VARCHAR(400), signatory_email VARCHAR(150), start_date DATE NOT NULL, end_date DATE NOT NULL, status VARCHAR(20) NOT NULL, quality_validated SMALLINT NOT NULL, deleted_at DATETIME);
CREATE TABLE consultancy_user (id INTEGER PRIMARY KEY, id_consultancy INTEGER NOT NULL, id_user INTEGER NOT NULL);
