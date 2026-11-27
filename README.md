# Enterprise RAG: Chunking and Role-Based Security

This repository implements the Week 7 FDE homework. It is a retrieval system over 30 public Kubernetes documents. It compares chunking strategies, stores `BAAI/bge-small-en-v1.5` embeddings in PostgreSQL with pgvector, and enforces group-based document permissions with PostgreSQL **Row-Level Security inside the retrieval query**, so restricted chunks never reach the application or an LLM.

| Part | Where | Result |
|---|---|---|
| A: Chunking comparison | [`Exercise_A_Chunking/`](Exercise_A_Chunking/) | 4 methods on 30 docs. Recommended: structure-aware with a recursive size cap |
| B: Embeddings and pgvector | [`Exercise_BCDE_RAG_Security/`](Exercise_BCDE_RAG_Security/) | 30 documents, 949 chunks, `vector(384)`, ranked cosine search with full attribution |
| C: Role-based access (RLS) | `Exercise_BCDE_RAG_Security/sql/rls.sql` | 4 users. RLS is enabled and forced, and the filter runs inside the ranked query |
| D: Same question, different users | `evidence/exercise_d_results.md` | 4 questions × 4 users × top 5 = 80 results, all authorized |
| E: Negative tests and revocation | `evidence/exercise_e_security_tests.txt` | 16 of 16 checks pass, including revoke and restore without re-ingesting |

`Chunking_Lab/` and `Security_Lab/` are the course's sample labs. They are kept as references and are not part of this solution; the only change to them is that their default passwords were replaced with placeholders.

---

## 1. Setup and execution (Windows 11, PowerShell, Python 3.13, Docker Desktop)

**1. PostgreSQL with pgvector on port 5433.** Any PostgreSQL 16 or later with pgvector works. Choose your own password:

```powershell
docker run -d --name fde-pgvector -p 5433:5432 `
  -e POSTGRES_USER=<admin_user> -e POSTGRES_PASSWORD=<admin_password> `
  pgvector/pgvector:pg17
```

**2. Python environment.** Create one `.venv` at the repository root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r Exercise_A_Chunking\requirements.txt -r Exercise_BCDE_RAG_Security\requirements.txt
```

**3. Configuration.** Copy `Exercise_BCDE_RAG_Security\.env.example` to `.env` and replace the `CHANGE_ME` values. Use the admin login from step 1, keep `/postgres` at the end of the URL, and choose any reader password. `.env` is git-ignored.

**4. Run.** All commands use the root `.venv`.

```powershell
# Exercise A: chunking comparison (about 6 minutes; the semantic method embeds every sentence)
cd Exercise_A_Chunking
..\.venv\Scripts\python.exe compare.py        # writes results\summary.md and summary.json, plus the chunk files
..\.venv\Scripts\python.exe report.py         # writes results\report.html; open it in a browser

