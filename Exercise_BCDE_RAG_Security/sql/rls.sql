-- Exercise C: Row-Level Security on rag.chunks.
-- Run as the ADMIN / table owner after schema.sql (setup_db.py does this). Idempotent.
--
-- Who may read a chunk is decided INSIDE PostgreSQL, in the same query that does the
-- vector search: rows the identity may not read are never returned to the application,
-- so they can never reach an LLM prompt.
--
--   identity   app.user_id, set per transaction by the trusted backend (search.py)
--   membership rag.user_groups   (user -> groups)
--   permission rag.document_acl  (document -> groups)
--   rule       a chunk is visible iff its document shares at least one group with the user

-- Documents the current identity may read. SECURITY DEFINER: runs with the owner's
-- rights, so the reader role can use the ACL without being able to SELECT the ACL,
-- user or group tables itself. search_path is pinned so it cannot be hijacked.
CREATE OR REPLACE FUNCTION rag.allowed_document_ids()
RETURNS SETOF text
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, rag
AS $$
    SELECT DISTINCT a.document_id
    FROM rag.document_acl a
    JOIN rag.user_groups ug ON ug.group_name = a.group_name
    -- missing or empty app.user_id -> NULL -> matches nobody (deny by default)
    WHERE ug.user_id = nullif(current_setting('app.user_id', true), '');
$$;
REVOKE ALL ON FUNCTION rag.allowed_document_ids() FROM PUBLIC;
-- setup_db.py grants EXECUTE on it to the reader role only.

ALTER TABLE rag.chunks ENABLE ROW LEVEL SECURITY;
-- FORCE also applies the policy to the table owner (superusers still bypass RLS,
-- which is why retrieval must never use the admin login).
ALTER TABLE rag.chunks FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS chunks_visible_to_user_groups ON rag.chunks;
CREATE POLICY chunks_visible_to_user_groups ON rag.chunks
    FOR SELECT
    USING (document_id IN (SELECT rag.allowed_document_ids()));
-- No INSERT/UPDATE/DELETE policy: with RLS enabled that means those are denied to
-- every non-bypassing role (and the reader has no such grants anyway).
