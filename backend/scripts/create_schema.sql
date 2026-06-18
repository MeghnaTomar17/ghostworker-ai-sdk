-- Creates the database schema for Ghostworker (initial schema)
-- Run this in a Postgres database. Requires pgcrypto extension for gen_random_uuid().

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    email varchar(255),
    created_at timestamptz DEFAULT now() NOT NULL,
    updated_at timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (email)
);

CREATE TABLE IF NOT EXISTS workflows (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    status varchar(32) DEFAULT 'pending' NOT NULL,
    confidence_score numeric(5,2),
    automation_result_path text,
    summary jsonb,
    created_at timestamptz DEFAULT now() NOT NULL,
    updated_at timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_workflows_user_id_status ON workflows (user_id, status);

CREATE TABLE IF NOT EXISTS agent_activity (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    workflow_id uuid NOT NULL,
    agent_name varchar(64) NOT NULL,
    status varchar(32) NOT NULL,
    duration_ms integer,
    input_summary text,
    output_summary text,
    error text,
    created_at timestamptz DEFAULT now() NOT NULL,
    updated_at timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_agent_activity_workflow_id_created_at ON agent_activity (workflow_id, created_at);

CREATE TABLE IF NOT EXISTS uploaded_documents (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    workflow_id uuid NOT NULL,
    doc_type varchar(64) NOT NULL,
    file_path text NOT NULL,
    mime_type varchar(128) NOT NULL,
    extraction_status varchar(32) DEFAULT 'pending' NOT NULL,
    created_at timestamptz DEFAULT now() NOT NULL,
    updated_at timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE,
    CONSTRAINT uq_uploaded_documents_workflow_doc_type UNIQUE (workflow_id, doc_type)
);
CREATE INDEX IF NOT EXISTS ix_uploaded_documents_workflow_id ON uploaded_documents (workflow_id);

CREATE TABLE IF NOT EXISTS validation_results (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    workflow_id uuid NOT NULL,
    errors jsonb DEFAULT '[]'::jsonb NOT NULL,
    mismatch_flags jsonb DEFAULT '{}'::jsonb NOT NULL,
    confidence numeric(5,2),
    created_at timestamptz DEFAULT now() NOT NULL,
    updated_at timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS workflow_logs (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    workflow_id uuid NOT NULL,
    level varchar(16) DEFAULT 'info' NOT NULL,
    message text NOT NULL,
    metadata jsonb,
    created_at timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_workflow_logs_workflow_id_created_at ON workflow_logs (workflow_id, created_at);

CREATE TABLE IF NOT EXISTS extracted_fields (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    document_id uuid NOT NULL,
    workflow_id uuid NOT NULL,
    fields jsonb DEFAULT '{}'::jsonb NOT NULL,
    raw_text text,
    confidence numeric(5,2),
    created_at timestamptz DEFAULT now() NOT NULL,
    updated_at timestamptz DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (document_id) REFERENCES uploaded_documents(id) ON DELETE CASCADE,
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);
