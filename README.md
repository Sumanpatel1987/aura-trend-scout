# AURA Trend & Opportunity Scout

AURA is an evidence-first creative research application. A user submits a brief such as `I want to explore cat artwork.` The system independently researches search attention, social/content attention, and marketplace presence; normalizes the evidence; identifies cross-source patterns; scores the strongest opportunities; and generates exactly three original creative directions for each shortlisted opportunity.

The goal is not to repeat a trending image. The goal is to explain why a recurring creative pattern may be gaining traction, whether independent sources support it, and what AURA could explore next.

## 1. Working Demo

Start the application, open `http://localhost:8000`, and submit a creative exploration. The single page streams each research stage through Server-Sent Events and then renders:

- opportunity and confidence scores;
- evidence-grounded explanations;
- source URLs and collection timestamps;
- recurring semantic attributes; and
- exactly three original creative directions per opportunity.

Swagger/OpenAPI is available at `http://localhost:8000/docs`.

## 2. Architecture

```mermaid
flowchart TD
    A[Creative research request] --> B[Validate request]
    B --> C[LLM query planner]
    C --> D1[Google Trends via SerpAPI]
    C --> D2[YouTube Data API]
    C --> D3[Google Shopping via SerpAPI]
    D1 --> E[Raw signals with provenance]
    D2 --> E
    D3 --> E
    E --> F[Structured semantic extraction]
    F --> G[Normalization and deduplication]
    G --> H[SentenceTransformer embeddings]
    H --> I[Agglomerative clustering]
    I --> J[Cross-source corroboration gate]
    J --> K[Deterministic scoring and confidence]
    K --> L[Evidence-grounded explanations]
    L --> M[Three original directions]
    M --> N[SQLite persistence]
    N --> O[SSE and static HTML result page]
```

## 3. Architecture Decisions

### Controlled workflow instead of autonomous agents

Research follows a known evidence-processing sequence, so LangGraph `StateGraph` is used as an explicit workflow. This makes stages observable and testable. LLMs handle bounded semantic work; Python owns source identity, URLs, timestamps, metrics, normalization, corroboration, scores, confidence, validation, and persistence.

### Evidence score remains deterministic

The LLM does not decide whether a signal is a trend and does not calculate scores. This prevents persuasive model text from overriding weak evidence.

### One process and one static frontend

FastAPI serves both the API and `frontend/index.html`. There is no Node/npm runtime, frontend build process, queue, vector database, or authentication layer.

### SQLite is sufficient for the exercise

SQLite persists runs and provenance with minimal operational overhead. A production deployment would use Postgres and a durable background-job system.

## 4. Technology Choices

| Area | Choice | Reason |
|---|---|---|
| API | FastAPI | Async endpoints, validation, and generated OpenAPI |
| Workflow | LangGraph | Explicit, observable pipeline state |
| Contracts | Pydantic v2 | Structured request and LLM-output validation |
| LLM | Gemini through its OpenAI-compatible API | Low-cost structured semantic processing |
| HTTP | httpx | Async source and LLM requests |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | Small local semantic model with no embedding API cost |
| Clustering | scikit-learn agglomerative clustering | Transparent cosine-distance clustering |
| Persistence | SQLAlchemy 2 + SQLite | Reproducible local persistence |
| Progress | Server-Sent Events | Simple one-way live progress |
| Frontend | Vanilla HTML and JavaScript | No build step or second process |

## 5. Source Selection and Rationale

| Source | Evidence dimension | Signals used | Important limitation |
|---|---|---|---|
| Google Trends through SerpAPI | Relative search attention | Rising related queries and relative growth | Relative attention is not absolute demand |
| YouTube Data API | Social/content attention | Titles, descriptions, publication dates, views, likes, comments | One platform is not the entire social market |
| Google Shopping through SerpAPI | Marketplace presence | Product titles, sellers, prices, ratings, reviews | Listings indicate availability, not verified sales |

Standard depth uses five source-specific queries per source. A deterministic balancing step fills missing query categories if the LLM returns an uneven plan. Two independent source types may produce a partial result; fewer than two successful types fails the run.

## 6. Data Flow

```text
ResearchRequest
  -> balanced source queries
  -> RawSignal records
  -> structured semantic attributes
  -> normalized and deduplicated signals
  -> local embeddings
  -> semantic clusters
  -> corroborated trend candidates
  -> deterministic scores and confidence
  -> grounded explanations
  -> three creative directions
  -> persisted ResearchRunResult
```

Every opportunity remains traceable through:

```text
Opportunity -> TrendCandidate -> signal IDs -> RawSignals -> source URLs
```

## 7. Trend Detection Methodology

### Signal normalization

The extraction model returns only attributes supported by supplied titles and descriptions:

- subjects;
- themes;
- styles;
- colors;
- composition;
- contexts; and
- concepts.

Python lowercases and trims values, removes blanks and duplicates, and creates canonical embedding text. URL deduplication removes known tracking parameters but preserves identity parameters such as YouTube `v=` and Google Shopping product identifiers.

### Semantic clustering - advanced feature 1

