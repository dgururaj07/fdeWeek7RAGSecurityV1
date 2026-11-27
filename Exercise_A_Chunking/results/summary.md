# Exercise A: chunking comparison (30 Kubernetes docs)

| Method | Settings | Chunks | Avg | Median | Min | Max | Overlap | Dup. text % | Heading metadata % | Starts at heading % | Starts mid-sentence % | Broken code block % | Tiny <100 % | Oversized >2000 % | Runtime s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| recursive | 1000 chars, 100 overlap | 753 | 784 | 855 | 3 | 1000 | 100 | 2.2 | 0.0 | 25.1 | 2.8 | 1.3 | 0.4 | 0.0 | 0.0 |
| structure | split on H1-H4, no size cap | 524 | 1101 | 732 | 76 | 12472 | 0 | -0.2 | 100.0 | 94.3 | 0.0 | 0.0 | 0.8 | 12.8 | 0.0 |
| semantic | bge-small, 95th percentile breakpoint | 221 | 2604 | 1949 | 2 | 13240 | 0 | -0.4 | 0.0 | 7.2 | 0.5 | 0.0 | 5.4 | 49.8 | 332.8 |
| structure_recursive | H1-H4, then 1000-char cap, 100 overlap | 949 | 615 | 637 | 3 | 1000 | 100 | 1.0 | 100.0 | 52.3 | 2.1 | 1.1 | 1.8 | 0.0 | 0.0 |

Sizes are in characters of cleaned Markdown (not tokens). All methods chunk the same
30 cleaned documents (577,827 characters).

| Metric | Meaning |
|---|---|
| Overlap | Configured characters repeated between neighbouring chunks |
| Dup. text % | Measured: total chunk chars vs. source chars. >0 = repeated text from overlap; <0 = whitespace dropped at boundaries |
| Heading metadata % | Chunks that carry their heading path (e.g. `Deployments > Use Case`) as metadata |
| Starts at heading % | Chunks whose text begins with a `#` heading line |
| Starts mid-sentence % | Chunks that begin with a lowercase letter or `, ; )`, i.e. the cut fell inside a sentence |
| Broken code block % | Chunks with an odd number of ``` fences, i.e. a code/YAML block was cut in two |
| Tiny <100 % | Chunks too small to answer a question on their own |
| Oversized >2000 % | Chunks over ~500 tokens; bge-small-en-v1.5 truncates input after 512 tokens, so the tail is never embedded |
