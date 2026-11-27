-- Exercise B schema: documents, ACL, identities, and vector chunks.
-- Run as the ADMIN / database owner (setup_db.py does this). Idempotent.
-- Row-Level Security is added separately in sql/rls.sql (Exercise C).

CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS rag;
REVOKE ALL ON SCHEMA rag FROM PUBLIC;

-- One row per source document (from data/manifest.csv).
CREATE TABLE IF NOT EXISTS rag.documents (
    document_id      text PRIMARY KEY,                 -- APP-001 ... OVR-005
    title            text NOT NULL,                    -- "Deployments"
    source_url       text NOT NULL,                    -- https://kubernetes.io/docs/...
    file_path        text NOT NULL,                    -- content/en/docs/concepts/... (path in kubernetes/website)
    access_category  text NOT NULL
        CHECK (access_category IN ('application', 'platform', 'security', 'shared')),
    content_sha256   text NOT NULL,                    -- hash of the raw file, to detect changes
    chunk_strategy   text NOT NULL,                    -- e.g. structure_recursive(1000/100)
    ingested_at      timestamptz NOT NULL DEFAULT now()
);

-- Which groups may read a document. Kept separate from chunks so access can be
-- changed without re-embedding or re-ingesting.
CREATE TABLE IF NOT EXISTS rag.document_acl (
    document_id  text NOT NULL REFERENCES rag.documents(document_id) ON DELETE CASCADE,
    group_name   text NOT NULL,
    PRIMARY KEY (document_id, group_name)
);

-- Demo identities and group membership (Exercise C).
CREATE TABLE IF NOT EXISTS rag.users (
    user_id       text PRIMARY KEY,
    display_name  text NOT NULL
);
CREATE TABLE IF NOT EXISTS rag.user_groups (
    user_id     text NOT NULL REFERENCES rag.users(user_id) ON DELETE CASCADE,
    group_name  text NOT NULL,
    PRIMARY KEY (user_id, group_name)
);

-- One row per chunk. title / source_url / access_category are copied from
-- documents so a retrieval result is attributable from this table alone: the
-- reader role is granted SELECT on rag.chunks only.
CREATE TABLE IF NOT EXISTS rag.chunks (
    chunk_id         bigserial PRIMARY KEY,
    document_id      text NOT NULL REFERENCES rag.documents(document_id) ON DELETE CASCADE,
    chunk_no         integer NOT NULL,                 -- sequence within the document, from 0
    title            text NOT NULL,
    source_url       text NOT NULL,
    access_category  text NOT NULL,
    heading_path     text NOT NULL,                    -- "Deployments > Creating a Deployment"
    chunk_text       text NOT NULL,
    char_count       integer GENERATED ALWAYS AS (length(chunk_text)) STORED,
    embedding        vector(384) NOT NULL,             -- BAAI/bge-small-en-v1.5
    UNIQUE (document_id, chunk_no)
);
CREATE INDEX IF NOT EXISTS chunks_document_id_idx ON rag.chunks(document_id);
-- No ANN (HNSW/IVFFlat) index on purpose: ~950 rows are scanned exactly in a few ms,
-- and an approximate index combined with RLS filtering can return fewer than k rows.
