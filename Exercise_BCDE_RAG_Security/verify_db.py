"""Check what ingest.py stored: counts, dimensions, metadata completeness, grants.

Run:  python verify_db.py
"""
from db import connect

CHECKS = [  # (label, SQL returning one value, expected)
    ('documents', 'SELECT count(*) FROM rag.documents', 30),
    ('chunks', 'SELECT count(*) FROM rag.chunks', 949),
    ('distinct embedding dims', 'SELECT count(DISTINCT vector_dims(embedding)) FROM rag.chunks', 1),
    ('embedding dims', 'SELECT min(vector_dims(embedding)) FROM rag.chunks', 384),
    ('documents without ACL', 'SELECT count(*) FROM rag.documents d WHERE NOT EXISTS '
                              '(SELECT 1 FROM rag.document_acl a WHERE a.document_id = d.document_id)', 0),
    ('documents without chunks', 'SELECT count(*) FROM rag.documents d WHERE NOT EXISTS '
                                 '(SELECT 1 FROM rag.chunks c WHERE c.document_id = d.document_id)', 0),
    ('chunks missing url/heading', "SELECT count(*) FROM rag.chunks WHERE source_url NOT LIKE 'https://kubernetes.io/docs/%' "
                                   "OR heading_path = ''", 0),
    ('docs with gaps in chunk_no', 'SELECT count(*) FROM (SELECT document_id FROM rag.chunks GROUP BY document_id '
                                   'HAVING max(chunk_no) + 1 <> count(*)) g', 0),
    ('chunks over 1000 chars', 'SELECT count(*) FROM rag.chunks WHERE char_count > 1000', 0),
]


def main():
    failed = 0
    with connect(admin=True) as conn:
        for label, query, expected in CHECKS:
            value = conn.execute(query).fetchone()[0]
            ok = value == expected
            failed += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {label:30} {value!s:>6}  (expected {expected})")

        print('\nPer access category:')
        for row in conn.execute("""
                SELECT d.access_category, string_agg(DISTINCT a.group_name, ',') AS groups,
                       count(DISTINCT d.document_id) AS docs, count(c.chunk_id) AS chunks,
                       round(avg(c.char_count)) AS avg_chars
                FROM rag.documents d JOIN rag.document_acl a USING (document_id)
                JOIN rag.chunks c USING (document_id)
                GROUP BY d.access_category ORDER BY 1"""):
            print('  {:12} groups={:13} docs={:3} chunks={:4} avg_chars={}'.format(*row))

        print('\nSample stored chunk (traceability):')
        row = conn.execute("""
            SELECT c.document_id, c.chunk_no, d.title, d.file_path, c.source_url, c.heading_path,
                   c.char_count, vector_dims(c.embedding), left(c.chunk_text, 120)
            FROM rag.chunks c JOIN rag.documents d USING (document_id)
            WHERE c.document_id = 'APP-001' AND c.chunk_no = 4""").fetchone()
        for name, value in zip(['document_id', 'chunk_no', 'title', 'file_path', 'source_url',
                                'heading_path', 'char_count', 'embedding dims', 'chunk_text'], row):
            print(f'  {name:15} {value!r}')

    print('\nReader role privileges:')
    with connect() as conn:
        n = conn.execute('SELECT count(*) FROM rag.chunks').fetchone()[0]
        print(f'  SELECT rag.chunks     -> allowed; {n} rows visible with no identity '
              f'(RLS: see check_access.py)')
        for table in ('rag.documents', 'rag.document_acl', 'rag.users', 'rag.user_groups'):
            try:
                with conn.transaction():
                    conn.execute(f'SELECT 1 FROM {table} LIMIT 1')
                print(f'  SELECT {table:14} -> ALLOWED (unexpected)')
                failed += 1
            except Exception as exc:
                print(f'  SELECT {table:14} -> denied ({type(exc).__name__})')
    print('\nALL CHECKS PASSED' if not failed else f'\n{failed} CHECK(S) FAILED')
    raise SystemExit(1 if failed else 0)


if __name__ == '__main__':
    main()
