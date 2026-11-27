"""Step 5: ingest the 30 Kubernetes docs into PostgreSQL + pgvector.

  manifest.csv + raw .md  ->  clean_markdown()  ->  structure_recursive()  (Exercise A)
                          ->  bge-small-en-v1.5 embeddings (384-d)
                          ->  rag.documents, rag.document_acl, rag.chunks   (one transaction)

The data and the chunker are imported from Exercise_A_Chunking, so the stored
chunks are exactly the ones the Exercise A comparison measured. Each chunk is
embedded as "heading path + text", so a sub-chunk still carries its section.

Re-running replaces each document's chunks and ACL (idempotent). Runs as ADMIN;
retrieval never uses this login.

Run:  python ingest.py
"""
import csv
import hashlib
import sys
import time
from pathlib import Path

from db import ROOT, connect, embed_passages

EXERCISE_A = ROOT.parent / 'Exercise_A_Chunking'
sys.path.insert(0, str(EXERCISE_A))
from chunkers import CHUNK_SIZE, OVERLAP, structure_recursive  # noqa: E402
from clean import clean_markdown  # noqa: E402

MANIFEST = EXERCISE_A / 'data' / 'manifest.csv'
DATA_DIR = EXERCISE_A / 'data' / 'k8s'
REPO_PREFIX = 'content/en/docs/concepts/'   # manifest file_path -> local path under data/k8s
STRATEGY = f'structure_recursive({CHUNK_SIZE}/{OVERLAP})'
EXPECTED_DOCS = 30


def load_manifest():
    with MANIFEST.open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != EXPECTED_DOCS:
        raise SystemExit(f'Expected {EXPECTED_DOCS} rows in {MANIFEST}, found {len(rows)}')
    for r in rows:
        r['local_path'] = DATA_DIR / r['file_path'].removeprefix(REPO_PREFIX)
        if not r['local_path'].exists():
            raise SystemExit(f"{r['document_id']}: file not found {r['local_path']}")
        r['groups'] = [g.strip() for g in r['permitted_groups'].replace('|', ';').split(';') if g.strip()]
        if not r['groups']:
            raise SystemExit(f"{r['document_id']}: no permitted_groups")
    return rows


def main():
    started = time.perf_counter()
    docs = load_manifest()
    chunks = []  # (doc, chunk_no, heading_path, text)
    for d in docs:
        raw = d['local_path'].read_bytes()
        d['sha256'] = hashlib.sha256(raw).hexdigest()
        pieces = structure_recursive(clean_markdown(raw.decode('utf-8')), d['title'])
        d['chunk_count'] = len(pieces)
        chunks.extend((d, i, p['heading_path'], p['text']) for i, p in enumerate(pieces))
    print(f'Prepared {len(docs)} documents -> {len(chunks)} chunks ({STRATEGY})')

    t = time.perf_counter()
    vectors = embed_passages(f'{heading}\n\n{text}' for _, _, heading, text in chunks)
    print(f'Embedded {len(vectors)} chunks in {time.perf_counter() - t:.1f}s')

    with connect(admin=True) as conn, conn.transaction():
        ids = [d['document_id'] for d in docs]
        # Documents no longer in the manifest are removed (chunks/ACL cascade).
        removed = conn.execute('DELETE FROM rag.documents WHERE NOT (document_id = ANY(%s))', (ids,)).rowcount
        for d in docs:
            conn.execute("""
                INSERT INTO rag.documents
                    (document_id, title, source_url, file_path, access_category, content_sha256, chunk_strategy)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (document_id) DO UPDATE SET
                    title = excluded.title, source_url = excluded.source_url,
                    file_path = excluded.file_path, access_category = excluded.access_category,
                    content_sha256 = excluded.content_sha256, chunk_strategy = excluded.chunk_strategy,
                    ingested_at = now()""",
                (d['document_id'], d['title'], d['source_url'], d['file_path'],
                 d['access_category'], d['sha256'], STRATEGY))
            conn.execute('DELETE FROM rag.document_acl WHERE document_id = %s', (d['document_id'],))
            for g in d['groups']:
                conn.execute('INSERT INTO rag.document_acl(document_id, group_name) VALUES (%s, %s)',
                             (d['document_id'], g))
            conn.execute('DELETE FROM rag.chunks WHERE document_id = %s', (d['document_id'],))
        with conn.cursor() as cur:
            cur.executemany("""
                INSERT INTO rag.chunks (document_id, chunk_no, title, source_url, access_category,
                                        heading_path, chunk_text, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                [(d['document_id'], no, d['title'], d['source_url'], d['access_category'], heading, text, vec)
                 for (d, no, heading, text), vec in zip(chunks, vectors)])

    print(f'Stored {len(docs)} documents, {len(chunks)} chunks'
          + (f', removed {removed} stale documents' if removed else '')
          + f' in {time.perf_counter() - started:.1f}s total')
    print('Next: python verify_db.py')


if __name__ == '__main__':
    main()
