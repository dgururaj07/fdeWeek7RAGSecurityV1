"""Step 4: run every chunking method on all 30 documents and compare them.

Reads data/manifest.csv (document_id, title, file_path ...) and the raw .md
files in data/k8s, cleans each file once, then chunks the SAME cleaned text
with every method. Everything is held in memory; only results are written:

  results/all_files/<method>.json   every chunk of all 30 docs, tagged with document_id
  results/summary.md                comparison table + metric definitions (for the README)
  results/summary.json              the same numbers, machine-readable (used by report.py)

Run:  python compare.py                       (all 4 methods)
      python compare.py --methods recursive structure
"""
import argparse
import csv
import json
import re
import statistics
import time
from pathlib import Path

from chunkers import CHUNK_SIZE, METHODS, OVERLAP, SEMANTIC_PERCENTILE
from clean import DATA_DIR, clean_markdown

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / 'data' / 'manifest.csv'
RESULTS = ROOT / 'results'
REPO_PREFIX = 'content/en/docs/concepts/'   # manifest path -> local path under data/k8s

TINY = 100        # chars; too little content to answer anything on its own
OVERSIZED = 2000  # chars (~500 tokens); bge-small truncates input beyond 512 tokens

SETTINGS = {
    'recursive': f'{CHUNK_SIZE} chars, {OVERLAP} overlap',
    'structure': 'split on H1-H4, no size cap',
    'semantic': f'bge-small, {SEMANTIC_PERCENTILE}th percentile breakpoint',
    'structure_recursive': f'H1-H4, then {CHUNK_SIZE}-char cap, {OVERLAP} overlap',
}
CONFIGURED_OVERLAP = {'recursive': OVERLAP, 'structure': 0, 'semantic': 0,
                      'structure_recursive': OVERLAP}

HEADING_LINE = re.compile(r'^#{1,6} ', re.M)


def load_documents():
    docs = []
    with MANIFEST.open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            local = DATA_DIR / row['file_path'].removeprefix(REPO_PREFIX)
            if not local.exists():
                raise FileNotFoundError(f"{row['document_id']}: {local}")
            docs.append({**row, 'local_path': local,
                         'clean_text': clean_markdown(local.read_text(encoding='utf-8'))})
    if len(docs) != 30:
        raise ValueError(f'Expected 30 documents in the manifest, found {len(docs)}')
    return docs


def starts_mid_sentence(text):
    """First character is a lowercase letter or continuing punctuation -> cut inside a sentence."""
    first = text.lstrip()[:1]
    return first.islower() or first in ',;)'


def measure(method, chunks, total_clean_chars, seconds):
    sizes = [c['chars'] for c in chunks]
    n = len(chunks)
    pct = lambda count: round(100 * count / n, 1)
    return {
        'method': method,
        'settings': SETTINGS[method],
        'total_chunks': n,
        'avg_chars': round(statistics.mean(sizes)),
        'median_chars': round(statistics.median(sizes)),
        'min_chars': min(sizes),
        'max_chars': max(sizes),
        'configured_overlap': CONFIGURED_OVERLAP[method],
        # >0 means text repeated across chunks (overlap); <0 means whitespace dropped
        'duplicated_text_pct': round(100 * (sum(sizes) / total_clean_chars - 1), 1),
        'heading_metadata_pct': pct(sum(1 for c in chunks if c['heading_path'])),
        'starts_with_heading_pct': pct(sum(1 for c in chunks if HEADING_LINE.match(c['text'].lstrip()))),
        'starts_mid_sentence_pct': pct(sum(1 for c in chunks if starts_mid_sentence(c['text']))),
        'broken_code_block_pct': pct(sum(1 for c in chunks if c['text'].count('```') % 2)),
        'tiny_pct': pct(sum(1 for s in sizes if s < TINY)),
        'oversized_pct': pct(sum(1 for s in sizes if s > OVERSIZED)),
        'runtime_s': round(seconds, 1),
    }


