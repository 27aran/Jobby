# Jobby
 
**RAG-based job matching assistant.** Jobby fetches current job postings from the German Federal Employment Agency (Bundesagentur für Arbeit), extracts the requirements of each posting with an LLM, and checks every single requirement against the user's own CV, backed by verbatim quotes as evidence. The result is a fit score per job and a ranked overview.
 
Everything runs **locally**: embeddings, vector search and the LLM (via Ollama). The CV never leaves the machine.
 
> 🚧 Work in progress – a learning and portfolio project.
 
---

![Main page of Jobby](/assets/Screenshot.png)

 
## What it does
 
1. **Fetch jobs** from the Bundesagentur für Arbeit job search API, store only new postings in SQLite and download details only for those.
2. **Index the CV**: load PDF/text documents, split them into sections and individual positions, embed them with `bge-m3` and store them in Qdrant.
3. **Extract requirements** from each job description with a local LLM using structured output (fixed JSON schema, temperature 0).
4. **Match each requirement** against the CV:
   - retrieve the top-3 most similar CV chunks (vector search),
   - let the LLM judge whether the chunks actually prove the requirement (0 = not, 1 = partially, 2 = fully satisfied),
   - **verify every quote** the LLM gives against the original chunk text to catch hallucinated evidence.
5. **Score each job** (weighted: must-have requirements count more than nice-to-haves, soft skills are excluded) and list jobs sorted by fit.
6. **Evaluate** the matching against a manually labeled dataset.
7. **Web app** (FastAPI + React): ranked job list, requirement-level verdicts with the CV sections used as evidence, bookmarks, and buttons to search, match and switch the CV, with live progress for every long-running step.
8. **Switch the CV**: only one CV is active at a time, and a new CV is treated as a new person. Switching backs up the database, deletes all jobs (with their requirements, scores and bookmarks), empties the vector index and indexes the new CV.
9. **One search, one list**: a new search replaces the job list. Jobs from earlier searches are removed after the new search succeeded; bookmarked jobs stay.
 
Writing cover letters is intentionally **out of scope**: the system finds and assesses jobs, the application itself is written by the user.
 
---
 
## Architecture
 
```
                ┌───────────────────────────┐
                │ Bundesagentur für Arbeit  │
                │ Jobsuche API              │
                └─────────────┬─────────────┘
                              │ search + details
                              ▼
┌──────────────┐      ┌───────────────┐
│ CV (PDF/MD)  │      │    SQLite     │  jobs, requirements, results, scores
└──────┬───────┘      └───────┬───────┘
       │ load, chunk          │ job descriptions
       ▼                      ▼
┌──────────────┐      ┌────────────────────────┐
│  bge-m3      │      │ LLM: extract           │
│  embeddings  │      │ requirements (schema)  │
└──────┬───────┘      └───────────┬────────────┘
       ▼                          │ one requirement at a time
┌──────────────┐   top-3 chunks   ▼
│   Qdrant     │ ───────────► ┌────────────────────────┐
│ (local mode) │              │ LLM: judge requirement │
└──────────────┘              │ + verbatim quote       │
                              └───────────┬────────────┘
                                          ▼
                              ┌────────────────────────┐
                              │ quote verification     │
                              │ (code, not the LLM)    │
                              └───────────┬────────────┘
                                          ▼
                              score per job → ranked list
```
 
---
 
## Tech stack
 
| Area | Tools |
|---|---|
| Language | Python 3.11 |
| Job data | Bundesagentur für Arbeit Jobsuche API (`requests`) |
| Storage | SQLite |
| Documents | `pypdf` |
| Embeddings | `sentence-transformers`, `BAAI/bge-m3` |
| Vector database | Qdrant (local mode) |
| LLM | Ollama (`qwen3.5:4b`, local); OpenRouter supported as an alternative provider |
| Structured output | Pydantic schemas |
| Evaluation | `scikit-learn` metrics |
| API | FastAPI, uvicorn |
| Frontend | React, TypeScript, Vite, `lucide-react` icons, Archivo (bundled locally) |
| Tests | `pytest` |
 
---
 
## Project structure
 