`sentence-transformers/all-MiniLM-L6-v2` embeds canonical signal text. Agglomerative clustering uses cosine distance, average linkage, and `CLUSTER_DISTANCE_THRESHOLD=0.35`. Cluster coherence is the average cosine similarity between cluster members and their centroid.

### Cross-source corroboration

A candidate passes only when it contains:

- at least `MIN_CLUSTER_SIGNALS=3` signals; and
- at least `MIN_CORROBORATING_SOURCE_TYPES=2` independent source types.

Normalized Shannon entropy measures source balance so a token second source is not treated as equivalent to balanced evidence.

## 8. Opportunity Scoring Methodology

All components are bounded from 0 to 10. When a dimension is unavailable, remaining weights are renormalized rather than treating missing evidence as zero.

```text
Trend strength       = 0.35 frequency + 0.40 engagement + 0.25 recency
Cross-source support = 0.70 source diversity + 0.30 source balance
Commercial potential = 0.40 search + 0.25 social + 0.35 marketplace
Originality potential= 0.60 creative whitespace + 0.40 cluster distinctiveness
Overall opportunity  = 0.35 trend + 0.25 support + 0.25 commercial + 0.15 originality
```

Originality potential estimates room for differentiated treatment; it does not claim to measure artistic originality.

### Source reliability and confidence - advanced feature 2

Confidence is separate from opportunity quality:

```text
0.25 source coverage
+ 0.20 evidence volume
+ 0.20 cluster coherence
+ 0.15 source balance
+ 0.10 recency coverage
+ 0.10 source reliability
```

Reliability values are transparent engineering priors, not objective facts.

## 9. Prompt Design

| Prompt | Purpose | Input | Validated output |
|---|---|---|---|
| Query planner | Generate source-specific research queries | Request and target query count | `ResearchPlan` |
| Signal extractor | Extract only supported semantic attributes | Batches of source IDs, titles, descriptions, and source names | `ExtractionBatch` containing `NormalizedSignal` objects |
| Trend interpreter | Name a semantic cluster and summarize its pattern | Only signals belonging to that cluster | `TrendInterpretation` |
| Opportunity explainer | Explain why a scored trend matters | Trend, deterministic scores, and supporting evidence | `Explanation` |
| Creative-direction generator | Produce exactly three non-copying directions | Opportunity attributes and supporting source titles | `DirectionBatch` |

The client includes the generated JSON Schema in the system instruction and requests JSON output. Pydantic validates every response. Invalid structured output receives one retry.

### Hallucination controls

1. Runtime research uses real external APIs; final research data is not mocked.
2. The LLM cannot author URLs, timestamps, metrics, source counts, scores, confidence, or corroboration.
3. Signal IDs returned by the LLM must match collected signals.
4. Missing attributes remain empty or null.
5. A deterministic gate rejects single-source patterns.
6. Opportunity evidence IDs are validated against the supporting trend.
7. Explanations receive only evidence attached to that trend.
8. Creative concepts are similarity-checked against source canonical text.
9. Creative prompts prohibit artist imitation and copying source titles.

## 10. Provenance

Each signal stores:

- source name and source type;
- external URL;
- provider item ID where available;
- fetched and published timestamps;
- raw provider metrics;
- extracted attributes; and
- why the signal supports the opportunity.

The result page exposes these fields so an evaluator can inspect the evidence behind each claim.

## 11. API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/research/runs` | Start a research run |
| `GET` | `/api/v1/research/runs/{run_id}` | Read current/final state |
| `GET` | `/api/v1/research/runs/{run_id}/events` | Stream progress with SSE |
| `GET` | `/api/v1/research/runs/{run_id}/result` | Fetch the final result |

## 12. Local Setup

### Prerequisites

- Python 3.11 or newer
- Gemini API key
- SerpAPI key
- YouTube Data API v3 key

Node and npm are not required.

### Windows PowerShell

```powershell
cd "C:\path\to\aura-trend-scout"
Copy-Item .env.example .env
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

### macOS/Linux

```bash
cd /path/to/aura-trend-scout
cp .env.example .env
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --reload
```

Edit `.env` before starting a live run. Open `http://localhost:8000` after the server starts.

## 13. Environment Variables