# Exercises B-E
cd ..\Exercise_BCDE_RAG_Security
..\.venv\Scripts\python.exe setup_db.py       # database k8s_rag, schema, RLS, reader role, 4 users
..\.venv\Scripts\python.exe ingest.py         # 30 docs -> 949 chunks -> embeddings (about 3 minutes on CPU)
..\.venv\Scripts\python.exe verify_db.py      # B: counts, 384 dimensions, metadata, reader privileges
..\.venv\Scripts\python.exe check_access.py   # C: what each identity can see through RLS
..\.venv\Scripts\python.exe search.py --user meena --question "What are recommended Kubernetes RBAC practices?"
..\.venv\Scripts\python.exe run_questions.py  # D: writes evidence\exercise_d_results.md and .json
..\.venv\Scripts\python.exe test_security.py  # E: writes evidence\exercise_e_security_tests.txt
```

Exercise B does not depend on Exercise A's outputs. `ingest.py` imports the cleaning and chunking code from `Exercise_A_Chunking` directly. Every script can be re-run safely: setup and ingestion upsert their data, and the tests restore any membership they change. The first run downloads `bge-small-en-v1.5` (about 130 MB). No API key is needed.

---

## 2. Dataset

- **Source:** [github.com/kubernetes/website](https://github.com/kubernetes/website), `content/en/docs/concepts/`, commit `06fb965bdd1b625352ed3d6af501b5fec1b425d4`.
- **License:** Kubernetes documentation © The Kubernetes Authors, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The files are unmodified copies; cleaning happens in memory during processing.
- **Access policy:** the department restrictions are fictional, created for this exercise only.
- **Files:** stored in `Exercise_A_Chunking/data/k8s/` in their original subfolders. `manifest.csv` records each file's ID, title, original repository path, public URL, category and permitted group.

| ID | Title | Path under `content/en/docs/concepts/` | Category | Group | Chunks |
|---|---|---|---|---|---|
| APP-001 | Deployments | `workloads/controllers/deployment.md` | application | APP_ENG | 86 |
| APP-002 | ReplicaSet | `workloads/controllers/replicaset.md` | application | APP_ENG | 31 |
| APP-003 | StatefulSets | `workloads/controllers/statefulset.md` | application | APP_ENG | 49 |
| APP-004 | DaemonSet | `workloads/controllers/daemonset.md` | application | APP_ENG | 20 |
| APP-005 | Jobs | `workloads/controllers/job.md` | application | APP_ENG | 102 |
| APP-006 | CronJob | `workloads/controllers/cron-jobs.md` | application | APP_ENG | 21 |
| APP-007 | Pods | `workloads/pods/_index.md` | application | APP_ENG | 40 |
| APP-008 | Pod Lifecycle | `workloads/pods/pod-lifecycle.md` | application | APP_ENG | 67 |
| APP-009 | Init Containers | `workloads/pods/init-containers.md` | application | APP_ENG | 22 |
| APP-010 | Horizontal Pod Autoscaling | `workloads/autoscaling/horizontal-pod-autoscale.md` | application | APP_ENG | 52 |
| PLAT-001 | Persistent Volumes | `storage/persistent-volumes.md` | platform | PLATFORM_ENG | 88 |
| PLAT-002 | Volumes | `storage/volumes.md` | platform | PLATFORM_ENG | 46 |
| PLAT-003 | Storage Classes | `storage/storage-classes.md` | platform | PLATFORM_ENG | 39 |
| PLAT-004 | Dynamic Volume Provisioning | `storage/dynamic-provisioning.md` | platform | PLATFORM_ENG | 7 |
| PLAT-005 | Ephemeral Volumes | `storage/ephemeral-volumes.md` | platform | PLATFORM_ENG | 19 |
| PLAT-006 | Projected Volumes | `storage/projected-volumes.md` | platform | PLATFORM_ENG | 19 |
| PLAT-007 | Volume Snapshots | `storage/volume-snapshots.md` | platform | PLATFORM_ENG | 23 |
| PLAT-008 | Volume Snapshot Classes | `storage/volume-snapshot-classes.md` | platform | PLATFORM_ENG | 8 |
| PLAT-009 | Storage Capacity | `storage/storage-capacity.md` | platform | PLATFORM_ENG | 8 |
| PLAT-010 | Local ephemeral storage | `storage/ephemeral-storage.md` | platform | PLATFORM_ENG | 17 |
| SEC-001 | Role Based Access Control Good Practices | `security/rbac-good-practices.md` | security | SECURITY_ENG | 24 |
| SEC-002 | Controlling Access to the Kubernetes API | `security/controlling-access.md` | security | SECURITY_ENG | 14 |
| SEC-003 | Good practices for Kubernetes Secrets | `security/secrets-good-practices.md` | security | SECURITY_ENG | 13 |
| SEC-004 | Pod Security Standards | `security/pod-security-standards.md` | security | SECURITY_ENG | 34 |
| SEC-005 | Service Accounts | `security/service-accounts.md` | security | SECURITY_ENG | 28 |
| OVR-001 | Overview | `overview/_index.md` | shared | SHARED | 15 |
| OVR-002 | Kubernetes Components | `overview/components.md` | shared | SHARED | 6 |
| OVR-003 | The Kubernetes API | `overview/kubernetes-api.md` | shared | SHARED | 25 |
| OVR-004 | Objects In Kubernetes | `overview/working-with-objects/_index.md` | shared | SHARED | 13 |
| OVR-005 | Namespaces | `overview/working-with-objects/namespaces.md` | shared | SHARED | 13 |

Each document's public URL is `https://kubernetes.io/docs/concepts/<path without .md or _index.md>/` and is stored with every chunk.

---

## 3. Exercise A: chunking comparison