COLUMNS = [  # (key, header)
    ('method', 'Method'), ('settings', 'Settings'), ('total_chunks', 'Chunks'),
    ('avg_chars', 'Avg'), ('median_chars', 'Median'), ('min_chars', 'Min'), ('max_chars', 'Max'),
    ('configured_overlap', 'Overlap'), ('duplicated_text_pct', 'Dup. text %'),
    ('heading_metadata_pct', 'Heading metadata %'), ('starts_with_heading_pct', 'Starts at heading %'),
    ('starts_mid_sentence_pct', 'Starts mid-sentence %'), ('broken_code_block_pct', 'Broken code block %'),
    ('tiny_pct', f'Tiny <{TINY} %'), ('oversized_pct', f'Oversized >{OVERSIZED} %'),
    ('runtime_s', 'Runtime s'),
]

DEFINITIONS = f"""\
Sizes are in characters of cleaned Markdown (not tokens). All methods chunk the same
30 cleaned documents ({{total_chars:,}} characters).

| Metric | Meaning |
|---|---|
| Overlap | Configured characters repeated between neighbouring chunks |
| Dup. text % | Measured: total chunk chars vs. source chars. >0 = repeated text from overlap; <0 = whitespace dropped at boundaries |
| Heading metadata % | Chunks that carry their heading path (e.g. `Deployments > Use Case`) as metadata |
| Starts at heading % | Chunks whose text begins with a `#` heading line |
| Starts mid-sentence % | Chunks that begin with a lowercase letter or `, ; )`, i.e. the cut fell inside a sentence |
| Broken code block % | Chunks with an odd number of ``` fences, i.e. a code/YAML block was cut in two |
| Tiny <{TINY} % | Chunks too small to answer a question on their own |
| Oversized >{OVERSIZED} % | Chunks over ~500 tokens; bge-small-en-v1.5 truncates input after 512 tokens, so the tail is never embedded |
"""


def markdown_table(rows):
    lines = ['| ' + ' | '.join(h for _, h in COLUMNS) + ' |',
             '|' + '---|' * len(COLUMNS)]
    for r in rows:
        lines.append('| ' + ' | '.join(str(r[k]) for k, _ in COLUMNS) + ' |')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='Compare chunking methods on all 30 documents')
    parser.add_argument('--methods', nargs='+', choices=list(METHODS), default=list(METHODS))
    args = parser.parse_args()

    docs = load_documents()
    total_chars = sum(len(d['clean_text']) for d in docs)
    print(f'Loaded {len(docs)} documents, {total_chars:,} cleaned characters\n')
    (RESULTS / 'all_files').mkdir(parents=True, exist_ok=True)

    rows = []
    for method in args.methods:
        print(f'Running {method} ...', flush=True)
        started = time.perf_counter()
        chunks = []
        for d in docs:
            for i, c in enumerate(METHODS[method](d['clean_text'], d['title'])):
                chunks.append({'document_id': d['document_id'],
                               'file': d['file_path'].removeprefix(REPO_PREFIX),
                               'chunk_no': i, 'chars': len(c['text']),
                               'heading_path': c['heading_path'], 'text': c['text']})
        seconds = time.perf_counter() - started
        stats = measure(method, chunks, total_chars, seconds)
        rows.append(stats)
        out = RESULTS / 'all_files' / f'{method}.json'
        out.write_text(json.dumps({'method': method, 'settings': SETTINGS[method],
                                   'documents': len(docs), 'chunks': chunks},
                                  ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'  {stats["total_chunks"]} chunks in {seconds:.1f}s -> {out.relative_to(ROOT)}')

    table = markdown_table(rows)
    print('\n' + table)
    (RESULTS / 'summary.md').write_text(
        '# Exercise A: chunking comparison (30 Kubernetes docs)\n\n' + table + '\n\n'
        + DEFINITIONS.format(total_chars=total_chars), encoding='utf-8')
    (RESULTS / 'summary.json').write_text(json.dumps(
        {'documents': len(docs), 'total_clean_chars': total_chars, 'tiny': TINY,
         'oversized': OVERSIZED, 'results': rows}, indent=2), encoding='utf-8')
    print(f'\nSaved results/summary.md and results/summary.json')


if __name__ == '__main__':
    main()
