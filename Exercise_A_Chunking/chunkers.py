"""Step 3: the chunking methods compared in Exercise A.

Every method takes CLEANED Markdown (see clean.py) plus the document title and
returns a list of chunks:  {'text': str, 'heading_path': str | None}

  recursive            1000 chars, 100 overlap; paragraph -> line -> sentence -> word
  structure            Markdown headings H1-H4, one chunk per section, no size cap
  semantic             BAAI/bge-small-en-v1.5 sentence embeddings, break at the
                       95th percentile of neighbour distance, no size cap
  structure_recursive  structure first, then sections > 1000 chars are split
                       recursively (100 overlap); every piece keeps its heading path

Fixed-size chunking was deliberately skipped (the assignment requires 3 of 4).

Demo:  python chunkers.py                          (all methods on deployment.md)
       python chunkers.py --method structure --show 10
"""
import argparse
import json
import re
from functools import lru_cache
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from clean import DATA_DIR, clean_markdown, front_matter_title

CHUNK_SIZE = 1000
OVERLAP = 100
SEMANTIC_PERCENTILE = 95
EMBED_MODEL = 'BAAI/bge-small-en-v1.5'
MAX_HEADING_LEVEL = 4   # split on #, ##, ###, ####  (the docs use H2-H5; H5 stays inside its H4)

_recursive_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE, chunk_overlap=OVERLAP,
    separators=['\n\n', '\n', '. ', ' ', ''])

_HEADING = re.compile(r'^(#{1,%d})\s+(.+?)\s*#*\s*$' % MAX_HEADING_LEVEL)
_FENCE = re.compile(r'^\s*(```|~~~)')


def recursive(text, title):
    return [{'text': t, 'heading_path': None} for t in _recursive_splitter.split_text(text)]


def structure(text, title):
    """One chunk per H1-H4 section; the '## Heading' line stays in the chunk text.

    Written by hand instead of LangChain's MarkdownHeaderTextSplitter because that
    splitter deletes every blank line, so paragraph boundaries are lost (250 in
    deployment.md -> 0) and any later size cap has to cut mid-sentence. Here the
    section text is kept byte-for-byte. '#' lines inside code fences are not headings.
    A heading with no text before the next heading (e.g. '## Parent' directly
    followed by '### Child') is carried into the next section, not emitted alone.
    """
    stack, buf, chunks = [], [], []   # stack: [(level, heading)]
    in_fence = False

    def flush():
        body = '\n'.join(buf).strip()
        if any(l.strip() and not _HEADING.match(l) for l in body.split('\n')):
            chunks.append({'text': body,
                           'heading_path': ' > '.join([title] + [h for _, h in stack])})
            buf.clear()

    for line in text.split('\n'):
        if _FENCE.match(line):
            in_fence = not in_fence
        heading = None if in_fence else _HEADING.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, heading.group(2)))
        buf.append(line)
    flush()
    return chunks


def structure_recursive(text, title):
    chunks = []
    for section in structure(text, title):
        if len(section['text']) <= CHUNK_SIZE:
            chunks.append(section)
        else:
            chunks.extend({'text': t, 'heading_path': section['heading_path']}
                          for t in _recursive_splitter.split_text(section['text']))
    return chunks


@lru_cache(maxsize=1)
def _semantic_splitter():
    # Lazy import: the other methods run without loading torch or the model.
    from langchain_experimental.text_splitter import SemanticChunker
    from langchain_huggingface import HuggingFaceEmbeddings
    embedder = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    return SemanticChunker(embedder, breakpoint_threshold_type='percentile',
                           breakpoint_threshold_amount=SEMANTIC_PERCENTILE)


def semantic(text, title):
    return [{'text': d.page_content, 'heading_path': None}
            for d in _semantic_splitter().create_documents([text])]


METHODS = {
    'recursive': recursive,
    'structure': structure,
    'semantic': semantic,
    'structure_recursive': structure_recursive,
}


def chunk_file(path, method):
    raw = Path(path).read_text(encoding='utf-8')
    title = front_matter_title(raw) or Path(path).stem
    return METHODS[method](clean_markdown(raw), title)


def main():
    parser = argparse.ArgumentParser(description='Run chunking methods on one document')
    parser.add_argument('--file', default=str(DATA_DIR / 'workloads/controllers/deployment.md'))
    parser.add_argument('--method', choices=['all', *METHODS], default='all')
    parser.add_argument('--show', type=int, default=3, help='how many chunks to print per method')
    parser.add_argument('--save', metavar='DIR', help='also write every chunk to DIR/<file>_<method>.json')
    args = parser.parse_args()

    print(f'FILE: {args.file}')
    for name in (METHODS if args.method == 'all' else [args.method]):
        chunks = chunk_file(args.file, name)
        sizes = [len(c['text']) for c in chunks]
        if args.save:
            out = Path(args.save) / f'{Path(args.file).stem}_{name}.json'
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(
                {'file': str(Path(args.file).relative_to(DATA_DIR)), 'method': name,
                 'chunks': [{'chunk_no': i, 'chars': len(c['text']), **c} for i, c in enumerate(chunks)]},
                ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'Saved {out}')
        print('\n' + '=' * 78)
        print(f'{name.upper()}: {len(chunks)} chunks | avg {sum(sizes) // len(sizes)} '
              f'| min {min(sizes)} | max {max(sizes)} chars')
        print('=' * 78)
        for i, c in enumerate(chunks[:args.show]):
            print(f"\n--- chunk {i} | {len(c['text'])} chars | heading: {c['heading_path']}")
            body = c['text']
            print(body if len(body) <= 400 else body[:250] + '\n   [...]\n' + body[-120:])


if __name__ == '__main__':
    main()