The full write-up is in [`Exercise_A_Chunking/README.md`](Exercise_A_Chunking/README.md), and the interactive report is `Exercise_A_Chunking/results/report.html`.

**Cleaning before chunking**, applied the same way for every method: strip the YAML front matter and HTML comments; replace Hugo glossary tooltips with their text; replace `code_sample` tags with a `[code sample: file]` placeholder; drop all other shortcodes. Headings, lists and code blocks are kept. The 30 files go from 607,566 to 577,827 characters.

Results on all 30 documents. Sizes are in characters; "oversized" means over 2,000 characters, about 512 tokens, which is where `bge-small-en-v1.5` truncates its input.

| Method | Settings | Chunks | Avg | Min | Max | Overlap | Heading metadata | Starts mid-sentence | Broken code block | Tiny <100 | Oversized | Runtime |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Recursive | 1000 chars, 100 overlap | 753 | 784 | 3 | 1,000 | 100 | 0% | 2.8% | 1.3% | 0.4% | 0% | <1 s |
| Structure-aware | split on H1–H4 headings | 524 | 1,101 | 76 | 12,472 | 0 | 100% | 0% | 0% | 0.8% | 12.8% | <1 s |
| Semantic | bge-small, 95th percentile | 221 | 2,604 | 2 | 13,240 | 0 | 0% | 0.5% | 0% | 5.4% | **49.8%** | 333 s |
| **Structure + recursive cap** | H1–H4, then 1000 cap / 100 overlap | 949 | 615 | 3 | 1,000 | 100 | **100%** | 2.1% | 1.1% | 1.8% | **0%** | <1 s |

Fixed-size chunking was not run; the assignment requires three of the four methods.

**Boundary examples** (real chunks; more in `report.html`):
- ✕ **Recursive:** APP-003 chunk 0 ends with the line `## Limitations`, and the limitations list starts in the next chunk without its heading.
- ✕ **Structure-aware:** the SEC-004 "Baseline" section is one 12,472-character chunk, so more than 80% of it is never embedded.
- ✕ **Semantic:** APP-008 chunk 8 is just `1.`, because the sentence splitter treats a list number as a sentence end. APP-010 chunk 0 is 13,240 characters.
- ✓ **Structure + cap:** a long `Deployments > Creating a Deployment` section is split at a sentence end, and both pieces keep the heading path.
- ✕ **Structure + cap:** a heading with a single sentence becomes an 86-character chunk.

**Recommendation: structure-aware chunking with a recursive size cap.** Technical documentation is a hierarchy of sections that each answer one question. Splitting at headings first keeps one topic per chunk and gives every chunk a citable heading path, such as `Deployments > Creating a Deployment`. That makes results traceable to a file and heading, which Exercise B requires. The 1,000-character cap keeps every chunk inside the embedding window. This method has the best boundary scores of the size-capped methods and needs no model at ingestion time. Ingestion uses exactly this chunker.

**A finding along the way:** LangChain's `MarkdownHeaderTextSplitter` removes all blank lines. `deployment.md` had 250 paragraph breaks and its chunks had 0, which forced the size cap to cut inside sentences: 15.4% of chunks started mid-sentence and 7.1% had broken code blocks. A small heading splitter that keeps the text intact brought those to 2.1% and 1.1%.

---

## 4. Exercise B: embeddings and pgvector storage

`ingest.py` runs in one transaction. It reads `manifest.csv` and the raw `.md` files, cleans and chunks them (structure + recursive cap), and embeds each chunk with `bge-small-en-v1.5` as `heading path + "\n\n" + text`. It then upserts `rag.documents`, `rag.document_acl` and `rag.chunks`. Queries are embedded with the BGE retrieval instruction ("Represent this sentence for searching relevant passages: …").

**Schema** (`sql/schema.sql`, schema `rag`):

| Table | Columns | Purpose |
|---|---|---|
| `documents` | `document_id` PK, `title`, `source_url`, `file_path`, `access_category` (CHECK application/platform/security/shared), `content_sha256`, `chunk_strategy`, `ingested_at` | One row per source document |
| `document_acl` | (`document_id`, `group_name`) PK | Which groups may read a document |
| `users` / `user_groups` | `user_id`, `display_name` / (`user_id`, `group_name`) PK | Demo identities and their group membership |
| `chunks` | `chunk_id`, `document_id` FK, `chunk_no`, `title`, `source_url`, `access_category`, `heading_path`, `chunk_text`, `char_count`, `embedding vector(384)`, UNIQUE (`document_id`, `chunk_no`) | One row per chunk. Title and URL are copied onto each chunk so a result can be attributed from this table alone, the only one the reader can query |