| Variable | Required | Default/example | Purpose |
|---|---:|---|---|
| `APP_ENV` | No | `development` | Runtime environment label |
| `LOG_LEVEL` | No | `INFO` | Application log level |
| `DATABASE_URL` | No | `sqlite+aiosqlite:///./aura.db` | SQLAlchemy database URL |
| `LLM_MODEL` | Yes | `gemini-3.1-flash-lite` | OpenAI-compatible chat model ID |
| `LLM_API_KEY` | Yes | blank | Gemini API key; never commit it |
| `LLM_BASE_URL` | Yes | `https://generativelanguage.googleapis.com/v1beta/openai` | OpenAI-compatible Gemini endpoint |
| `SERPAPI_API_KEY` | Yes | blank | Powers Google Trends and Google Shopping |
| `YOUTUBE_API_KEY` | Yes | blank | YouTube Data API v3 key |
| `HTTP_TIMEOUT_SECONDS` | No | `15` | External request timeout |
| `HTTP_MAX_RETRIES` | No | `3` | Retries for retryable source failures |
| `EMBEDDING_MODEL` | No | `sentence-transformers/all-MiniLM-L6-v2` | Local embedding model |
| `CLUSTER_DISTANCE_THRESHOLD` | No | `0.35` | Maximum clustering distance |
| `MIN_CLUSTER_SIGNALS` | No | `3` | Minimum signals for corroboration |
| `MIN_CORROBORATING_SOURCE_TYPES` | No | `2` | Minimum independent evidence types |
| `CREATIVE_MAX_SOURCE_SIMILARITY` | No | `0.88` | Copy-similarity rejection threshold |
| `CORS_ORIGINS` | No | `http://localhost:8000` | Comma-separated allowed origins |

The application suppresses `httpx` INFO request logging because YouTube and SerpAPI put credentials in query parameters. Rotate any key that has appeared in a shared log.

## 14. Example Usage

Start a standard research run:

```bash
curl -X POST http://localhost:8000/api/v1/research/runs \
  -H "Content-Type: application/json" \
  -d '{
    "exploration": "I want to explore abstract art",
    "category": "wall art",
    "target_market": "US",
    "opportunity_count": 3,
    "research_depth": "standard"
  }'
```

Creation response:

```json
{
  "run_id": "run_example",
  "status": "pending"
}
```

Stream progress or fetch the result:

```bash
curl -N http://localhost:8000/api/v1/research/runs/run_example/events
curl http://localhost:8000/api/v1/research/runs/run_example/result
```

A final result contains the run status, research plan, opportunities, deterministic score breakdowns, confidence, evidence references, exactly three creative directions, provider errors, usage, and summary counts.

## 15. Docker Setup

```bash
cp .env.example .env
docker compose up --build
```

Open `http://localhost:8000`. The single backend container serves the API and static frontend. SQLite is persisted in a named volume.

## 16. Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

The suite covers request validation, provider mapping, query balancing, normalization, identity-safe deduplication, clustering, corroboration, scoring, confidence, provenance, creative similarity, and a fake-boundary graph integration. Credentialed live smoke coverage is opt-in.

## 17. Cost per Research Run

The application persists input tokens, output tokens, LLM-call count, and source-query counts.

An observed successful standard run on `gemini-3.1-flash-lite` used:

| Metric | Observed value |
|---|---:|
| Input tokens | 54,627 |
| Output tokens | 15,936 |
| LLM calls | 29 |
| Google Trends queries | 5 |
| YouTube queries | 5 |
| Google Shopping queries | 5 |
| Returned opportunities | 2 |

At the current paid Gemini 3.1 Flash-Lite rates of $0.25 per million input tokens and $1.50 per million output tokens, the observed LLM usage is approximately **$0.0376**. Gemini's free tier makes the marginal LLM charge $0 while within its allowance.

Google Trends and Google Shopping together use 10 SerpAPI searches. The SerpAPI free plan currently includes 250 searches per month, making the marginal charge $0 within that allowance. On the $25/1,000-search Starter plan, allocating 10 searches adds approximately **$0.25**, for a paid-plan equivalent total of approximately **$0.2876 per standard run**. YouTube is quota-limited and has no per-request monetary amount in this estimate.

Pricing changes over time; verify [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing), [SerpAPI pricing](https://serpapi.com/pricing), and [YouTube quota costs](https://developers.google.com/youtube/v3/determine_quota_cost).

## 18. Known Limitations

- Google Trends reports relative attention, not absolute demand.
- YouTube represents one social/content platform.
- Google Shopping listings indicate availability, not verified sales.
- Long or niche Trends queries can return no rising related queries.
- Text metadata limits visual-attribute extraction.
- Clustering thresholds and reliability weights are engineering heuristics.
- Gemini structured output can occasionally require a retry.
- Background tasks and SSE state are process-local.
- SQLite is intended for a single local/demo process.
- There is no authentication or personalized user state.

## 19. Future Improvements

With another week, the highest-value improvements would be:

1. durable background jobs with resumable SSE streams;
2. Postgres persistence and run recovery;
3. cached provider responses and explicit quota budgeting;
4. multimodal image analysis for visual attributes;
5. an evaluator-reviewed labeled dataset for threshold calibration;
6. broader source coverage and empirical reliability weights;
7. a simple `Useful / Not Useful` feedback mechanism; and
8. optional user preference profiles kept separate from market-evidence scores.

Trend Memory, personalized ranking, collections, and autonomous discovery are intentionally outside the submitted core. The exercise rewards a smaller credible evidence pipeline over a large generic product.

## 20. Submission Notes

The implementation demonstrates the two required advanced choices:

1. semantic clustering; and
2. source reliability and confidence.

Do not commit `.env`, `*.db`, `.venv`, cache directories, or API keys. The evaluator should copy `.env.example`, supply credentials, run one backend process, and reproduce the complete research-to-opportunity workflow.

