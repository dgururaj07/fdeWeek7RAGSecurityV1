"""Shared settings, database connections and embeddings for Exercises B-E.

Three kinds of connection:
  server=True  admin login to the maintenance DB (postgres) — only to CREATE DATABASE
  admin=True   admin login to k8s_rag — setup and ingestion only
  (default)    restricted READER login to k8s_rag — the only one retrieval uses

Demo:  python db.py      (embeds one sentence and checks the vector is 384-d)
"""
from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from psycopg import connect as pg_connect
from psycopg.conninfo import conninfo_to_dict, make_conninfo

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')  # works from any current directory

SERVER_URL = os.environ.get('POSTGRES_SERVER_URL', '')
DBNAME = os.environ.get('DATABASE_NAME', 'k8s_rag')
READER_ROLE = os.environ.get('READER_ROLE', 'k8s_rag_reader')
READER_PASSWORD = os.environ.get('READER_PASSWORD', '')
EMBED_MODEL = os.environ.get('EMBED_MODEL', 'BAAI/bge-small-en-v1.5')
EMBED_DIM = 384
# BGE v1.5 recommends this instruction on short queries (not on passages) for retrieval.
QUERY_INSTRUCTION = 'Represent this sentence for searching relevant passages: '


def _conninfo(*, admin, server):
    if not SERVER_URL:
        raise RuntimeError('POSTGRES_SERVER_URL is missing: copy .env.example to .env')
    settings = conninfo_to_dict(SERVER_URL)
    if server:
        return make_conninfo(**settings)
    settings['dbname'] = DBNAME
    if not admin:
        if not READER_PASSWORD:
            raise RuntimeError('READER_PASSWORD is missing in .env')
        settings['user'] = READER_ROLE
        settings['password'] = READER_PASSWORD
    return make_conninfo(**settings)


def connect(*, admin=False, server=False, autocommit=False, vectors=True):
    conn = pg_connect(_conninfo(admin=admin, server=server), autocommit=autocommit)
    if vectors and not server:
        register_vector(conn)  # needs the vector extension, created by sql/schema.sql
    return conn


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    print(f'Loading embedding model {EMBED_MODEL} (first run downloads it)', flush=True)
    return TextEmbedding(model_name=EMBED_MODEL)


def _check(vectors):
    if any(len(v) != EMBED_DIM for v in vectors):
        raise RuntimeError(f'{EMBED_MODEL} returned a vector that is not {EMBED_DIM}-dimensional')
    return vectors


def embed_passages(texts, batch_size=32):
    """Embed document chunks (no instruction prefix). Returns lists of floats, normalised."""
    return _check([v.tolist() for v in _model().embed(list(texts), batch_size=batch_size)])


def embed_query(question):
    """Embed a search question with the BGE retrieval instruction."""
    return _check([v.tolist() for v in _model().embed([QUERY_INSTRUCTION + question])])[0]


if __name__ == '__main__':
    import math
    v = embed_query('How does a Kubernetes Deployment manage application replicas?')
    print(f'model={EMBED_MODEL} dims={len(v)} norm={math.sqrt(sum(x * x for x in v)):.4f} first3={v[:3]}')
