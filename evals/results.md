# Results of LLM requirement matching (baseline)

## Run 1: Baseline (2026-12-08)

### Setup
| Parameter | Value |
|---|---|
| Embedding model | `BAAI/bge-m3` |
| Retrieval | Qdrant, cosine similarity, top-k = 3 |
| LLM | `qwen3.5:4b` (Ollama, local, CPU) |
| Temperature | 0 |
| Thinking mode | off |
| Prompt version | v1 (confirm-chunks prompt with quote verification) |
| Evaluation set | 69 requirements, random sample (seed 42) from 25 job postings, labeled manually |


## Metric definitions

- **Accuracy (0/1/2):** Share of requirements where the model's judgment exactly matches my label (not / partially / fully satisfied).
- **Accuracy (binary):** Same as above, but "partially" and "fully satisfied" are merged into one class ("satisfied"). Measures whether the model correctly decides if a requirement is backed by evidence at all.
- **Cohen's Kappa:** Agreement between my labels and the model's predictions, corrected for agreement expected by chance. 0 means no better than chance, 1 means perfect agreement. Important here because most requirements are "not satisfied", so a model that always predicts 0 would already reach a decent accuracy but a kappa close to 0.
- **Confusion matrix:** Shows for each true class how often the model predicted each class. Off-diagonal cells are errors; cells above the diagonal mean the model was too lenient, cells below mean it was too strict.
- **Precision (per class):** Of all cases the model assigned to a class, the share that is correct. Example: precision for "fully satisfied" = 8 / 25 ≈ 0.32.


### Error analysis (baseline, n = 69)

**1. The model almost never predicts "partially satisfied".**
Only 2 predictions fall into column "1", while I labeled 18 requirements as partially satisfied. Of those 18, the model predicted "fully satisfied" 11 times and "not satisfied" 6 times. Almost two thirds of all errors (17 of 25) occur in this row.

**2. The model is too lenient.**
The model predicted "fully satisfied" 25 times, but only 8 of those match my label (precision for class 2 ≈ 32%). When the system reports a requirement as satisfied, this is correct in only about one third of cases. For job applications this is the most critical failure mode: it would lead to claiming qualifications that are not actually backed by evidence.

**3. Clear-cut cases work well.**
When I labeled a requirement as "not satisfied", the model agreed in 35 of 42 cases. For truly "fully satisfied" requirements, it was correct in 8 of 9 cases.

### Error patterns (baseline, 18 overly lenient judgments)

**Pattern 1: Requirements joined by "and" are only partially checked (~8 cases)**
The model finds evidence for one part of the requirement and then marks the whole requirement as satisfied:

- #51 / #59 "Cloud platforms, APIs and integration concepts" → no evidence for cloud at all, still rated 2
- #218 "Model validation, hyperparameter tuning and deployment" → only hyperparameter tuning is backed by evidence
- #13 "Python and frameworks for LLM orchestration" → FastAPI and OpenRouter are not LLM orchestration frameworks
- #66 "... RAG and LangChain" → RAG is only "implied", LangChain is missing

The "AND" rule is part of the prompt, but the model does not apply it.

**Pattern 2: Quantities and proficiency levels are ignored (~6 cases)**

- #46 / #54 "Several years of professional experience" → a four-month internship is accepted as sufficient
- #63 "At least one year" → the model adds up the Porsche internship and the Outlier job
- #3, #13, #47, #55 "Advanced / very good knowledge of ..." → any mention of the skill is accepted

**Pattern 3: An ongoing degree is treated as a completed one (3 cases)**

- #22, #33, #45: "has completed a Bachelor's degree (or is in the process of completing it)". The model knows the degree is still in progress, yet rates the requirement as fully satisfied.

**Pattern 4: Inferences instead of evidence (2–3 cases)**

- #65 "automated tests (implicitly through pipeline development)"
- #66 "RAG is implied, as this is typically a RAG scenario"

**Side findings**

- #47 / #55: The model's reasoning claims the CV states "very good knowledge of Python", but it says "advanced". The quote check only verifies the `quote` field, not the reasoning text, so hallucinations in the reasoning go undetected.
- #22, #33, #45 are the same requirement from duplicate job postings; duplicates are weighted multiple times in the metrics.
- #67 ("confident use of SQL" vs. "SQL basics"): the model's "partially satisfied" is defensible; my own label should be reviewed.

### Results
| Metric | Value |
|---|---|
| Accuracy (0/1/2) | 0.638 |
| Accuracy (binary) | 0.797 |
| Cohen's Kappa | 0.370 |

Confusion matrix (rows = my label, columns = model prediction):

|         | pred 0 | pred 1 | pred 2 |
|---|---|---|---|
| **true 0** | 35 | 1 | 6 |
| **true 1** | 6 | 1 | 11 |
| **true 2** | 1 | 0 | 8 |

## Run 2: Prompt v2 – decomposition into parts (2026-12-10)

