"""Exercise E: negative tests and live revocation, with evidence.

Every READ below uses the restricted reader role with app.user_id set — the same
path as search.py — so PostgreSQL Row-Level Security decides what comes back.
Only the membership change (revoke / restore) uses the admin login, playing the
role of an identity administrator. Nothing is re-embedded or re-ingested.

  E1  authorized user retrieves a restricted document     meena -> SEC-001
  E2  unauthorized user cannot retrieve the same document  priya -> no SEC-001
  E3  unknown identity cannot read protected chunks        'mallory', '' -> 0 rows
  E4  revoking membership removes access immediately      divya - SECURITY_ENG
  E5  restoring membership brings access back             divya + SECURITY_ENG
  E6  the reader role cannot read or change the ACL itself

The revoked membership is always restored in a finally block.
Output is printed and saved to evidence/exercise_e_security_tests.txt.

Run:  python test_security.py
"""
from datetime import datetime, timezone

from db import EMBED_MODEL, ROOT, connect, embed_query
from search import search_by_vector

DOC = 'SEC-001'                 # Role Based Access Control Good Practices (SECURITY_ENG only)
QUESTION = 'What are recommended Kubernetes RBAC practices?'
REVOKE_USER, REVOKE_GROUP = 'divya', 'SECURITY_ENG'
OUT = ROOT / 'evidence' / 'exercise_e_security_tests.txt'

lines, failures = [], []


def log(text=''):
    print(text, flush=True)
    lines.append(text)


def check(label, ok, detail):
    log(f"{'PASS' if ok else 'FAIL'}  {label}\n      {detail}")
    if not ok:
        failures.append(label)


def doc_chunks(user, doc=DOC):
    """Chunk IDs of `doc` visible to `user` through RLS (reader role)."""
    with connect() as conn, conn.transaction():
        conn.execute("SELECT set_config('app.user_id', %s, true)", (user,))
        return [r[0] for r in conn.execute(
            'SELECT chunk_id FROM rag.chunks WHERE document_id = %s ORDER BY chunk_id', (doc,))]


def total_visible(user):
    with connect() as conn, conn.transaction():
        conn.execute("SELECT set_config('app.user_id', %s, true)", (user,))
        return conn.execute('SELECT count(*) FROM rag.chunks').fetchone()[0]


def describe(results):
    return ', '.join(f"{r['document_id']}#{r['chunk_no']}({r['cosine_distance']:.3f})" for r in results) or 'no results'


def storage_fingerprint():
    """Admin view of the stored data for DOC: proves nothing was re-ingested."""
    with connect(admin=True) as conn:
        return conn.execute("""
            SELECT (SELECT count(*) FROM rag.chunks),
                   (SELECT min(chunk_id) || '-' || max(chunk_id) FROM rag.chunks WHERE document_id = %(d)s),
                   (SELECT md5(string_agg(embedding::text, '' ORDER BY chunk_id)) FROM rag.chunks WHERE document_id = %(d)s),
                   (SELECT ingested_at::text FROM rag.documents WHERE document_id = %(d)s)""",
            {'d': DOC}).fetchone()


def set_membership(present):
    with connect(admin=True) as conn:
        if present:
            conn.execute('INSERT INTO rag.user_groups(user_id, group_name) VALUES (%s, %s) '
                         'ON CONFLICT DO NOTHING', (REVOKE_USER, REVOKE_GROUP))
        else:
            conn.execute('DELETE FROM rag.user_groups WHERE user_id = %s AND group_name = %s',
                         (REVOKE_USER, REVOKE_GROUP))
        return [r[0] for r in conn.execute(
            'SELECT group_name FROM rag.user_groups WHERE user_id = %s ORDER BY 1', (REVOKE_USER,))]


