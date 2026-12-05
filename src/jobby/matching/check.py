from dataclasses import replace

from ollama import chat
from jobby.config import settings
from jobby.generation.prompting import build_confirm_prompt, MatchResult
from jobby.matching.extraction import extract_requirements
from jobby.models import ProfileMatch, StoredRequirement, NOT_SATISFIED, PARTIALLY_SATISFIED, SATISFIED
from jobby.rag.retrieval import search_profile
from jobby.storage.db import get_requirements, exist_requirements, get_jobs_by_status, save_requirements, \
    update_requirement


def numbers_to_chunk_ids(numbers: list[int], matches: list[ProfileMatch]) -> list[str]:
    chunk_ids = []
    for number in numbers:
        if 1 <= number <= len(matches):
            chunk_ids.append(matches[number - 1].id)
    return chunk_ids

def check_requirement(req: StoredRequirement) -> StoredRequirement:
    if req.category == "soft_skill":
        return req

    req_text = req.text
    matches = search_profile(req_text, limit=3)

    if matches:

        prompt = build_confirm_prompt(req_text, matches)

        response = chat(
            model=settings.llm_model,
            messages=[{"role": "user", "content": prompt}],
            format=MatchResult.model_json_schema(),
            think=False,
            options={"temperature": 0},
        )

        result = MatchResult.model_validate_json(response.message.content)

        print("Anforderung:", req.text)  # ← neu
        print("Zitat:", repr(result.quote))  # ← neu
        print("Nummern:", result.evidence_chunks)  # ← neu


        satisfied = result.satisfied
        llm_reason = result.llm_reason
        numbers = result.evidence_chunks

        if satisfied == 0:
            numbers = []
        elif not quote_is_valid(result.quote, numbers, matches):
            satisfied = 0
            numbers = []
            llm_reason = f"[Beleg nicht verifiziert] {llm_reason}"

        chunk_ids = numbers_to_chunk_ids(numbers, matches)

        return replace(req, satisfied=satisfied, llm_reason=llm_reason, evidence_chunks=chunk_ids)
    else:
        return replace(req, satisfied=NOT_SATISFIED, llm_reason= "Keine passenden Abschnitte im Profil gefunden", evidence_chunks=[])

#Helperfunction for LLM quoting
def _normalize(text: str) -> str:
    return " ".join(text.lower().split())

#Helperfunction for LLM quoting
def quote_is_valid(quote: str, numbers: list[int], matches: list[ProfileMatch]) -> bool:
    if not quote.strip():
        return False
    q = _normalize(quote)
    for number in numbers:
        if 1 <= number <= len(matches) and q in _normalize(matches[number - 1].text):
            return True
    return False



if __name__ == "__main__":
    job_id = "10001-1004108789-S"
    for req in get_requirements(job_id):
        update_requirement(check_requirement(req))

    for req in get_requirements(job_id):
        print(req.satisfied, req.evidence_chunks, req.text[:40])

"""
if __name__ == "__main__":
    job_id = "10001-1004108789-S"
    job = next(j for j in get_jobs_by_status("new") if j.ref_nr == job_id)

    if not exist_requirements(job_id):
        reqs = extract_requirements(job.beschreibung)  # dauert ~1 Minute
        print("Extrahiert:", len(reqs))
        save_requirements(job_id, reqs)

    for req in get_requirements(job_id):
        print(check_requirement(req))
"""