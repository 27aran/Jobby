from jobby.models import StoredRequirement
from jobby.storage.db import get_requirements

WEIGHTS = {
    "must": 3,
    "nice_to_have": 2,
}

def compute_score(reqs: list[StoredRequirement]) -> float | None:
    zaehler = 0
    nenner = 0
    for req in reqs:
        if req.satisfied is None:
            continue
        weight_sat_div_2 = (WEIGHTS[req.importance] * req.satisfied) / 2
        zaehler += weight_sat_div_2
        nenner += WEIGHTS[req.importance]
    if nenner != 0:
        score = (zaehler / nenner) * 100
    else:
        return None
    return round(score, 1)


if __name__ == "__main__":
    print(compute_score(get_requirements("10001-1004108789-S")))