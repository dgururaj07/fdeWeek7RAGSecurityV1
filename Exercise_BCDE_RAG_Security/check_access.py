"""Exercise C evidence: what each identity can see through Row-Level Security.

Every count below is read as the restricted READER role with only app.user_id
changed, i.e. exactly the path search.py uses. The visible access categories are
compared with the assignment's table:

    Priya  Application Engineering        -> Application + shared
    Arjun  Platform Engineering           -> Platform + shared
    Meena  Security Engineering           -> Security + shared
    Divya  Application + Security         -> Both departments + shared

Run:  python check_access.py
"""
from db import READER_ROLE, connect

EXPECTED = {
    'priya': {'application', 'shared'},
    'arjun': {'platform', 'shared'},
    'meena': {'security', 'shared'},
    'divya': {'application', 'security', 'shared'},
    'unknown-person': set(),   # not in rag.users
    '': set(),                 # no identity set at all
}
CATEGORIES = ['application', 'platform', 'security', 'shared']


def visible(conn, user_id):
    """{category: (documents, chunks)} visible to user_id, read through RLS."""
    with conn.transaction():
        conn.execute("SELECT set_config('app.user_id', %s, true)", (user_id,))
        rows = conn.execute("""SELECT access_category, count(DISTINCT document_id), count(*)
                               FROM rag.chunks GROUP BY 1""").fetchall()
    return {cat: (docs, chunks) for cat, docs, chunks in rows}


def main():
    failed = 0
    with connect(admin=True) as conn:
        flags = conn.execute("""SELECT relrowsecurity, relforcerowsecurity FROM pg_class
                                WHERE oid = 'rag.chunks'::regclass""").fetchone()
        policy = conn.execute("""SELECT policyname, cmd, qual FROM pg_policies
                                 WHERE schemaname = 'rag' AND tablename = 'chunks'""").fetchall()
        role = conn.execute('SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = %s',
                            (READER_ROLE,)).fetchall()
    print(f'rag.chunks  RLS enabled={flags[0]}  forced={flags[1]}')
    for name, cmd, qual in policy:
        print(f'policy      {name} FOR {cmd} USING {qual}')
    for name, superuser, bypass in role:
        print(f'role        {name}  superuser={superuser}  bypassrls={bypass}')
    failed += not (flags[0] and flags[1] and policy and role and not role[0][1] and not role[0][2])

    header = f"\n{'identity':16}" + ''.join(f'{c:>15}' for c in CATEGORIES) + f"{'total':>14}  result"
    print(header + '\n' + '-' * (len(header) - 1))
    with connect() as conn:   # READER role
        for user, allowed in EXPECTED.items():
            seen = visible(conn, user)
            ok = set(seen) == allowed
            failed += not ok
            cells = ''.join(f"{'%d docs/%d' % seen[c] if c in seen else '-':>15}" for c in CATEGORIES)
            total = sum(ch for _, ch in seen.values())
            label = user or '(none)'
            print(f"{label:16}{cells}{total:>8} chunks  {'PASS' if ok else 'FAIL'}")
    print('\ncells = documents/chunks visible per access category; "-" = nothing visible')
    print('ALL ACCESS CHECKS PASSED' if not failed else f'{failed} CHECK(S) FAILED')
    raise SystemExit(1 if failed else 0)


if __name__ == '__main__':
    main()