def main():
    log(f"Exercise E security tests · {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S UTC}")
    log(f'Restricted document: {DOC} (permitted group SECURITY_ENG) · question: "{QUESTION}"')
    log(f'Reads: reader role + RLS · embedding model {EMBED_MODEL}\n')
    vector = embed_query(QUESTION)

    log('--- E1 authorized user retrieves a restricted document')
    res = search_by_vector(vector, 'meena', 5)
    chunks = doc_chunks('meena')
    check('Meena (SECURITY_ENG) retrieves SEC-001',
          bool(res) and res[0]['document_id'] == DOC and len(chunks) > 0,
          f'top-5: {describe(res)} | SEC-001 chunks visible: {len(chunks)}')

    log('\n--- E2 unauthorized user cannot retrieve that same document')
    res = search_by_vector(vector, 'priya', 5)
    chunks = doc_chunks('priya')
    check('Priya (APP_ENG) cannot retrieve SEC-001',
          all(r['document_id'] != DOC for r in res) and not chunks,
          f'top-5: {describe(res)} | SEC-001 chunks visible: {len(chunks)}')
    res = search_by_vector(vector, 'arjun', 5)
    check('Arjun (PLATFORM_ENG) cannot retrieve SEC-001',
          all(r['document_id'] != DOC for r in res) and not doc_chunks('arjun'),
          f'top-5: {describe(res)}')

    log('\n--- E3 unknown identity cannot read protected chunks')
    for who in ('mallory', ''):
        res = search_by_vector(vector, who, 5)
        n = total_visible(who)
        check(f"Identity {who!r} ({'not in rag.users' if who else 'no app.user_id set'}) sees nothing",
              not res and n == 0, f'search results: {len(res)} | chunks visible in whole table: {n}')

    log('\n--- E4 revoking group membership removes access immediately')
    before_fp = storage_fingerprint()
    before = doc_chunks(REVOKE_USER)
    res = search_by_vector(vector, REVOKE_USER, 5)
    check('Before revocation: Divya retrieves SEC-001', res and res[0]['document_id'] == DOC and before,
          f'top-5: {describe(res)} | SEC-001 chunks visible: {len(before)}')
    try:
        groups = set_membership(False)
        log(f'      ADMIN: DELETE {REVOKE_USER} from {REVOKE_GROUP} -> groups now {groups}')
        res = search_by_vector(vector, REVOKE_USER, 5)
        after = doc_chunks(REVOKE_USER)
        check('After revocation: Divya cannot retrieve SEC-001 (next query, no re-ingest)',
              all(r['document_id'] != DOC for r in res) and not after,
              f'top-5: {describe(res)} | SEC-001 chunks visible: {len(after)}')
        app = doc_chunks(REVOKE_USER, 'APP-001')
        check('After revocation: Divya still reads APP-001 (only SECURITY_ENG was removed)', len(app) > 0,
              f'APP-001 chunks visible: {len(app)}')
        mid_fp = storage_fingerprint()
        check('Stored chunks and embeddings untouched by revocation', mid_fp == before_fp,
              f'total chunks, SEC-001 chunk_id range, md5(embeddings), ingested_at = {mid_fp}')
    finally:
        log('\n--- E5 restoring membership brings access back')
        groups = set_membership(True)
        log(f'      ADMIN: INSERT {REVOKE_USER} into {REVOKE_GROUP} -> groups now {groups}')
    res = search_by_vector(vector, REVOKE_USER, 5)
    restored = doc_chunks(REVOKE_USER)
    check('After restore: Divya retrieves SEC-001 again, same chunks as before',
          res and res[0]['document_id'] == DOC and restored == before,
          f'top-5: {describe(res)} | SEC-001 chunks visible: {len(restored)} (identical IDs: {restored == before})')
    check('Stored data still identical after revoke + restore', storage_fingerprint() == before_fp,
          'no re-embedding or re-ingestion happened at any point')

    log('\n--- E6 the reader role cannot read or change permissions itself')
    attempts = [
        ('read rag.document_acl', 'SELECT * FROM rag.document_acl LIMIT 1'),
        ('read rag.user_groups', 'SELECT * FROM rag.user_groups LIMIT 1'),
        ('add itself to SECURITY_ENG', "INSERT INTO rag.user_groups VALUES ('priya', 'SECURITY_ENG')"),
        ('relabel a chunk', "UPDATE rag.chunks SET document_id = 'OVR-001' WHERE document_id = 'SEC-001'"),
        ('turn RLS off', 'ALTER TABLE rag.chunks DISABLE ROW LEVEL SECURITY'),
    ]
    with connect() as conn:
        for label, statement in attempts:
            try:
                with conn.transaction():
                    conn.execute(statement)
                check(f'Reader cannot {label}', False, 'statement SUCCEEDED (unexpected)')
            except Exception as exc:
                check(f'Reader cannot {label}', True, f'denied: {type(exc).__name__}: {str(exc).splitlines()[0]}')

    log('\n' + ('ALL SECURITY TESTS PASSED' if not failures else f'{len(failures)} TEST(S) FAILED: {failures}'))
    log('Note: --user / app.user_id simulates identity for this local demo. In production the trusted '
        'backend sets it from a verified login, and only that backend holds the reader credentials.')
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'\nSaved {OUT.relative_to(ROOT)}')
    raise SystemExit(1 if failures else 0)


if __name__ == '__main__':
    main()
