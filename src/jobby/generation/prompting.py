from datetime import date
from typing import Literal
from pydantic import BaseModel, Field
from jobby.models import ProfileMatch
from jobby.rag.retrieval import search_profile


class Requirement(BaseModel):
    text: str = Field(description="Die Anforderung als kurzer, eigenständiger Satz")
    category: Literal["technical", "experience", "education", "language", "soft_skill"]
    importance: Literal["must", "nice_to_have"]

class MatchResult(BaseModel):
    satisfied: Literal[0, 1, 2]
    llm_reason: str
    quote: str = Field(description="Wörtliches Zitat aus einem belegenden Abschnitt, leer bei satisfied=0")
    evidence_chunks: list[int]

class RequirementList(BaseModel):
    requirements: list[Requirement]

EXTRACT_REQUIREMENTS_PROMPT = """Du bist ein erfahrener Recruiter für technische Stellen.

Deine Aufgabe: Extrahiere aus der Stellenbeschreibung alle Anforderungen an Bewerber:innen.

Regeln:
1. Nutze nur, was Bewerber:innen mitbringen sollen (meist unter "Profil", "Anforderungen", "Das bringst du mit"). Ignoriere Benefits, Firmenbeschreibung, Gehalt und Bewerbungsablauf.
2. Fasse Technologien desselben Bereichs zu EINER Anforderung zusammen, z. B. "Erfahrung mit Python und FastAPI" statt zwei getrennter Einträge.
3. Jede Anforderung ist ein kurzer, eigenständiger Satz, der auch ohne die Stellenbeschreibung verständlich ist.
4. Höchstens 12 Anforderungen. Wenn es mehr gibt, fasse weiter zusammen.
5. importance:
   - "nice_to_have", wenn die Anforderung mit Wörtern wie "idealerweise", "wünschenswert", "von Vorteil", "gerne", "ein Plus" beschrieben wird
   - sonst "must"
6. category:
   - "technical": Programmiersprachen, Frameworks, Tools, Methoden
   - "experience": Berufserfahrung oder Projekterfahrung in einem Bereich
   - "education": Studium, Ausbildung, Abschlüsse
   - "language": Sprachkenntnisse
   - "soft_skill": Kommunikation, Teamfähigkeit, Arbeitsweise
7. Erfinde nichts. Nimm nur auf, was wirklich in der Stellenbeschreibung steht.

Beispiel:
Stellenbeschreibung: "Du hast ein abgeschlossenes Informatikstudium und erste Erfahrung mit Python und SQL. Kenntnisse in Docker sind von Vorteil. Du sprichst fließend Deutsch."
Anforderungen:
- "Abgeschlossenes Studium der Informatik" (education, must)
- "Erste Erfahrung mit Python und SQL" (technical, must)
- "Kenntnisse in Docker" (technical, nice_to_have)
- "Fließende Deutschkenntnisse" (language, must)

Antworte ausschließlich im vorgegebenen JSON-Format.

<stellenbeschreibung>
{description}
</stellenbeschreibung>
"""

CONFIRM_CHUNKS_PROMPT = """Du bist ein erfahrener Recruiter für technische Stellen in einem Big Tech Unternehmen im HR Bereich.

Deine Aufgabe: Entscheide für die Anforderung ob die gegebenen 3 Chunks tatsächlich die Anforderungen erfüllen oder nicht.
Beachte dabei dass du NUR im JSON-Format antwortest und immer 3 werte pro Anforderung angibst: 
satisfied=0 für "nicht erfüllt" und 1 für "teilweise erfüllt" und 2 für "erfüllt"; llm_reason: eine kurze Begründung warum diese anforderung (nicht/teilweise) )erfüllt wurde;
evidence_chunks: Die Chunks die deine Begründung belegen mittels ihrer id angeben. Dabei ist evidence_chunks immer eine Liste, selbst wenn nur ein oder gar keine id zurueckgegeben wird

Regeln: 
1. Wenn mehrere Dinge wie z.B. Programmiersprachen mit einem ODER als Anforderung aufgelistet werden reicht es auch wenn man nur EINE davon kann
2. Wenn mehrere Dinge wie z.B. Programmiersprachen mit einem UND als Anforderung aufgelistet werden muss alles erfüllt sein um erfüllt sagen zu können. teilweise erfüllt, wenn einige, aber nicht alle Teile belegt sind,
und wenn keins erfüllt ist, dann "nicht erfüllt". 
3. WICHTIG: DU darfst NUR anhand von der Chunks ein Urteil fällen. Interpretationen sind auf gar keinen Fall erlaubt.
Also nur weil jemand ein Informatikstudent ist darf man nicht davon ausgehen, dass er SQL bestimmt kann weil das einfacher ist.
Interpretationen bezüglich der FÄHIGKEITEN der Person sind strengstens untersagt, wobei allgemeine Interpretationen aus Allgemeinwissen erlaubt sind. 
Wie wenn z.B. dass JavaScript eine Skriptsprache ist auch wenn es nicht konkret im CV steht.
4. quote: Kopiere die Textstelle, die die Anforderung belegt, WÖRTLICH aus einem der Abschnitte. Verändere kein Wort. Bei satisfied=0 bleibt quote leer.
5. Bei satisfied=0 ist evidence_chunks eine leere Liste.
6. Wenn satisfied 1 oder 2 ist, MUSS quote eine wörtliche Textstelle enthalten.
7. Quote muss aus einem der nummerierten Abschnitte stammen, niemals aus der Anforderung.

Beispiel:
Anforderung= Gute Kenntnisse in mindestens einer objektorientierten Programmiersprache(z.B.: Java, C, Python)

Chunks: "Fortgeschrittene Kenntnisse in Python","Erfahrung Objektorientiertes Programmieren","Programmierprojekte"

DEIN Output: 

"satisfied":2
"llm_reason": Du beherrscht Python, eine objektorientierte Programmiersprache.
"evidence_chunks": [1]
"quote": Fortgeschrittene Kenntnisse in Python


<requirement>
{requirement}
</requirement>
<chunks>
{chunks}
</chunks>
<date>
{date}
</date>
"""

def build_extract_prompt(description: str) -> str:
    return EXTRACT_REQUIREMENTS_PROMPT.format(description=description)

def format_chunks(matches: list[ProfileMatch]) -> str:
    blocks = []
    for number, match in enumerate(matches, start=1):
        blocks.append(f"[{number}] {match.text}")
    return "\n\n".join(blocks)

def build_confirm_prompt(requirement: str, matches: list[ProfileMatch]) -> str:
    return CONFIRM_CHUNKS_PROMPT.format(
        requirement=requirement,
        chunks=format_chunks(matches),
        date=date.today().isoformat()
    )

if __name__ == "__main__":
    matches = search_profile("Erfahrung mit Unsicherheitsquantifizierung")
    print(build_confirm_prompt("Erfahrung mit Unsicherheitsquantifizierung", matches))