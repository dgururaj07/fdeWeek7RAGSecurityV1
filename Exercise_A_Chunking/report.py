"""Step 5: build results/report.html from the compare.py outputs.

Reads results/summary.json and results/all_files/<method>.json (run compare.py
first) and writes ONE self-contained HTML file: no server, no internet, no
external assets. Boundary examples are real chunks, picked by rules below, and
show the actual cut: the end of chunk N next to the start of chunk N+1.

Run:  python report.py      then open results/report.html in a browser
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'results'

LABELS = {
    'recursive': 'Recursive',
    'structure': 'Structure-aware',
    'semantic': 'Semantic',
    'structure_recursive': 'Structure + recursive cap',
}
RECOMMENDED = 'structure_recursive'
BUCKETS = [(0, 100), (100, 250), (250, 500), (500, 750), (750, 1000), (1000, 1500),
           (1500, 2000), (2000, 4000), (4000, 8000), (8000, None)]
HEADING_LINE = re.compile(r'^#{1,6} ')
esc = html.escape


# ---------------------------------------------------------------- data
def load():
    summary = json.loads((RESULTS / 'summary.json').read_text(encoding='utf-8'))
    chunks = {}
    for row in summary['results']:
        data = json.loads((RESULTS / 'all_files' / f"{row['method']}.json").read_text(encoding='utf-8'))
        chunks[row['method']] = data['chunks']
    return summary, chunks


def bucket_label(lo, hi):
    return f'{lo:,}+' if hi is None else f'{lo:,}–{hi:,}'


def short_range(lo, hi):
    """Compact axis label: <100, 100–250, 750–1k, 1–1.5k, 8k+."""
    k = lambda v: f'{v / 1000:g}k' if v >= 1000 else str(v)
    if lo == 0:
        return f'<{k(hi)}'
    if hi is None:
        return f'{k(lo)}+'
    if lo >= 1000:
        return f'{lo / 1000:g}–{k(hi)}'
    return f'{lo}–{k(hi)}'


def histogram(chunks):
    counts = [0] * len(BUCKETS)
    for c in chunks:
        for i, (lo, hi) in enumerate(BUCKETS):
            if c['chars'] >= lo and (hi is None or c['chars'] < hi):
                counts[i] += 1
                break
    return counts


# ------------------------------------------------- boundary example picking
def neighbours(chunks):
    """Yield (chunk, next_chunk) pairs inside the same document."""
    for a, b in zip(chunks, chunks[1:]):
        if a['document_id'] == b['document_id']:
            yield a, b


def last_line(text):
    lines = [l for l in text.strip().split('\n') if l.strip()]
    return lines[-1] if lines else ''


def first(iterable):
    return next(iter(iterable), None)


def pick_examples(method, chunks):
    """Return [(kind, title, explanation, chunk_a, chunk_b_or_None)]."""
    ex = []
    pairs = list(neighbours(chunks))
    prefer = lambda doc: sorted(pairs, key=lambda p: p[0]['document_id'] != doc)

    if method == 'recursive':
        # heading is the last line of chunk A and the 100-char overlap did NOT carry it into chunk B
        bad = first((a, b) for a, b in prefer('APP-001') if HEADING_LINE.match(last_line(a['text']))
                    and last_line(a['text']) not in b['text'])
        if bad:
            ex.append(('bad', 'Heading cut off from its content',
                       'The chunk ends on a heading line; the text that heading introduces starts in the next '
                       'chunk. Neither chunk is a complete answer, and neither knows its section.', *bad))
        bad2 = first((a, b) for a, b in pairs if a['text'].count('```') % 2)
        if bad2:
            ex.append(('bad', 'Code block split in two',
                       'A 1000-character window ends inside a fenced code block, so the command and its '
                       'output land in different chunks.', *bad2))
        good = first((a, b) for a, b in prefer('OVR-002') if a['text'].rstrip().endswith('.')
                     and HEADING_LINE.match(b['text']))
        if good:
            ex.append(('good', 'Paragraph boundary that happens to line up with a heading',
                       'When the size limit falls on a paragraph break, the cut is clean. Recursive gets this '
                       'right by luck of position, not because it knows about sections.', *good))

    elif method == 'structure':
        big = max(chunks, key=lambda c: c['chars'])
        ex.append(('bad', f"One section of {big['chars']:,} characters",
                   'Structure-aware splitting has no size limit. bge-small-en-v1.5 reads at most 512 tokens '
                   '(~2,000 characters), so most of this section is silently never embedded.', big, None))
        good = first((a, b) for a, b in prefer('OVR-002') if 300 <= a['chars'] <= 1200)
        if good:
            ex.append(('good', 'Section = chunk, heading path attached',
                       'The cut falls exactly at a heading and the chunk carries its full heading path, so '
                       'a search result can cite the section.', *good))

    elif method == 'semantic':
        tiny = first((a, b) for a, b in pairs if b['chars'] < 20)
        if tiny:
            ex.append(('bad', f"Fragment chunk of {tiny[1]['chars']} characters",
                       'The sentence splitter treats a numbered-list marker such as "1." as a sentence end, '
                       'so a list number becomes a chunk on its own.', *tiny))
        big = max(chunks, key=lambda c: c['chars'])
        ex.append(('bad', f"One chunk of {big['chars']:,} characters",
                   'With no size cap, a run of similar sentences keeps growing. Half of all semantic chunks '
                   'exceed ~2,000 characters and are truncated at embedding time.', big, None))
        good = first((a, b) for a, b in pairs if 400 <= a['chars'] <= 1500 and HEADING_LINE.match(b['text']))
        if good:
            ex.append(('good', 'Break at a real topic change',
                       'Here the embedding distance spiked where the document changes topic, which coincides '
                       'with a heading.', *good))

    elif method == 'structure_recursive':
        # split inside one section that ends a sentence and starts a new paragraph
        good = first((a, b) for a, b in prefer('APP-001')
                     if a['heading_path'] == b['heading_path'] and a['heading_path'].count('>') >= 1
                     and a['text'].rstrip().endswith('.') and b['text'][:1].isupper())
        if good:
            ex.append(('good', 'Long section split, heading kept on every piece',
                       'The section is over 1,000 characters so it is split at a paragraph break, and both '
                       'pieces keep the same heading path for retrieval and citation.', *good))
        good2 = first((a, b) for a, b in prefer('OVR-002') if a['heading_path'] != b['heading_path'])
        if good2:
            ex.append(('good', 'Section boundary respected',
                       'Different sections never share a chunk, so one embedding never mixes two topics.', *good2))
        tiny = first((a, b) for a, b in pairs if a['chars'] < 100 and a['heading_path'] != b['heading_path'])
        if tiny:
            ex.append(('bad', f"Short section becomes a {tiny[0]['chars']}-character chunk",
                       'A heading with one short sentence is kept as its own chunk (1.8% of chunks). It '
                       'carries little meaning alone; merging tiny sections into the next one would fix it.',
                       *tiny))
    return ex


# ---------------------------------------------------------------- render
def clip(text, head=None, tail=None):
    text = text.strip('\n')
    if head and len(text) > head:
        return text[:head] + '\n…'
    if tail and len(text) > tail:
        return '…\n' + text[-tail:]
    return text


def render_example(kind, title, why, a, b):
    meta = lambda c: (f"<span class='tag'>{esc(c['document_id'])} · chunk {c['chunk_no']} · "
                      f"{c['chars']:,} chars</span><span class='path'>"
                      f"{esc(c['heading_path'] or 'no heading metadata')}</span>")
    if b is None:
        body = (f"<div class='pane'>{meta(a)}<pre>{esc(clip(a['text'], head=700))}</pre>"
                f"<p class='more'>… {a['chars'] - 700:,} more characters in this one chunk</p></div>")
    else:
        body = (f"<div class='boundary'>"
                f"<div class='pane'>{meta(a)}<pre>{esc(clip(a['text'], tail=380))}</pre></div>"
                f"<div class='cut' aria-hidden='true'><span>cut</span></div>"
                f"<div class='pane'>{meta(b)}<pre>{esc(clip(b['text'], head=380))}</pre></div></div>")
    badge = 'Good boundary' if kind == 'good' else 'Poor boundary'
    icon = '✓' if kind == 'good' else '✕'
    return (f"<article class='example {kind}'><header><span class='badge {kind}'>"
            f"<span aria-hidden='true'>{icon}</span> {badge}</span><h4>{esc(title)}</h4></header>"
            f"<p class='why'>{esc(why)}</p>{body}</article>")


def render_histograms(chunks_by_method):
    """Small multiples: one bar chart per method, same x buckets, y = % of that method's chunks."""
    W, H, PAD_L, PAD_B, PAD_T = 460, 220, 34, 52, 14
    n = len(BUCKETS)
    plot_w, plot_h = W - PAD_L - 8, H - PAD_B - PAD_T
    step = plot_w / n
    bar_w = step - 2  # 2px surface gap between adjacent bars
    hists = {m: histogram(c) for m, c in chunks_by_method.items()}
    ymax = max(100 * v / sum(h) for h in hists.values() for v in h)
    ymax = (int(ymax / 10) + 1) * 10
    over_x = PAD_L + 7 * step  # buckets >= 2000 start at index 7
    out = []
    for m, counts in hists.items():
        total = sum(counts)
        bars = []
        for i, cnt in enumerate(counts):
            pct = 100 * cnt / total
            h = plot_h * pct / ymax
            x = PAD_L + i * step + 1
            y = PAD_T + plot_h - h
            r = min(4, h / 2, bar_w / 2)
            label = bucket_label(*BUCKETS[i])
            tip = f'{LABELS[m]} · {label} chars: {cnt} chunks ({pct:.1f}%)'
            if h > 0:
                # rounded top, square base anchored to the baseline
                d = (f'M{x:.1f},{y + h:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} '
                     f'H{x + bar_w - r:.1f} Q{x + bar_w:.1f},{y:.1f} {x + bar_w:.1f},{y + r:.1f} '
                     f'V{y + h:.1f} Z')
                bars.append(f"<path class='bar' d='{d}'/>")
            # hit target = full column height, bigger than the mark
            bars.append(f"<rect class='hit' x='{x - 1:.1f}' y='{PAD_T}' width='{step:.1f}' "
                        f"height='{plot_h}' data-tip='{esc(tip)}'><title>{esc(tip)}</title></rect>")
        grid = ''.join(
            f"<line class='grid' x1='{PAD_L}' x2='{W - 8}' y1='{PAD_T + plot_h * (1 - g / ymax):.1f}' "
            f"y2='{PAD_T + plot_h * (1 - g / ymax):.1f}'/>"
            f"<text class='tick' x='{PAD_L - 6}' y='{PAD_T + plot_h * (1 - g / ymax) + 4:.1f}' "
            f"text-anchor='end'>{g}%</text>"
            for g in range(0, ymax + 1, ymax // 2 if ymax <= 40 else 20))
        xt = ''.join(
            f"<text class='tick' x='{PAD_L + (i + 0.5) * step:.1f}' y='{PAD_T + plot_h + 14}' "
            f"text-anchor='end' transform='rotate(-35 {PAD_L + (i + 0.5) * step:.1f} {PAD_T + plot_h + 14})'>"
            f"{short_range(*b)}</text>"
            for i, b in enumerate(BUCKETS))
        over = sum(counts[7:])
        zone = (f"<rect class='zone' x='{over_x:.1f}' y='{PAD_T}' width='{W - 8 - over_x:.1f}' height='{plot_h}'/>"
                f"<line class='limit' x1='{over_x:.1f}' x2='{over_x:.1f}' y1='{PAD_T}' y2='{PAD_T + plot_h}'/>"
                f"<text class='zone-label' x='{over_x + 5:.1f}' y='{PAD_T + 11}'>&gt;512 tokens: {over} chunks</text>")
        out.append(
            f"<figure class='hist{' rec' if m == RECOMMENDED else ''}'><figcaption>{esc(LABELS[m])}"
            f"<span>{total} chunks</span></figcaption>"
            f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='{esc(LABELS[m])} chunk size distribution'>"
            f"{zone}{grid}<line class='axis' x1='{PAD_L}' x2='{W - 8}' y1='{PAD_T + plot_h}' "
            f"y2='{PAD_T + plot_h}'/>{''.join(bars)}{xt}</svg></figure>")
    return ''.join(out)


TABLE_COLS = [
    ('total_chunks', 'Chunks', '{:,}'), ('avg_chars', 'Avg', '{:,}'), ('median_chars', 'Median', '{:,}'),
    ('min_chars', 'Min', '{:,}'), ('max_chars', 'Max', '{:,}'), ('configured_overlap', 'Overlap', '{}'),
    ('heading_metadata_pct', 'Heading metadata', '{}%'), ('starts_with_heading_pct', 'Starts at heading', '{}%'),
    ('starts_mid_sentence_pct', 'Starts mid-sentence', '{}%'),
    ('broken_code_block_pct', 'Broken code block', '{}%'), ('tiny_pct', 'Tiny <100', '{}%'),
    ('oversized_pct', 'Oversized >2000', '{}%'), ('runtime_s', 'Runtime (s)', '{}'),
]


def render_table(rows):
    head = '<th>Method</th><th>Settings</th>' + ''.join(f'<th>{esc(h)}</th>' for _, h, _ in TABLE_COLS)
    body = ''
    for r in rows:
        cls = " class='rec'" if r['method'] == RECOMMENDED else ''
        cells = ''.join(f'<td>{fmt.format(r[k])}</td>' for k, _, fmt in TABLE_COLS)
        body += (f"<tr{cls}><th scope='row'>{esc(LABELS[r['method']])}"
                 f"{' <span class=pill>recommended</span>' if cls else ''}</th>"
                 f"<td class='settings'>{esc(r['settings'])}</td>{cells}</tr>")
    return f"<div class='table-wrap'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def build(summary, chunks):
    rows = {r['method']: r for r in summary['results']}
    rec, sem, st, rc = (rows.get(k) for k in ('structure_recursive', 'semantic', 'structure', 'recursive'))
    examples = ''.join(
        f"<section class='method-ex'><h3>{esc(LABELS[m])}</h3>"
        + ''.join(render_example(*e) for e in pick_examples(m, chunks[m])) + '</section>'
        for m in chunks)

    findings = f"""
<ul class='findings'>
  <li><b>Semantic is not better here.</b> {sem['oversized_pct']}% of its chunks exceed ~512 tokens (max
  {sem['max_chars']:,} chars), {sem['tiny_pct']}% are tiny fragments such as a lone "1.", it carries no
  heading metadata, and it took {sem['runtime_s']} s versus under 1 s for the others.</li>
  <li><b>Structure-aware alone</b> never cuts a sentence or code block and keeps 100% heading metadata,
  but {st['oversized_pct']}% of sections are too long to embed in full (max {st['max_chars']:,} chars).</li>
  <li><b>Recursive alone</b> keeps sizes safe (max {rc['max_chars']:,}) but 0% of chunks know their section,
  and a window can end on a heading whose content is in the next chunk.</li>
  <li><b>Structure + recursive cap</b> keeps 100% heading metadata and 0% oversized chunks, with the lowest
  mid-sentence ({rec['starts_mid_sentence_pct']}%) and broken-code ({rec['broken_code_block_pct']}%) rates
  of the size-capped methods. Cost: more chunks ({rec['total_chunks']:,}) and {rec['tiny_pct']}% tiny ones.</li>
</ul>"""

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Exercise A: Chunking comparison on 30 Kubernetes docs</title>
<style>
.viz-root{{color-scheme:light;--surface-1:#fff;--page:#f9f9f9;--text-primary:#191919;--text-secondary:#666;
 --grid:#e7e7e7;--axis:#c2c2c2;--border:rgba(11,11,11,.10);--series-1:#257de0;--zone:rgba(220,60,61,.07);
 --critical:#dc3c3d;--good:#006c10;--good-bg:rgba(10,172,35,.10);--bad-bg:rgba(220,60,61,.08);--code:#f3f3f3;
 --rec:rgba(37,125,224,.08)}}
@media (prefers-color-scheme:dark){{:root:where(:not([data-theme="light"])) .viz-root{{color-scheme:dark;
 --surface-1:#191919;--page:#0b0b0b;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#303030;--axis:#474747;
 --border:rgba(255,255,255,.10);--series-1:#338ced;--zone:rgba(235,98,99,.10);--critical:#eb6263;--good:#53c556;
 --good-bg:rgba(83,197,86,.10);--bad-bg:rgba(235,98,99,.10);--code:#222;--rec:rgba(51,140,237,.12)}}}}
:root[data-theme="dark"] .viz-root{{color-scheme:dark;--surface-1:#191919;--page:#0b0b0b;--text-primary:#efefef;
 --text-secondary:#9c9c9c;--grid:#303030;--axis:#474747;--border:rgba(255,255,255,.10);--series-1:#338ced;
 --zone:rgba(235,98,99,.10);--critical:#eb6263;--good:#53c556;--good-bg:rgba(83,197,86,.10);
 --bad-bg:rgba(235,98,99,.10);--code:#222;--rec:rgba(51,140,237,.12)}}
*{{box-sizing:border-box}}
body{{margin:0}}
.viz-root{{font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--page);color:var(--text-primary);
 min-height:100vh;padding:40px 24px 80px}}
main{{max-width:1180px;margin:0 auto}}
h1{{font-size:28px;line-height:1.2;margin:0 0 6px}} h2{{font-size:20px;margin:48px 0 12px}}
h3{{font-size:17px;margin:28px 0 10px}} h4{{font-size:15px;margin:0}}
.sub,.note{{color:var(--text-secondary)}} .note{{font-size:13px}}
.card{{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:18px 20px}}
.table-wrap{{overflow-x:auto;background:var(--surface-1);border:1px solid var(--border);border-radius:10px}}
table{{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}}
th,td{{padding:8px 7px;text-align:right;border-bottom:1px solid var(--grid);white-space:nowrap}}
thead th{{color:var(--text-secondary);font-weight:600;vertical-align:bottom;white-space:normal;min-width:52px}}
tbody th,thead th:first-child,td.settings,thead th:nth-child(2){{text-align:left}}
tbody th{{white-space:normal;min-width:120px}}
td.settings{{color:var(--text-secondary);white-space:normal;min-width:130px;font-size:12px}}
tr.rec{{background:var(--rec)}}
.pill{{display:inline-block;font-size:11px;font-weight:600;padding:1px 7px;border-radius:99px;margin-left:6px;
 border:1px solid var(--series-1);color:var(--text-primary)}}
.grid-2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px}}
figure.hist{{margin:0;background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:12px 12px 4px}}
figure.hist.rec{{outline:2px solid var(--series-1);outline-offset:-1px}}
figcaption{{font-weight:600;display:flex;justify-content:space-between}} figcaption span{{color:var(--text-secondary);font-weight:400}}
svg{{width:100%;height:auto;display:block}}
.bar{{fill:var(--series-1)}} .hit{{fill:transparent;cursor:default}} .hit:hover{{fill:var(--border)}}
.grid{{stroke:var(--grid);stroke-width:1}} .axis{{stroke:var(--axis);stroke-width:1}}
.tick{{fill:var(--text-secondary);font-size:11px;font-variant-numeric:tabular-nums}}
.zone{{fill:var(--zone)}} .limit{{stroke:var(--critical);stroke-dasharray:3 3}}
.zone-label{{fill:var(--text-secondary);font-size:11px}}
#tip{{position:fixed;pointer-events:none;background:var(--surface-1);color:var(--text-primary);border:1px solid var(--border);
 box-shadow:0 4px 14px rgba(0,0,0,.15);padding:6px 9px;border-radius:6px;font-size:12px;opacity:0;transition:opacity .08s}}
.example{{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:14px 16px;margin:12px 0}}
.example header{{display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
.badge{{font-size:12px;font-weight:600;padding:2px 8px;border-radius:99px}}
.badge.good{{background:var(--good-bg);color:var(--good)}} .badge.bad{{background:var(--bad-bg);color:var(--critical)}}
.why{{margin:8px 0 10px;color:var(--text-secondary);font-size:14px}}
.boundary{{display:grid;grid-template-columns:1fr 34px 1fr;align-items:stretch}}
.cut{{display:flex;align-items:center;justify-content:center;position:relative}}
.cut::before{{content:"";position:absolute;top:0;bottom:0;border-left:2px dashed var(--critical)}}
.cut span{{position:relative;background:var(--surface-1);color:var(--critical);font-size:11px;padding:3px 0;writing-mode:vertical-rl}}
.pane{{min-width:0}}
.tag{{display:block;font-size:12px;font-weight:600}} .path{{display:block;font-size:12px;color:var(--text-secondary);margin-bottom:6px}}
pre{{margin:0;background:var(--code);border-radius:6px;padding:10px;font:12px/1.5 ui-monospace,Consolas,monospace;
 white-space:pre-wrap;word-break:break-word;max-height:320px;overflow:auto}}
.more{{font-size:12px;color:var(--text-secondary);margin:6px 0 0}}
.findings li{{margin:6px 0}}
.rec-box{{border-left:4px solid var(--series-1)}}
code{{font:13px ui-monospace,Consolas,monospace}}
@media (max-width:700px){{.boundary{{grid-template-columns:1fr}} .cut{{height:26px}} .cut::before{{top:50%;bottom:auto;left:0;right:0;
 border-left:0;border-top:2px dashed var(--critical)}} .cut span{{writing-mode:horizontal-tb;padding:0 6px}}}}
</style></head>
<body><div class="viz-root"><main>
<h1>Exercise A: Chunking comparison</h1>
<p class="sub">{summary['documents']} Kubernetes docs (kubernetes/website, <code>content/en/docs/concepts</code>,
CC BY 4.0) · {summary['total_clean_chars']:,} characters after cleaning · every method chunks the same cleaned text.
Sizes are characters, not tokens.</p>

<h2>Comparison</h2>
{render_table(summary['results'])}
<p class="note">Fixed-size chunking was not run (the assignment requires 3 of 4 methods).
Overlap is the configured value; heading metadata means the chunk carries a path such as
<code>Deployments &gt; Use Case</code>. Definitions are listed at the end of the page.</p>

<h2>Chunk size distribution</h2>
<p class="sub">Share of each method's chunks per size band. Shaded zone: over 2,000 characters (~512 tokens),
where <code>BAAI/bge-small-en-v1.5</code> truncates input, so the rest of the chunk is never embedded.</p>
<div class="grid-2">{render_histograms(chunks)}</div>

<h2>Findings</h2>
<div class="card">{findings}</div>

<h2>Recommendation</h2>
<div class="card rec-box"><p><b>Use structure-aware splitting with a recursive size cap</b>
(split on H1–H4; any section over 1,000 characters is split at paragraph → line → sentence → word with
100 characters of overlap; every piece keeps its heading path).</p>
<p>Technical documentation is written as a hierarchy of sections that each answer one question, and it is
full of code blocks and lists. Splitting on headings first keeps one topic per chunk and gives each chunk a
citable heading, which Exercise B needs for traceability. The size cap keeps every chunk inside the embedding
model's window, which pure structure-aware ({st['oversized_pct']}% oversized) and semantic
({sem['oversized_pct']}% oversized) chunking do not. Semantic chunking adds embedding cost at ingestion time
without beating structure on this corpus, because the authors' headings already mark the topic changes it
tries to detect.</p></div>

<h2>Boundary examples</h2>
<p class="sub">Real chunks from the run. For each cut, the end of one chunk is shown next to the start of
the next chunk from the same document.</p>
{examples}

<h2>Metric definitions</h2>
<div class="card"><ul>
<li><b>Heading metadata</b>: chunk carries its heading path as metadata.</li>
<li><b>Starts at heading</b>: chunk text begins with a <code>#</code> heading line.</li>
<li><b>Starts mid-sentence</b>: chunk begins with a lowercase letter or <code>, ; )</code>, i.e. the cut fell inside a sentence.</li>
<li><b>Broken code block</b>: chunk contains an odd number of <code>```</code> fences.</li>
<li><b>Tiny</b>: under {summary['tiny']} characters. <b>Oversized</b>: over {summary['oversized']:,} characters (~512 tokens).</li>
</ul>
<p class="note">Reproduce: <code>python compare.py</code> then <code>python report.py</code> inside
<code>Exercise_A_Chunking</code>.</p></div>
</main><div id="tip" role="tooltip"></div></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.hit').forEach(el=>{{
  el.addEventListener('mousemove',e=>{{tip.textContent=el.dataset.tip;tip.style.opacity=1;
    const x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8);tip.style.left=x+'px';tip.style.top=(e.clientY+14)+'px';}});
  el.addEventListener('mouseleave',()=>tip.style.opacity=0);
}});
</script></body></html>"""


def main():
    summary, chunks = load()
    out = RESULTS / 'report.html'
    out.write_text(build(summary, chunks), encoding='utf-8')
    print(f'Saved {out} ({out.stat().st_size // 1024} KB). Open it in a browser.')


if __name__ == '__main__':
    main()
