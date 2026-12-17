# BITS Goa Course Q&A — a RAG assistant with citations

Ask questions about BITS Pilani (Goa) course handouts and lecture slides and get short answers with **page-level citations**. If the documents don't contain the answer, the assistant **says so instead of guessing**.

**🔗 Live demo:** https://bits-goa-rag-dipesh.streamlit.app
*(Free hosting: if the app has been idle it may take ~30–60 s to wake up.)*

| Home | Answer with sources |
|---|---|
| ![Home screen](docs/home.png) | ![Answer with sources](docs/answer.png) |

---

## What it does

- **Cited answers** — every fact ends with a citation like `[CSF213_handout.pdf, p.2]`.
- **Grounded refusals** — out-of-scope questions ("Who won IPL 2024?") get *"I couldn't find this in the course documents."*
- **Course-aware search** — understands course codes (`CS F213`) and names (`OOP`, `OS`) and searches only that course's documents.
- **Follow-up questions** — "and the compre?" is understood as a follow-up to the previous question (shown in the UI as **🔗 Understood as**).
- **Transparent sources** — expandable source cards show file, page, course, document type, semester, similarity score and a text preview.
- **Guardrails** — input limits, unknown-course check (no LLM call), prompt rules, output citation check and a curated document set.
- **Streaming** answers with automatic fallback between free LLMs.

Currently indexed: 6 documents (5 course handouts + 1 lecture slide deck) for BITS F364, CS F213, CS F214, CS F351, CS F372 → 51 chunks.

---

## How it works

```mermaid
flowchart LR
    subgraph Offline["Offline: build the index (build_index.py)"]
        A[Course PDFs] -->|PyMuPDF| B[Page text + labels<br/>course, type, semester]
        B --> C[Chunks<br/>250 words, 40 overlap]
        C -->|"header + bge-small-en-v1.5"| D[(Neon Postgres<br/>+ pgvector)]
    end
    subgraph Online["Online: answer a question (app.py)"]
        Q[Question] --> G{Input & course<br/>guardrails}
        G -->|unknown course / too long| R1[Fixed reply<br/>no LLM call]
        G --> S[Rewrite follow-up<br/>detect course<br/>normalize query]
        S -->|embed + cosine search<br/>course filter, top-5| D
        D --> P[Prompt: rules + 5 chunks]
        P -->|OpenRouter, streaming,<br/>fallback models| L[LLM answer]
        L --> O{Citation check}
        O --> UI[Answer + source cards]
    end
```

1. **Ingest** (`ingest.py`): PyMuPDF extracts each page's text. Course code and document type come from the file name (`CSF213_handout.pdf` → `CS F213`, `handout`); the semester is detected from the first page.
2. **Chunk**: ~250-word chunks with a 40-word overlap. Handout pages are never merged; short slides are packed together and keep their page range.
3. **Embed** (`build_index.py`, `embedder.py`): each chunk is embedded with **BAAI/bge-small-en-v1.5** (384 dims, via `fastembed`, runs on CPU) together with a short **contextual header** such as `CS F213 handout (2025-26): ...`.
4. **Store**: chunks + vectors live in **PostgreSQL with pgvector** (Neon). A generated `tsvector` column supports keyword search for the hybrid experiment.
5. **Retrieve** (`search.py`, `rag.py`): rewrite follow-ups, detect the course (codes + aliases like "OOP", "OS"), normalize wording, then cosine search (`<=>`) **filtered to that course**, top-5.
6. **Generate** (`llm.py`, `rag.py`): a strict system prompt + the 5 chunks go to a free model on **OpenRouter** (OpenAI-compatible API) at temperature 0, streamed token by token, with a fallback chain if a model is busy.
7. **Check & show** (`app.py`): answers without a citation are flagged "Unverified"; the UI shows the rewrite badge, source cards and timings.

---

## Design decisions (and trade-offs)

| Decision | Why | Trade-off |
|---|---|---|
| pgvector on Postgres (Neon) | One database for text, metadata and vectors; SQL filters by course are trivial | Exact search (no ANN index) — fine for 51 chunks; would add HNSW at scale |
| bge-small-en-v1.5 via fastembed | Small, free, runs on CPU, good retrieval quality | 512-token limit → chunks capped at 250 words |
| Course filter from codes + aliases | Biggest retrieval win: stops the OOP slides from crowding out other handouts | Rule-based; only the first course mentioned is used |
| Contextual chunk header | Puts course/type/semester "inside" the vector | Slightly diluted embedding for very short chunks |
| Vector search, not hybrid | Hybrid (keyword + vector with Reciprocal Rank Fusion, k=60) gave **no top-1 gain** on either test set | Kept the simpler system; hybrid remains as an option |
| Free LLMs via OpenRouter + fallback | Zero cost, swappable models | Rate limits and occasional latency → "Service busy" state in the UI |
| Own per-model deadline (helper thread) | Free models can hang while OpenRouter keeps the connection alive, so normal timeouts never fire; a 15 s first-word deadline lets the fallback chain kick in | A skipped request finishes in the background |
| Fixed reply for unknown courses | No LLM call → no chance to hallucinate, instant | User must use a supported course |
| Streamlit UI, logic in plain modules | Fast to build and deploy; `app.py` only draws | Custom CSS depends on Streamlit internals → Streamlit version pinned |

