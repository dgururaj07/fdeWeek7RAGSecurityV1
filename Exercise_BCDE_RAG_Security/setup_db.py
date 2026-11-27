"""Create the k8s_rag database, schema, Row-Level Security, reader role and demo users.

Safe to re-run: database/role are created only if missing, the schema uses
IF NOT EXISTS, and users are upserted from data/users.json.

Run:  python setup_db.py
"""
import json

from psycopg import sql

from db import DBNAME, READER_PASSWORD, READER_ROLE, ROOT, connect


def create_database():
    with connect(server=True, autocommit=True) as conn:
        if conn.execute('SELECT 1 FROM pg_database WHERE datname = %s', (DBNAME,)).fetchone():
            print(f'Database {DBNAME} already exists')
        else:
            conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(DBNAME)))
            print(f'Created database {DBNAME}')


def apply_sql(conn, name):
    conn.execute((ROOT / 'sql' / name).read_text(encoding='utf-8'))
    print(f'Applied sql/{name}')


def create_reader_role(conn):
    """Restricted login: may connect and SELECT from rag.chunks, nothing else."""
    role, pw = sql.Identifier(READER_ROLE), sql.Literal(READER_PASSWORD)
    exists = conn.execute('SELECT 1 FROM pg_roles WHERE rolname = %s', (READER_ROLE,)).fetchone()
    verb = 'ALTER' if exists else 'CREATE'
    conn.execute(sql.SQL(verb + ' ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD {}')
                 .format(role, pw))
    verb = 'updated' if exists else 'created'
    conn.execute(sql.SQL('GRANT CONNECT ON DATABASE {} TO {}').format(sql.Identifier(DBNAME), role))
    conn.execute(sql.SQL('GRANT USAGE ON SCHEMA rag TO {}').format(role))
    conn.execute(sql.SQL('REVOKE ALL ON ALL TABLES IN SCHEMA rag FROM {}').format(role))
    conn.execute(sql.SQL('GRANT SELECT ON rag.chunks TO {}').format(role))
    # Needed by the RLS policy (sql/rls.sql); returns only the caller's own document IDs.
    conn.execute(sql.SQL('GRANT EXECUTE ON FUNCTION rag.allowed_document_ids() TO {}').format(role))
    print(f'Reader role {READER_ROLE}: {verb}; SELECT on rag.chunks only (filtered by RLS)')


def load_users(conn):
    users = json.loads((ROOT / 'data' / 'users.json').read_text(encoding='utf-8'))
    for u in users:
        conn.execute("""INSERT INTO rag.users(user_id, display_name) VALUES (%s, %s)
                        ON CONFLICT (user_id) DO UPDATE SET display_name = excluded.display_name""",
                     (u['user_id'], u['display_name']))
        conn.execute('DELETE FROM rag.user_groups WHERE user_id = %s', (u['user_id'],))
        for group in u['groups']:
            conn.execute('INSERT INTO rag.user_groups(user_id, group_name) VALUES (%s, %s)',
                         (u['user_id'], group))
    # Users removed from users.json are removed from the database too.
    conn.execute('DELETE FROM rag.users WHERE NOT (user_id = ANY(%s))', ([u['user_id'] for u in users],))
    print('Users: ' + ', '.join(f"{u['user_id']}={'+'.join(u['groups'])}" for u in users))


def main():
    if not READER_PASSWORD:
        raise SystemExit('READER_PASSWORD is missing in .env')
    create_database()
    # vectors=False: the vector extension may not exist yet; schema.sql creates it.
    with connect(admin=True, vectors=False) as conn:
        apply_sql(conn, 'schema.sql')
        apply_sql(conn, 'rls.sql')        # Exercise C: Row-Level Security
        create_reader_role(conn)
        load_users(conn)
    print('Next: python ingest.py')


if __name__ == '__main__':
    main()