### Changes compared to Run 1
- New schema `MatchResultV2`: the model splits each requirement into parts and returns, per part, a verbatim quote, the source chunk number and whether the part is covered. The model no longer gives an overall judgment.
- The overall judgment is computed in code: all parts verified → 2, some → 1, none → 0.
- A part only counts as covered if the model says so **and** its quote is found verbatim in the referenced chunk.
- Prompt v2 adds explicit rules for "and"/"or" requirements, quantities and proficiency levels (years, "very good", completed degree), and treats wording such as "implicitly" or "typically" as missing evidence.

Everything else unchanged (bge-m3, top-k = 3, qwen3.5:4b, temperature 0, same 69 labeled requirements).

### Results
| Metric | Run 1 (baseline) | Run 2 (v2) |
|---|---|---|
| Accuracy (0/1/2) | 0.638 | 0.638 |
| Accuracy (binary) | 0.797 | 0.681 |
| Cohen's Kappa | 0.370 | 0.196 |
| Runtime (69 requirements) | – | 24.3 min |

Confusion matrix v2 (rows = my label, columns = model prediction):

|         | pred 0 | pred 1 | pred 2 |
|---|---|---|---|
| **true 0** | 39 | 3 | 0 |
| **true 1** | 11 | 5 | 2 |
| **true 2** | 8 | 1 | 0 |

### Interpretation
- **The original problem is solved:** false "fully satisfied" judgments dropped from 17 to 2. The model no longer overstates qualifications.
- **But v2 overcorrects and is far too strict:** 8 of 9 requirements I rated as fully satisfied are rated as not satisfied, including clear-cut cases such as "Experience with FastAPI" (FastAPI is listed verbatim in the CV) and "Good English skills" (CV: "English (good level)").
- Overall agreement got worse (binary accuracy −11.6 pp, kappa −0.17). This is a classic precision/recall trade-off: eliminating false positives cost most of the true positives.

### Hypotheses (to be verified)
### Diagnosis
- **Hypothesis 1 rejected:** only 3 of 69 judgments were downgraded by the quote verification ("[Beleg nicht verifiziert]"). The quote check is not the cause of the strictness.
- **The model itself marks parts as not covered.** Example: "Experience with FastAPI" (my label: 2, v2: 0). The best evidence – the Germantris project ("development of a REST API (FastAPI)") – was retrieved at rank 1, but the model ignored it and only considered the skills list, reasoning that a listed skill does not prove practical experience. My label was correct; this is a model error, not a labeling error.
- Likely causes: the "strict recruiter" persona and the many "not covered if …" rules bias the model towards rejection, and a 4B model struggles to weigh several long chunks against many rules.

### Labeling guidelines (added after Run 2)
- "Knowledge of X" → satisfied if X appears in the skills section.
- "Experience with X" → satisfied only if X is used in a described project or job.
- Proficiency levels ("very good", "several years", "completed degree") must be explicitly stated in the CV.
- Requirements I can only confirm from knowledge outside the CV (e.g. German without a stated level) are labeled by what the CV states.

## Run 3: Prompt v3 – strongest evidence (2026-12-11)

### Changes compared to Run 2
- Removed the "strict recruiter" persona.
- Added a positive instruction: check all chunks and pick the strongest evidence for each part. A project or job description in which a technology was used counts as experience; a mention in a skills list only counts as knowledge (matches the labeling guidelines).

Everything else unchanged (schema `MatchResultV2`, quote verification, bge-m3, top-k = 3, qwen3.5:4b, temperature 0, same 69 labeled requirements).

### Results
| Metric | Run 1 (baseline) | Run 2 (v2) | Run 3 (v3) |
|---|---|---|---|
| Accuracy (0/1/2) | 0.638 | 0.638 | 0.652 |
| Accuracy (binary) | 0.797 | 0.681 | 0.710 |
| Cohen's Kappa | 0.370 | 0.196 | 0.242 |

Confusion matrix v3 (rows = my label, columns = model prediction):

|         | pred 0 | pred 1 | pred 2 |
|---|---|---|---|
| **true 0** | 39 | 3 | 0 |
| **true 1** | 11 | 6 | 1 |
| **true 2** | 6 | 3 | 0 |

### Interpretation
- v3 slightly improves on v2 (binary accuracy +2.9 pp, kappa +0.05), but remains below the baseline.
- The positive instruction works for the targeted case: "Experience with FastAPI" moved from 0 to 1.
- **The decomposition approach almost never predicts "fully satisfied"** (1 prediction in total). A 2 requires every part to be verified, and the 4B model hesitates on at least one part of most multi-part requirements.
- **5 of the 9 "fully satisfied" labels are language requirements.** The CV line "Deutsch, Kurdisch, Englisch, Persisch (gutes Niveau)" is ambiguous about which languages the level refers to. Under the labeling guidelines, my labels there are arguably too lenient; the CV should state levels explicitly.

### Conclusion
Prompt iterations on the 4B model show diminishing returns. The most informative next step is Run 4 (same prompt, larger model) to separate prompt effects from model capacity. Not pursued for now; listed as future work.




### Next steps
- **Run 3 (prompt v3):** remove the "strict" persona; add a positive instruction to check all chunks and pick the strongest evidence for each part, where a project or job description using a technology counts as experience.
- **Run 4:** run the same prompt with a larger model via OpenRouter to separate prompt effects from model capacity.