`verify_db.py` confirms 30 documents and 949 chunks, all with 384 dimensions. Every document has an ACL entry and chunks; every chunk has a URL and heading; there are no gaps in `chunk_no` and no chunk over 1,000 characters.

**Retrieval query** (`search.py`, run as the reader role). `<=>` is pgvector's cosine distance: 0 means the same direction, and lower is closer.

```sql
SELECT document_id, chunk_no, title, heading_path, source_url, access_category,
       (embedding <=> $query::vector) AS cosine_distance, chunk_text
FROM rag.chunks
ORDER BY embedding <=> $query::vector
LIMIT 5;
```

Example output for the shared question:

```
#1  distance 0.1201  OVR-002 chunk 1  [shared]
    Kubernetes Components > Core Components
    https://kubernetes.io/docs/concepts/overview/components/
```

There is deliberately no approximate (HNSW or IVFFlat) index. An exact scan of 949 rows takes milliseconds, and an approximate index combined with RLS can return fewer than k rows (see Limitations).

---

## 5. Exercise C: group authorization with PostgreSQL RLS

| Employee | Groups | May retrieve | Visible docs / chunks |
|---|---|---|---|
| Priya | APP_ENG, SHARED | Application + shared | 15 / 562 |
| Arjun | PLATFORM_ENG, SHARED | Platform + shared | 15 / 346 |
| Meena | SECURITY_ENG, SHARED | Security + shared | 10 / 185 |
| Divya | APP_ENG, SECURITY_ENG, SHARED | Both departments + shared | 20 / 675 |
| Unknown or no identity | none | nothing | 0 / 0 |

These counts are measured through RLS by `check_access.py`; see `evidence/exercise_c_access_matrix.txt`.

**The policy** (`sql/rls.sql`):

```sql
CREATE FUNCTION rag.allowed_document_ids() RETURNS SETOF text
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, rag AS $$
    SELECT DISTINCT a.document_id
    FROM rag.document_acl a JOIN rag.user_groups ug ON ug.group_name = a.group_name
    WHERE ug.user_id = nullif(current_setting('app.user_id', true), '')   -- unset -> matches nobody
$$;

ALTER TABLE rag.chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE rag.chunks FORCE  ROW LEVEL SECURITY;
CREATE POLICY chunks_visible_to_user_groups ON rag.chunks FOR SELECT
    USING (document_id IN (SELECT rag.allowed_document_ids()));
```

- A chunk is visible only if its document shares a group with the current identity. Access is denied by default: an unknown or empty `app.user_id` matches nothing.
- The function is `SECURITY DEFINER`, so the policy can read the ACL and membership tables while the reader role has **no** privileges on them. Its `search_path` is pinned so it cannot be hijacked.
- **Enforcement happens inside the retrieval query, not after it.** The query plan shows the policy as a filter on the table scan, below the distance sort and the `LIMIT`:
  `Limit → Sort (embedding <=> q) → Seq Scan on chunks  Filter: document_id = ANY (hashed SubPlan allowed_document_ids())`.
  Unauthorized rows are never ranked, returned or sent to the application.
- Permissions live in `document_acl` and `user_groups`, separate from the vectors, so access changes take effect on the next query without re-embedding.

**Database roles:**

