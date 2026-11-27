"""Step 2: clean Kubernetes website Markdown before chunking.

The raw files contain Hugo website markup that is not real content:
  * YAML front matter between the first two '---' lines
  * shortcodes such as {{< glossary_tooltip text="Pods" term_id="pod" >}},
    {{< note >}} ... {{< /note >}}, {{% heading "whatsnext" %}}
  * HTML comments such as <!-- overview --> and <!-- body -->

Every chunking method receives the SAME cleaned text, so the comparison is fair.
Markdown headings, paragraphs, lists and code blocks are kept.

Demo:  python clean.py                (shows deployment.md before/after)
       python clean.py --file <path>  (any other file)
"""
import argparse
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / 'data' / 'k8s'

FRONT_MATTER = re.compile(r'\A---\s*\n.*?\n---\s*\n', re.S)
HTML_COMMENT = re.compile(r'<!--.*?-->', re.S)
TOOLTIP = re.compile(r'\{\{<\s*glossary_tooltip\b(.*?)>\}\}', re.S)
HEADING_SHORTCODE = re.compile(r'\{\{%\s*heading\s+"([^"]+)"\s*%\}\}')
# The YAML behind code_sample lives in another repo folder (not in our dataset);
# keep a placeholder so the chunk still says an example belonged here.
CODE_SAMPLE = re.compile(r'\{\{[<%]\s*code_sample\b[^}]*?file="([^"]+)"[^}]*?[%>]\}\}')
ANY_SHORTCODE = re.compile(r'\{\{<.*?>\}\}|\{\{%.*?%\}\}', re.S)

HEADING_NAMES = {
    'whatsnext': "What's next",
    'prerequisites': 'Before you begin',
    'objectives': 'Objectives',
    'cleanup': 'Clean up',
}


def _tooltip_text(match):
    """glossary_tooltip -> its visible text, else its term_id ('replica-set' -> 'replica set')."""
    attrs = match.group(1)
    text = re.search(r'text="([^"]*)"', attrs)
    if text:
        return text.group(1)
    term = re.search(r'term_id="([^"]*)"', attrs)
    return term.group(1).replace('-', ' ') if term else ''


def clean_markdown(raw):
    text = raw.replace('\r\n', '\n')
    text = FRONT_MATTER.sub('', text, count=1)
    text = HTML_COMMENT.sub('', text)
    text = TOOLTIP.sub(_tooltip_text, text)
    text = HEADING_SHORTCODE.sub(lambda m: HEADING_NAMES.get(m.group(1), m.group(1)), text)
    text = CODE_SAMPLE.sub(lambda m: f'[code sample: {m.group(1)}]', text)
    text = ANY_SHORTCODE.sub('', text)            # note, caution, feature-state, tabs, ...
    text = re.sub(r'[ \t]+\n', '\n', text)        # trailing spaces left by removed tags
    text = re.sub(r'\n{3,}', '\n\n', text)        # collapse blank-line runs
    return text.strip()


def front_matter_title(raw):
    match = re.search(r'^title:\s*["\']?(.+?)["\']?\s*$', raw, re.M)
    return match.group(1) if match else None


def main():
    parser = argparse.ArgumentParser(description='Show a raw vs cleaned Kubernetes doc')
    parser.add_argument('--file', default=str(DATA_DIR / 'workloads/controllers/deployment.md'))
    parser.add_argument('--lines', type=int, default=30)
    args = parser.parse_args()

    raw = Path(args.file).read_text(encoding='utf-8')
    cleaned = clean_markdown(raw)
    print(f'FILE: {args.file}')
    print(f'TITLE (front matter): {front_matter_title(raw)}')
    print(f'\n===== RAW (first {args.lines} lines) =====')
    print('\n'.join(raw.splitlines()[:args.lines]))
    print(f'\n===== CLEANED (first {args.lines} lines) =====')
    print('\n'.join(cleaned.splitlines()[:args.lines]))

    # Check across all 30 files that no Hugo markup survives.
    print('\n===== ALL FILES =====')
    print(f"{'file':55} {'raw chars':>10} {'clean chars':>12} {'shortcodes left':>16}")
    total_raw = total_clean = 0
    for path in sorted(DATA_DIR.rglob('*.md')):
        raw = path.read_text(encoding='utf-8')
        cleaned = clean_markdown(raw)
        left = len(re.findall(r'\{\{[<%]', cleaned))
        total_raw += len(raw); total_clean += len(cleaned)
        print(f'{str(path.relative_to(DATA_DIR)):55} {len(raw):>10} {len(cleaned):>12} {left:>16}')
    print(f"{'TOTAL':55} {total_raw:>10} {total_clean:>12}")


if __name__ == '__main__':
    main()