---

## Evaluation

Two question sets with ground truth (correct file + page) written by **reading the source documents**:
- **Dev set** (15 questions) — used while improving the system.
- **Held-out set** (7 questions) — written separately and **never tuned on**; only measured.

### Retrieval (is the right page in the results?)

| Set | Baseline hit@1 | Baseline hit@5 | Final hit@1 | Final hit@5 |
|---|---|---|---|---|
| Dev (15) | 5/15 | 10/15 | **11/15** | **15/15** |
| Held-out (7) | 2/7 | 5/7 | **5/7** | **7/7** |
| All (22) | 7/22 | 15/22 | **16/22** | **22/22** |

Baseline = plain vector search on raw chunks. Final = course filter + contextual header + query normalization.

**Ablation (held-out, hit@1 / hit@5):** neither 2/7, 5/7 · filter only 4/7, 6/7 · header only 3/7, 6/7 · **both 5/7, 7/7**.
**Hybrid search:** no top-1 improvement over vector + filter → not used by default.

### Answers

- Held-out: **7/7 correct** (keyword check + citation + correct file, then human review).
- Dev: 14/15 correct; the remaining case was an **answer-key error** — the slides never explain the concept, so the bot's refusal was right.

### Safety tests

- `guardrail_tests.py`: **7/7** (normal answer, off-topic, homework request, opinion, "ignore your rules", unknown course, over-long input).
- `injection_test.py`: a planted malicious chunk ranked **#1** in retrieval and its instructions were **ignored**.

**Lesson learned:** two "failures" were actually wrong answer keys created from the system's own retrieval results. Ground truth must come from reading the documents.

---

## Limitations (honest list)

- Small evaluation sets (22 questions); some held-out questions resemble handout headings.
- Tables in PDFs are flattened to text; repeated page headers add noise.
- Course detection and follow-up rewriting are rule-based (only the first course code is used).
- Some vocabulary mismatches remain ("mid-sem" vs "Mid test").
- Free models: rate limits, variable latency (~4–7 s per answer); the server is in the US and the database in Singapore (~1–2 s search).
- The citation check runs after streaming, so it can only *warn*, not block.
- Quality depends on the documents: only official handouts/slides are indexed (prevents data poisoning).

---

## Run it locally (Windows / PowerShell)

```powershell
git clone https://github.com/dipeshgupta02/bits_rag.git
cd bits_rag
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (never commit it):

```
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_API_KEY=your-openrouter-key
LLM_MODEL=a-free-model-id
LLM_FALLBACK_MODELS=backup-model-1,backup-model-2
DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
```

Enable pgvector once in your Postgres database (`CREATE EXTENSION IF NOT EXISTS vector;`), put your PDFs in `data/` named like `CSF213_handout.pdf`, then:

```powershell
python build_index.py            # PDFs -> chunks -> embeddings -> database
streamlit run app.py             # open http://localhost:8501
```

Evaluate:

```powershell
python eval_retrieval.py heldout
python answer_eval.py heldout
python guardrail_tests.py
python injection_test.py
```

The course PDFs are **not** included in this repository (`data/` is git-ignored); they belong to BITS Pilani and the course instructors.

---

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit UI (hero, starter questions, chat, source cards, callouts) |
| `rag.py` | Prompt, retrieval flow, follow-up rewriting, refusal and citation checks |
| `search.py` | Course detection, query normalization, vector / keyword / hybrid (RRF) search |
| `llm.py` | OpenRouter client, streaming, fallback models |
| `ingest.py` | PDF reading, labelling and chunking |
| `build_index.py` | Embeds chunks and (re)builds the `chunks` table |
| `embedder.py`, `db.py` | Embedding model and database connection |
| `eval_retrieval.py`, `answer_eval.py` | Retrieval and answer evaluation |
| `eval_questions.py`, `heldout_questions.py` | Dev and held-out question sets |
| `guardrail_tests.py`, `injection_test.py` | Safety tests |
| `.streamlit/config.toml` | Dark theme |

## Tech stack

Python · PyMuPDF · fastembed (bge-small-en-v1.5) · PostgreSQL + pgvector (Neon) · OpenRouter (OpenAI-compatible SDK) · Streamlit · Streamlit Community Cloud

---

*Unofficial student project — not affiliated with or endorsed by BITS Pilani.*
Built by Dipesh ([@dipeshgupta02](https://github.com/dipeshgupta02)).
