# Exercise A: Ingest and compare chunking strategies

This folder compares three chunking methods (recursive, Markdown structure-aware, semantic) and one hybrid (structure-aware with a recursive size cap) on the same 30 Kubernetes documents. It recommends the hybrid for technical documentation.

Open **[results/report.html](results/report.html)** in a browser for the full comparison. It has the table, chunk-size charts and real boundary examples, and needs no server or internet connection.

## Contents

| File | Purpose |
|---|---|
| `data/k8s/` | The 30 raw Markdown files in their original subfolders, plus `SOURCE.txt` (kubernetes/website, commit `06fb965`, CC BY 4.0) |
| `data/manifest.csv` | `document_id, title, file_path, source_url, access_category, permitted_groups` for each file |
| `clean.py` | Removes Hugo website markup so every method chunks the same text |
| `chunkers.py` | The four chunking methods |
| `compare.py` | Runs every method on all 30 files and computes the metrics |
| `report.py` | Builds `results/report.html` from the `compare.py` output |
| `results/summary.md`, `results/summary.json` | The comparison table, written by `compare.py` |
| `results/all_files/<method>.json` | Every chunk, tagged with its `document_id`. Git-ignored; regenerate with `compare.py` |

## How to run

The commands use Windows PowerShell and assume Python 3.13 with the `.venv` at the repository root.

```powershell
.\.venv\Scripts\python.exe -m pip install -r Exercise_A_Chunking\requirements.txt
cd Exercise_A_Chunking
..\.venv\Scripts\python.exe clean.py      # raw vs cleaned deployment.md; residual-shortcode check on all 30 files
..\.venv\Scripts\python.exe chunkers.py   # every method on deployment.md (optional: --save results\step3_deployment)
..\.venv\Scripts\python.exe compare.py    # all 30 files; about 6 minutes, almost all of it the semantic method
..\.venv\Scripts\python.exe report.py     # writes results\report.html
```

The semantic method downloads `BAAI/bge-small-en-v1.5` (about 130 MB) from Hugging Face on its first run. No API key is needed.

## Method

**Cleaning (`clean.py`).** The same rules apply to every method:

- Strip the YAML front matter and HTML comments.
- Replace `{{< glossary_tooltip text="Pods" ... >}}` with `Pods`, or with the `term_id` when no `text` is given.
- Replace `{{% heading "whatsnext" %}}` with "What's next".
- Replace `{{% code_sample file="X" %}}` with `[code sample: X]`. The YAML it points to is not part of the dataset.
- Drop all other shortcodes.

Headings, lists and code blocks are kept. Cleaning reduces the 30 files from 607,566 to 577,827 characters. The raw files are never modified.

**Settings.** Sizes are counted in characters, not tokens.

| Method | Settings |
|---|---|
| Recursive | `RecursiveCharacterTextSplitter`, 1000 characters, 100 overlap, separators `\n\n` → `\n` → `. ` → space |
| Structure-aware | Split at H1–H4 headings, ignoring `#` lines inside code fences. One chunk per section, no size cap. Each chunk keeps its heading path, for example `Deployments > Use Case` |
| Semantic | LangChain `SemanticChunker` with `BAAI/bge-small-en-v1.5` embeddings and a 95th-percentile breakpoint, no size cap |
| Structure + recursive cap | Structure-aware first, then sections over 1000 characters are split recursively with 100 overlap. Every piece keeps its section's heading path |

Fixed-size chunking was not run. The assignment requires three of the four methods.

## Results (30 documents, 577,827 characters)

| Method | Chunks | Avg | Median | Min | Max | Overlap | Heading metadata | Starts mid-sentence | Broken code block | Tiny <100 | Oversized >2000 | Runtime |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Recursive | 753 | 784 | 855 | 3 | 1,000 | 100 | 0% | 2.8% | 1.3% | 0.4% | 0% | <1 s |
| Structure-aware | 524 | 1,101 | 732 | 76 | 12,472 | 0 | 100% | 0% | 0% | 0.8% | 12.8% | <1 s |
| Semantic | 221 | 2,604 | 1,949 | 2 | 13,240 | 0 | 0% | 0.5% | 0% | 5.4% | **49.8%** | **333 s** |
| **Structure + recursive cap** | 949 | 615 | 637 | 3 | 1,000 | 100 | **100%** | 2.1% | 1.1% | 1.8% | **0%** | <1 s |

The metrics are defined as follows:

