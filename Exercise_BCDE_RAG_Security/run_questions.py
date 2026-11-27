"""Exercise D: same question, different users.

Runs the 4 assignment questions as each of the 4 users through the normal
retrieval path (READER role + RLS, see search.py) and records, for every result:
rank, document ID, heading, source URL, cosine distance, and whether it was
authorized.

"Authorized" is checked INDEPENDENTLY of the database: the document's
permitted_groups (manifest.csv) must share a group with the user's groups
(data/users.json). So this script does not trust RLS to grade RLS.

For comparison it also records an ADMIN BASELINE: the same query run as the
admin login, which bypasses RLS. It shows which documents would have won with no
permissions at all. It is evidence only; retrieval never uses the admin login.

Writes:  evidence/exercise_d_results.md   tables for the README
         evidence/exercise_d_results.json every result, machine-readable

Run:  python run_questions.py [--k 5]
"""
import argparse
import csv
import json
from datetime import datetime, timezone

from db import EMBED_MODEL, ROOT, connect, embed_query
from search import KEYS, SEARCH_SQL, search_by_vector

QUESTIONS = [
    ('Q1', 'How does a Kubernetes Deployment manage application replicas?', 'Application Engineering', 'APP-001'),
    ('Q2', 'What are PersistentVolumes and PersistentVolumeClaims?', 'Platform Engineering', 'PLAT-001'),
    ('Q3', 'What are recommended Kubernetes RBAC practices?', 'Security Engineering', 'SEC-001'),
    ('Q4', 'What are the main Kubernetes components?', 'Shared knowledge', 'OVR-002'),
]
MANIFEST = ROOT.parent / 'Exercise_A_Chunking' / 'data' / 'manifest.csv'
EVIDENCE = ROOT / 'evidence'


def ground_truth():
    """Independent of the database: doc -> groups (manifest), user -> groups (users.json)."""
    with MANIFEST.open(encoding='utf-8', newline='') as f:
        doc_groups = {r['document_id']: set(r['permitted_groups'].replace('|', ';').split(';'))
                      for r in csv.DictReader(f)}
    users = json.loads((ROOT / 'data' / 'users.json').read_text(encoding='utf-8'))
    return doc_groups, {u['user_id']: set(u['groups']) for u in users}


def admin_baseline(vector, k):
    with connect(admin=True) as conn:   # superuser: bypasses RLS — evidence only
        rows = conn.execute(SEARCH_SQL, {'q': vector, 'k': k}).fetchall()
    return [dict(zip(KEYS, r)) for r in rows]


def md_rows(results, doc_groups=None, groups=None):
    lines = []
    for rank, r in enumerate(results, 1):
        cells = [str(rank), f"**{r['document_id']}** #{r['chunk_no']}", r['access_category'],
                 r['heading_path'].replace('|', '\\|'), f"{r['cosine_distance']:.4f}",
                 f"[link]({r['source_url']})"]
        if groups is not None:
            cells.append('✅ yes' if r['authorized'] else '❌ NO')
        lines.append('| ' + ' | '.join(cells) + ' |')
    return lines


def main():
    p = argparse.ArgumentParser(description='Exercise D: run the 4 questions as every user')
    p.add_argument('--k', type=int, default=5)
    k = p.parse_args().k

    doc_groups, user_groups = ground_truth()
    EVIDENCE.mkdir(exist_ok=True)
    started = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    record = {'generated': started, 'model': EMBED_MODEL, 'k': k, 'questions': []}
    md = [f'# Exercise D: same question, different users',
          '', f'Generated {started} · model `{EMBED_MODEL}` · top {k} per query · '
          'cosine distance (`<=>`, lower = closer).',
          '', 'Each user query runs as the restricted reader role with `app.user_id` set, so '
          'PostgreSQL Row-Level Security filters rows **inside** the ranked query. "Authorized" '
          'is checked independently: the document\'s `permitted_groups` (manifest.csv) must '
          'share a group with the user\'s groups (users.json).', '']
    summary = ['## Summary: top result per user', '',
               '| Question | Area | Expected doc | Admin baseline #1 (no RLS) | '
               + ' | '.join(u.title() for u in user_groups) + ' |',
               '|---|---|---|---|' + '---|' * len(user_groups)]
    details, unauthorized = [], 0

    for qid, question, area, expected in QUESTIONS:
        print(f'{qid}: {question}')
        vector = embed_query(question)
        baseline = admin_baseline(vector, k)
        q = {'id': qid, 'question': question, 'area': area, 'expected_document': expected,
             'admin_baseline': [{x: r[x] for x in KEYS if x != 'chunk_text'} for r in baseline],
             'by_user': {}}
        details += [f'## {qid}. {question}', '', f'Primary knowledge area: **{area}** · '
                    f'expected answer document: **{expected}**', '',
                    '<details><summary>Admin baseline (bypasses RLS, evidence only)</summary>', '',
                    '| # | Document | Category | Heading | Distance | Source |', '|---|---|---|---|---|---|',
                    *md_rows(baseline), '', '</details>', '']
        cells = []
        for user, groups in user_groups.items():
            results = search_by_vector(vector, user, k)
            for r in results:
                r['authorized'] = bool(doc_groups[r['document_id']] & groups)
                unauthorized += not r['authorized']
            got_expected = any(r['document_id'] == expected for r in results)
            q['by_user'][user] = {
                'groups': sorted(groups),
                'expected_document_returned': got_expected,
                'results': [{x: r[x] for x in KEYS + ['authorized'] if x != 'chunk_text'} for r in results]}
            top = results[0] if results else None
            cells.append(f"{top['document_id']} ({top['cosine_distance']:.3f})" if top else 'none')
            details += [f"### {user.title()} ({' + '.join(sorted(groups))})", '',
                        f"Expected document {expected}: "
                        + ('**returned**' if got_expected else '**not returned: the user is not authorized for it**'),
                        '', '| # | Document | Category | Heading | Distance | Source | Authorized |',
                        '|---|---|---|---|---|---|---|', *md_rows(results, doc_groups, groups), '']
            print(f"  {user:6} -> {', '.join(r['document_id'] for r in results)}")
        b = baseline[0]
        summary.append(f"| {qid} | {area} | {expected} | {b['document_id']} ({b['cosine_distance']:.3f}) | "
                       + ' | '.join(cells) + ' |')
        record['questions'].append(q)

    total = sum(len(u['results']) for q in record['questions'] for u in q['by_user'].values())
    verdict = (f'**{total} results returned, {unauthorized} unauthorized.**' if unauthorized else
               f'**All {total} returned results were authorized (0 unauthorized).**')
    summary += ['', verdict, '', 'Distances in brackets. A user whose groups do not cover the expected '
                'document gets the nearest chunks they *are* allowed to read instead.', '']
    record['total_results'], record['unauthorized_results'] = total, unauthorized

    (EVIDENCE / 'exercise_d_results.md').write_text('\n'.join(md + summary + details), encoding='utf-8')
    (EVIDENCE / 'exercise_d_results.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    print('\n' + '\n'.join(summary))
    print('Saved evidence/exercise_d_results.md and evidence/exercise_d_results.json')
    raise SystemExit(1 if unauthorized else 0)


if __name__ == '__main__':
    main()