```
Jobby/
├── src/jobby/
│   ├── config.py          # settings from .env (provider, models, paths)
│   ├── models.py          # dataclasses: Job, Document, Chunk, StoredRequirement, ...
│   ├── cli.py             # pipelines: fetch_new_jobs, match_new_jobs, switch_cv
│   ├── api.py             # FastAPI server for the web frontend
│   ├── sources/
│   │   └── arbeitsagentur.py   # API client: search, details, mapping
│   ├── storage/
│   │   └── db.py          # SQLite schema and queries
│   ├── rag/
│   │   ├── ingest.py      # load documents
│   │   ├── chunk.py       # section- and position-based chunking
│   │   ├── embed.py       # embeddings (query vs. document)
│   │   ├── store.py       # Qdrant indexing
│   │   └── retrieval.py   # search_profile
│   ├── generation/
│   │   ├── llm.py         # provider-agnostic LLM layer (Ollama, OpenRouter)
│   │   └── prompting.py   # prompts and output schemas
│   └── matching/
│       ├── extraction.py  # extract_requirements
│       ├── check.py       # check_requirement (+ quote verification)
│       └── score.py       # compute_score
├── frontend/              # web UI (React, TypeScript, Vite)
├── evals/                 # labeling export, evaluation, experiments, results
├── tests/
├── profile/               # own CV and documents (not committed)
└── data/                  # SQLite database and Qdrant index (not committed)
```
 
---
 
## Setup
 
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
```
 
Install [Ollama](https://ollama.com) and pull a model:
 
```bash
ollama pull qwen3.5:4b
```
 
Copy `.env.example` to `.env` and adjust it, for example:
 
```
LLM_PROVIDER=ollama
LLM_MODEL=qwen3.5:4b
EMBEDDING_MODEL=BAAI/bge-m3
DB_PATH=data/jobby.db
QDRANT_PATH=data/qdrant
PROFILE_DIR=profile
```
 
Put your CV (PDF, TXT or MD) into `profile/`.
 
## Usage

### Web app

```bash
# terminal 1: API (port 8000)
uvicorn jobby.api:app --port 8000