- **Heading metadata**: the chunk carries its heading path.
- **Starts mid-sentence**: the chunk begins with a lowercase letter or `, ; )`.
- **Broken code block**: the chunk contains an odd number of ```` ``` ```` fences.
- **Oversized >2000**: the chunk is longer than about 500 tokens. `bge-small-en-v1.5` truncates input after 512 tokens, so the rest of the chunk is never embedded.

The full table, including median, measured duplicated text % and "starts at heading %", is in `results/summary.md`.

## Boundary examples

All examples are real chunks from the run. `report.html` shows each one next to its neighbouring chunk.

| Method | Good or poor | Example |
|---|---|---|
| Recursive | ✕ Poor | APP-003 (StatefulSets) chunk 0 ends with the line `## Limitations`. The list of limitations starts in chunk 1, which has no heading, so neither chunk is a complete answer. |
| Recursive | ✕ Poor | APP-001 (Deployments) chunks 16 and 17 split the `kubectl describe deployments` output in the middle of its `Conditions` table. |
| Recursive | ✓ Good | OVR-002 (Components) chunk 0 ends after the control-plane list, and chunk 1 starts at `### Node Components`. The cut is clean only because of where the 1000-character limit happened to fall. |
| Structure-aware | ✕ Poor | SEC-004 `Pod Security Standards > Profile Details > Baseline` is one chunk of 12,472 characters, mostly an HTML table. More than 80% of it falls outside the embedding window. |
| Structure-aware | ✓ Good | OVR-002 `... > Control Plane Components` and `... > Node Components` are separate chunks that start exactly at their headings and carry their paths. |
| Semantic | ✕ Poor | APP-008 chunk 8 is the 2-character text `1.`. The sentence splitter treats a numbered-list marker as a sentence end. |
| Semantic | ✕ Poor | APP-010 (Horizontal Pod Autoscaling) chunk 0 is 13,240 characters, because a long run of similar sentences never triggers a breakpoint. |
| Structure + cap | ✓ Good | APP-001 `Deployments > Creating a Deployment` is longer than 1000 characters. It is split at a sentence end, and both pieces keep the same heading path. |
| Structure + cap | ✕ Poor | APP-001 chunk 34 is an 86-character section (a heading plus one sentence), which carries little meaning on its own. |

## Finding: the LangChain header splitter removed paragraph breaks

The first version used LangChain's `MarkdownHeaderTextSplitter`. It removes every blank line from a section: `deployment.md` had 250 paragraph breaks, and its structure chunks had none. Without paragraph breaks, the size cap in the hybrid method had to cut inside sentences and code blocks. That run measured 15.4% of chunks starting mid-sentence and 7.1% with a broken code block. `chunkers.py` now uses a small heading splitter that keeps the section text unchanged, and those rates dropped to 2.1% and 1.1%. Check what a library does to the text before relying on it.

## Recommendation

**Use structure-aware chunking with a recursive size cap** for technical documentation. This is the strategy used for ingestion in Exercises B to E.

- **One topic per chunk, and every chunk can be cited.** The Kubernetes docs are a hierarchy of sections, and each section answers one question. Splitting at headings first means a chunk never mixes two sections. Every chunk keeps a heading path, which Exercise B needs so results can be traced to a file and heading. Plain recursive chunking has 0% heading metadata.
- **Every chunk fits in the embedding model.** The 1000-character cap gives 0% oversized chunks, compared with 12.8% for structure-aware alone and 49.8% for semantic.
- **Clean cuts.** It has the lowest rates of mid-sentence starts (2.1%) and broken code blocks (1.1%) among the size-capped methods.
- **Cheap and deterministic.** It runs in under a second with no model at ingestion time. Semantic chunking took 333 s for 30 files.

Semantic chunking is not better on this corpus. The authors' headings already mark the topic changes it tries to detect, and without a size cap it produces both oversized chunks and fragments.

## Limitations and possible improvements

- **Sizes are measured in characters.** The tokens-per-character ratio varies, especially for code. Measuring with the `bge-small-en-v1.5` tokenizer would be more exact.
- **Tiny chunks.** 1.8% of hybrid chunks are under 100 characters, mostly short sections. Merging a section under about 200 characters into the next section would remove most of them.
- **HTML tables.** Some pages contain HTML tables (SEC-004). These are chunked as raw HTML; converting them to Markdown or text first would embed better.
- **Missing code samples.** The YAML behind `[code sample: …]` placeholders is not in the dataset, so those examples are not searchable.
- **Proxy metrics.** The boundary metrics are heuristics. Retrieval quality per method, such as hit rate on a set of test questions, would be stronger evidence.