| Role | Used by | Privileges |
|---|---|---|
| Admin (owner, superuser in this demo) | `setup_db.py`, `ingest.py`, and the membership changes in the tests | Everything; bypasses RLS. **Never used for retrieval** |
| `k8s_rag_reader` | `search.py` and every read in the tests (the backend's retrieval connection) | `CONNECT`; `SELECT` on `rag.chunks` only, filtered by RLS; `EXECUTE` on `allowed_document_ids()`. Created with `NOSUPERUSER NOBYPASSRLS`. No access to `documents`, `document_acl`, `users` or `user_groups` |

**Trust boundary.** The backend is trusted to authenticate the user. On each request it sets the verified identity with `set_config('app.user_id', <user>, true)`, where `true` limits the setting to the current transaction so it cannot leak into the next query on the connection. The **database** then decides which rows exist for that identity. The application never filters results, and the LLM only ever receives rows the database has already authorized. In this local demo, `--user` stands in for that verified login. Anyone who held the reader password could set any `app.user_id` and impersonate a user, so only the trusted backend may hold the reader credentials, and admin credentials are never given to the retrieval path.

---

## 6. Exercise D: role-by-role retrieval results

Each question was run as each user with k = 5, through the reader role with RLS. The full tables, with rank, document ID, chunk, heading, cosine distance, URL and an authorized flag for all 80 results, are in [`evidence/exercise_d_results.md`](Exercise_BCDE_RAG_Security/evidence/exercise_d_results.md) and `.json`. "Authorized" is checked independently of the database: the document's groups in `manifest.csv` are compared with the user's groups in `users.json`.

Top result per user (document, cosine distance):

| Question | Area | Expected | No-RLS baseline | Priya | Arjun | Meena | Divya |
|---|---|---|---|---|---|---|---|
| How does a Kubernetes Deployment manage application replicas? | App | [APP-001](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | APP-001 (0.154) | **APP-001** (0.154) | OVR-004 (0.215) | OVR-004 (0.215) | **APP-001** (0.154) |
| What are PersistentVolumes and PersistentVolumeClaims? | Platform | [PLAT-001](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) | PLAT-001 (0.182) | APP-003 (0.228) | **PLAT-001** (0.182) | SEC-001 (0.305) | APP-003 (0.228) |
| What are recommended Kubernetes RBAC practices? | Security | [SEC-001](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | SEC-001 (0.155) | OVR-001 (0.284) | OVR-001 (0.284) | **SEC-001** (0.155) | **SEC-001** (0.155) |
| What are the main Kubernetes components? | Shared | [OVR-002](https://kubernetes.io/docs/concepts/overview/components/) | OVR-002 (0.120) | **OVR-002** (0.120) | **OVR-002** (0.120) | **OVR-002** (0.120) | **OVR-002** (0.120) |

**All 80 returned results were authorized; none were unauthorized.**

- A restricted answer document reaches only its own group. Divya, who belongs to two departments, gets Priya's answer for Q1 and Meena's for Q3. The shared Q4 answer is the same for everyone.
- Users without access get the nearest content they *are* allowed to read. These matches are visibly weaker (0.215 to 0.305, against 0.12 to 0.18 for the right document), for example Priya's StatefulSets PVC sections for Q2 and Meena's "Persistent volume creation" section of the RBAC page.
- The "no-RLS baseline" column shows the same query run with the admin login, which bypasses RLS. It is recorded as evidence of what RLS removed and is never used for retrieval.

---

## 7. Exercise E: negative tests and revocation

`test_security.py` runs 16 checks and saves the output to [`evidence/exercise_e_security_tests.txt`](Exercise_BCDE_RAG_Security/evidence/exercise_e_security_tests.txt). All reads use the reader role with RLS. Only the membership change uses the admin login, acting as an identity administrator. The restricted document is SEC-001, readable by SECURITY_ENG only, and the question is the RBAC one.

| Requirement | Evidence |
|---|---|
| An authorized user retrieves a restricted document | Meena's #1 result is SEC-001 chunk 0 (0.155); 24 SEC-001 chunks are visible |
| An unauthorized user cannot retrieve it | Priya and Arjun get OVR-001 / APP-007 results (0.284 and further); 0 SEC-001 chunks visible |
| Revocation removes access immediately, without re-ingesting | Divya gets SEC-001 first. After `DELETE FROM rag.user_groups` removes her SECURITY_ENG membership, the next query has no SEC-001 and 0 SEC-001 chunks, while she can still read APP-001 (86 chunks). The stored data is identical before and after: 949 chunks, SEC-001 chunk IDs 1714–1737, the same md5 of the embeddings and the same `ingested_at` |
| An unknown identity cannot read protected chunks | `mallory` (not a user) and an empty identity: 0 search results, 0 of 949 chunks visible |
| Restoring membership brings access back | After re-inserting the membership, Divya gets SEC-001 first again with identical chunk IDs |
| *Extra:* the reader cannot bypass RLS | Denied reading `document_acl` and `user_groups`, adding itself to SECURITY_ENG, relabeling a chunk, and disabling RLS ("must be owner of table chunks") |

The revoked membership is restored in a `finally` block, so the test always leaves the database in its normal state.

---

## 8. Known limitations and proposed improvements

- **Simulated identity.** `--user` and `app.user_id` stand in for authentication. Production should take the identity from a verified token (OIDC or JWT) in the backend, or map each user to their own database role and use `current_user`, so that holding the reader password does not allow impersonation.
- **Admin is a superuser.** This is convenient locally. Production should use a non-superuser owner role for migrations and ingestion, and a separate identity-admin role that can only change `user_groups`.
- **Exact search only.** An approximate index (HNSW or IVFFlat) combined with RLS filters rows *after* the index returns its candidates, so a restricted user may get fewer than k results. At scale, use pgvector 0.8 iterative index scans (`hnsw.iterative_scan`), partition by access group, or raise `ef_search`.
- **No relevance cutoff.** Unauthorized users receive weaker but authorized matches (distance up to 0.305). A distance threshold plus an "I don't have an authorized source for that" answer would avoid answering from weak context.
- **Chunking.** Sizes are measured in characters, not tokens. 1.8% of chunks are under 100 characters and could be merged into the next section. HTML tables (SEC-004) are embedded as raw HTML. Some headings keep Hugo anchor IDs such as `{#least-privilege-secrets}`. The YAML behind `[code sample: …]` is not in the dataset. "What's next" link lists sometimes rank in the top 5 and could be excluded.
- **Copied metadata.** Title and URL are copied onto each chunk to keep the reader confined to one table, so a title change requires re-running `ingest.py`. That is cheap here because it is idempotent.
- **Evaluation.** Retrieval quality is shown with 4 questions. A labelled question set with hit-rate and MRR per chunking method would make the chunking comparison stronger.

---

## 9. Reflection

**1. Is semantic chunking always better than recursive or structure-aware chunking?**
No. On this corpus it was the worst of the three. With no size cap, 49.8% of its chunks exceed bge-small's 512-token window, so most of their text is never embedded; the largest chunk is 13,240 characters. 5.4% of its chunks are fragments, such as a chunk that is just `1.`, because its sentence splitter breaks on list numbers. It keeps no heading metadata, so results cannot cite a section. It took 333 s for 30 files, against under 1 s for the others, because it embeds every sentence. Kubernetes authors already mark topic changes with headings, which is the signal semantic chunking tries to estimate from embeddings. Structure-aware chunking with a recursive cap reads that signal directly: it has 100% heading metadata, 0% oversized chunks and the fewest bad cuts. Semantic chunking is more useful for unstructured text such as transcripts or emails, where no headings exist, and even there it needs a size cap.

**2. If the most semantically relevant document is restricted, what should the retriever return?**
Only content the user is authorized to read. It must behave as if the restricted document did not exist: no snippet, no title, no hint, and no "there is a better document you can't see", because even the existence of a document can be sensitive. Our system does this: for the RBAC question, Priya gets OVR-001 at 0.284 instead of SEC-001 at 0.155. Those fallback results are weaker, so the retriever should also apply a relevance threshold. If no authorized chunk is close enough, the assistant should say it has no authorized source for the question, and possibly point the user to an access-request process, rather than let the LLM build an answer from loosely related text. The permission check must happen before ranking and truncation; filtering a top-k list afterwards can leave the user with nothing.

**3. Why must document permissions be enforced by the retrieval system instead of asking an LLM to respect them?**
Once restricted text is in the prompt, it has already been disclosed. An instruction such as "don't reveal Security documents" can be bypassed by prompt injection, by asking for a summary, translation or paraphrase, or by a document that itself contains instructions. The model can also simply make mistakes, and LLM behaviour is probabilistic, so it cannot be tested or audited like a rule. A database policy is deterministic and testable: Exercise E checks it, and every query goes through it. It cannot be argued with, it applies to every client (search, chat, API or a developer's script) because it lives in the data layer, and a revocation takes effect on the next query. The safe design is the one used here: the LLM never sees a chunk the database has not already authorized for the verified user. Enforcing in the database rather than in application code also means a forgotten `WHERE` clause or a new code path cannot leak data.
