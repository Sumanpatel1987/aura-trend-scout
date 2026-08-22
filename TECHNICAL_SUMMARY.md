# AURA Trend Scout - Short Technical Summary

## What I built

AURA Trend Scout is a working evidence-first application that converts a creative exploration request into corroborated, ranked opportunities and exactly three original creative directions per opportunity. It performs real external research through Google Trends, YouTube, and Google Shopping; preserves source provenance; streams progress; and exposes results through a static page and FastAPI endpoints.

## Architecture

The backend is a controlled LangGraph pipeline:

```text
request -> balanced query plan -> real source collection
-> semantic extraction -> normalization/deduplication
-> local embeddings -> clustering -> corroboration
-> deterministic scoring/confidence -> grounded explanation
-> three creative directions -> SQLite result + SSE UI
```

FastAPI serves both the API and the dependency-free `frontend/index.html`, so local and Docker execution require one process.

## Key technical decisions

1. **Workflow over autonomous agents.** The problem has an explicit evidence-processing sequence. LangGraph provides observable stage boundaries without unnecessary agent autonomy.
2. **LLM semantics, deterministic evidence logic.** Gemini plans queries, extracts attributes, interprets clusters, and writes bounded explanations/directions. Python owns URLs, metrics, timestamps, corroboration, scores, confidence, and provenance validation.
3. **Three evidence dimensions.** Google Trends represents relative search attention, YouTube represents social/content attention, and Google Shopping represents marketplace presence.
4. **Two advanced features.** SentenceTransformer semantic clustering groups differently worded signals; a separate source-reliability/confidence calculation measures evidence quality.
5. **Local embeddings and SQLite.** These keep the exercise reproducible, inexpensive, and operationally small.

## Observed cost per standard run

The latest successful standard run returned two opportunities and recorded:

- 54,627 input tokens;
- 15,936 output tokens;
- 29 Gemini calls;
- five Google Trends queries;
- five YouTube queries; and
- five Google Shopping queries.

Using current paid Gemini 3.1 Flash-Lite rates ($0.25/M input and $1.50/M output), the observed LLM portion is approximately:

```text
(54,627 x $0.25 + 15,936 x $1.50) / 1,000,000
= $0.0376
```

Gemini and SerpAPI both currently offer free allowances, so the marginal charge is $0 while the run stays within those allowances. Google Trends and Shopping consume 10 SerpAPI searches; allocating those searches against the $25/1,000-search Starter plan adds $0.25. The paid-plan equivalent is therefore approximately **$0.2876 per standard run**. YouTube is quota-limited rather than billed per request in this estimate.

Pricing references: [Gemini API](https://ai.google.dev/gemini-api/docs/pricing), [SerpAPI](https://serpapi.com/pricing), and [YouTube quota costs](https://developers.google.com/youtube/v3/determine_quota_cost).

## What I would improve with another week

1. Move background execution and SSE events to a durable worker/queue.
2. Replace SQLite with Postgres and make interrupted runs resumable.
3. Add provider caching, quota budgeting, and richer observability.
4. Add multimodal visual extraction rather than relying only on text metadata.
5. Build a labeled evaluation set to calibrate clustering, reliability, and scoring thresholds.
6. Add the optional `Useful / Not Useful` feedback mechanism while keeping personal preference separate from market evidence.

The deliberately small scope prioritizes credible research, provenance, and commercially useful opportunities over unrelated product surface area.
