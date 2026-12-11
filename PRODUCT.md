# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

React + TypeScript + Vite frontend in `frontend/`, talking to a FastAPI server (`src/jobby/api.py`) that wraps the existing Python pipeline. Chosen by the user.

## Users

A single job seeker running Jobby locally on their own machine (currently: a software engineering student looking for junior/working-student roles in Germany). They open Jobby to see which new postings actually fit their CV, check why, and decide which ones to look at more closely. There are no accounts and no other users.

## Product Purpose

Jobby fetches postings from the Bundesagentur für Arbeit job search API, extracts each posting's requirements with an LLM, and checks every requirement against the user's CV with verbatim, code-verified quotes as evidence. The result is a fit score per job and a ranked list. Success: the user trusts the ranking because every verdict can be traced to a sentence in their own CV.

## Positioning

Per-requirement, evidence-backed matching instead of a single opaque similarity score: each requirement is judged 0 / 1 / 2 (not / partially / fully satisfied), the LLM must quote the CV, and the quote is verified by code, not by the model. Runs locally; the CV never leaves the machine.

## Operating Context

- Workflow: upload/switch CV → fetch new jobs (query, location, radius, days since published) → match → browse ranked list → open a job to read requirement-level verdicts and evidence → bookmark interesting ones.
- Long-running steps: CV indexing (embedding with bge-m3), job fetching (rate-limited, ~1 s per posting), matching (one LLM call per requirement, minutes for a full run). The UI must show progress for these.
- Only one CV is active at a time. Switching CV resets all match results (with a DB backup) and requires re-matching.
- Interface language: German.

## Capabilities and Constraints

- Requirement categories: technical, experience, education, language, soft_skill. Soft skills are not judged and do not count toward the score.
- Importance: must, nice_to_have. Score = weighted share of satisfied requirements (must 3, nice-to-have 2), 0–100, one decimal.
- Job status: `new` (not matched yet) or `matched`. Bookmarking ("Gemerkt") is a new boolean on jobs.
- Writing applications/cover letters is out of scope. No "Bewerbungen" tracking.
- Prompts, LLM layer, chunking rules and the scoring formula are fixed; the UI must not imply other logic.

## Evidence on Hand

- Real data: local SQLite at `data/jobby.db` (jobs, requirements with verdicts, reasons and evidence chunk ids), CV chunks in local Qdrant.
- No testimonials, user counts, or benchmarks exist; evaluation numbers live in `evals/results.md` and are not product marketing.

## Product Principles

1. Every number is explainable: a score always leads to the requirements and quotes behind it.
2. Honest uncertainty: unverified evidence, partial matches and unjudged soft skills are shown as such, never rounded up.
3. Local and private: nothing suggests data leaves the machine.
4. Long work is visible: running steps show what is happening and how far along they are.
