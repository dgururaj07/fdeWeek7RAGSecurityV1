"""Step 6: ranked cosine-distance retrieval with source attribution.

Connects as the restricted READER role (never admin). The question is embedded
with bge-small-en-v1.5 and compared with pgvector's cosine-distance operator
`<=>` (0 = same direction, 2 = opposite); the k nearest chunks are returned.

--user is a DEMO identity: it is passed to PostgreSQL as the transaction-local
setting app.user_id. Once Row-Level Security is enabled (Exercise C) the
database uses it to decide which chunks this query can see. In production the
identity must come from a verified login in a trusted backend, never from a flag.

Run:  python search.py --question "How does a Kubernetes Deployment manage application replicas?"
      python search.py --user priya --question "..." --k 5
"""
import argparse
import textwrap

from db import connect, embed_query

SEARCH_SQL = """
    SELECT document_id, chunk_no, title, heading_path, source_url, access_category,
           (embedding <=> %(q)s::vector)::float AS cosine_distance,
           chunk_text
    FROM rag.chunks
    ORDER BY embedding <=> %(q)s::vector
    LIMIT %(k)s
"""


KEYS = ['document_id', 'chunk_no', 'title', 'heading_path', 'source_url',
        'access_category', 'cosine_distance', 'chunk_text']


def search(question, user=None, k=5):
    return search_by_vector(embed_query(question), user, k)


def search_by_vector(vector, user=None, k=5):
    """Run the ranked query as the READER role for one identity (RLS applies)."""
    with connect() as conn, conn.transaction():
        # is_local=true: the setting ends with this transaction, so it cannot leak
        # into a later query on the same connection.
        conn.execute("SELECT set_config('app.user_id', %s, true)", (user or '',))
        rows = conn.execute(SEARCH_SQL, {'q': vector, 'k': k}).fetchall()
    return [dict(zip(KEYS, r)) for r in rows]


def print_results(question, user, results):
    print(f"QUESTION: {question}")
    print(f"IDENTITY: {user or '(none)'} | results: {len(results)}")
    if not results:
        print('  No chunks visible to this identity.')
    for rank, r in enumerate(results, 1):
        preview = ' '.join(r['chunk_text'].split())[:160]
        print(f"\n#{rank}  distance {r['cosine_distance']:.4f}  {r['document_id']} chunk {r['chunk_no']}"
              f"  [{r['access_category']}]")
        print(f"    {r['heading_path']}")
        print(f"    {r['source_url']}")
        print(textwrap.indent(textwrap.fill(preview, 100), '    > '))


def main():
    p = argparse.ArgumentParser(description='Ranked cosine-distance search over the Kubernetes docs')
    p.add_argument('--question', required=True)
    p.add_argument('--user', help='demo identity (priya, arjun, meena, divya)')
    p.add_argument('--k', type=int, default=5)
    a = p.parse_args()
    print_results(a.question, a.user, search(a.question, a.user, a.k))


if __name__ == '__main__':
    main()
