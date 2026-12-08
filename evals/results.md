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