# terminal 2: frontend (http://localhost:5173), first time: npm install
cd frontend
npm run dev
```

In the browser:

- **Dokumente**: upload your CV. Switching the CV asks for confirmation, backs up `data/jobby.db` to `data/backups/`, moves the old file to `data/cv_archive/`, deletes all jobs and re-indexes the new CV. Afterwards, start a new search for that CV.
- **Für dich**: start a job search (the search summary at the right of the filter bar; it replaces the current list, bookmarks stay), then "Jetzt abgleichen". Progress shows live: the rule under the headline fills up and each requirement box fills in as the LLM judges it.
- Open a job to see every requirement with its verdict, the reason and the CV sections used as evidence. Bookmark jobs to collect them under **Gemerkt**.

For a single server, build the frontend once (`cd frontend && npm run build`); `uvicorn jobby.api:app` then also serves the UI at http://localhost:8000.

Qdrant runs in local mode and locks `data/qdrant`, so stop the API before running the Python functions below in another process.

### Python

```bash
python -c "from jobby.cli import fetch_new_jobs; fetch_new_jobs('AI Engineer', 'Stuttgart', 30, 25)"
python -c "from jobby.cli import match_new_jobs; match_new_jobs()"
python -c "from jobby.cli import switch_cv; switch_cv()"   # after replacing the file in profile/
```
 
Matching runs fully on the local machine. On a CPU-only laptop, one job with about ten requirements takes roughly one to two minutes.
 
---
 
## Design decisions
 
- **Local first.** CV data is personal data. Embeddings, vector search and the LLM all run locally, so nothing is sent to a third party by default.
- **Local LLM via Ollama.** Extraction and matching call Ollama with a Pydantic JSON schema as `format`; an OpenRouter client in `llm.py` is experimental and not yet wired into the pipeline.- **Structured output instead of free text.** Every LLM call returns JSON that is validated against a Pydantic schema. Fields without defaults are required, so the model cannot silently omit them.
- **Temperature 0.** Requirement extraction must be reproducible; at higher temperatures the same posting produced different requirements.
- **Query vs. document embeddings.** Requirements are embedded as queries, CV chunks as documents.
- **Chunking by CV structure.** Chunks follow section headings and individual positions/projects; each chunk is prefixed with its section heading for context. Deterministic chunk IDs (UUIDv5 of source + text) make re-indexing idempotent.
- **Vector search alone cannot say "no match".** It always returns the nearest chunks, even if none fits (a requirement like "SAP experience" scored as similar as a real match). The LLM is therefore used as a judge on top of retrieval.
- **Don't trust, verify.** The LLM must return a verbatim quote for every claim. The code checks that the quote really appears in the referenced chunk; otherwise the claim is discarded.
- **Weighted score.** Must-have requirements weigh 3, nice-to-haves 2. Soft skills are not scored because they can hardly be proven from a CV.
- **Fail loudly.** API errors raise exceptions instead of returning empty results; database inserts only ignore duplicate keys (`ON CONFLICT DO NOTHING`), not other constraint violations.
- **Safe CV switch.** Switching the CV deletes all jobs, so it always asks for confirmation (terminal prompt in `switch_cv()`, a dialog in the web app), makes a timestamped backup of the database first and deletes jobs and requirements in one transaction. The new file is read and chunked before anything is changed, so an unreadable file aborts without side effects.
- **Empty the index point by point.** Qdrant's `delete_collection` in local mode removes the folder with `ignore_errors=True`; on Windows the still-open `storage.sqlite` survives, and a re-created collection silently loads the old CV's chunks again. `reset_collection()` therefore deletes all points and checks that the count is 0, and the switch fails if the index does not hold exactly the new CV's chunks.
- **Every score is explainable in the UI.** Each job card shows one box per requirement (fully / partially / not satisfied), so the percentage always breaks down into the verdicts behind it; the detail page shows the reason and the CV sections used as evidence. Long-running steps (search, matching, indexing) report progress through a callback in `cli.py`, which the API exposes and the UI polls.
 
---
 
## Evaluation
 
The matching was evaluated on **69 requirements** randomly sampled (seed 42) from 25 real job postings and labeled manually (0 = not, 1 = partially, 2 = fully satisfied).
 
| Run | Approach | Accuracy (0/1/2) | Accuracy (binary) | Cohen's κ |
|---|---|---|---|---|
| 1 – Baseline | LLM gives one overall judgment per requirement | 0.638 | **0.797** | **0.370** |
| 2 – v2 | LLM splits the requirement into parts and proves each part; the overall judgment is computed in code | 0.638 | 0.681 | 0.196 |
| 3 – v3 | v2 + "pick the strongest evidence", project descriptions count as experience | **0.652** | 0.710 | 0.242 |
 
*Binary accuracy merges "partially" and "fully satisfied".*
 
**Key findings**
 
- **The baseline was too lenient.** Of 25 "fully satisfied" predictions, only 8 matched the manual label (precision ≈ 0.32). Error analysis showed four patterns: requirements joined by "and" were only partially checked, quantities and proficiency levels ("several years", "very good") were ignored, an ongoing degree was treated as completed, and inferences were used instead of evidence.
- **Decomposition fixed the leniency but overcorrected.** v2 reduced false "fully satisfied" judgments from 17 to 2, but became far too strict: 8 of 9 truly satisfied requirements were rated as not satisfied.
- **The strictness came from the model, not the verification code.** Only 3 of 69 judgments were downgraded by the quote check. In one example ("Experience with FastAPI"), the best evidence was retrieved at rank 1 but ignored by the model.
- **Some disagreements stem from the CV itself.** Language levels were ambiguous in the CV, which led to several disagreements between the model and the manual labels.
- **The local 4B model seems to be the limiting factor** for the decomposition approach: with all parts required for a "fully satisfied", it almost never predicts 2.
 
Detailed results, confusion matrices and labeling guidelines are in [`evals/`](evals/).

The baseline judgments are frozen in `evals/results_baseline.json` (`python evals/export_baseline.py`, refuses to overwrite without `--force`), so `evaluate.py` keeps working after a CV switch or a new search has removed the jobs. Note that the manual labels refer to the CV they were made against; new prompt experiments (`run_experiment.py`) are only comparable while that CV is indexed.
 
---
 
## Limitations
 
- Small local model (4B) on CPU: slow, and limited reasoning over several chunks and rules.
- Evaluation set is small (69 requirements) and labeled by a single person.
- Duplicate job postings are counted multiple times in the evaluation.
- The quote check verifies that evidence exists, not that it is relevant to the requirement.
- Chunking rules are tailored to one CV layout.
- The web API has no authentication and runs one long task at a time; it is meant for local use only (uvicorn binds to `127.0.0.1` by default).
- Qdrant runs in local mode and locks its folder, so the API and the Python functions cannot use the index at the same time.
 
## Future work
 
- **Run 4:** same prompt with a larger model (via OpenRouter) to separate prompt effects from model capacity.
- Train a **cross-encoder / reranker** on the labeled data and compare it with the LLM judge (accuracy, latency).
- **Hybrid retrieval** (keyword + dense) for exact terms such as tool names.
- LLM-based CV parsing to support arbitrary CV layouts.
- More tests and logging.
- Push progress to the UI via server-sent events instead of polling.
 
---
 
## Privacy
 
`profile/`, `data/` and `.env` are excluded via `.gitignore` (this includes database backups in `data/backups/` and replaced CVs in `data/cv_archive/`). The web app bundles its font and icons, so the browser makes no requests outside the local server; only the backend talks to the Bundesagentur für Arbeit API. When using a cloud provider instead of Ollama, CV excerpts are sent to that provider; check its data retention and training policies first.
