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

class PartCheck(BaseModel):
    part: str = Field(
        description=(
            "Ein einzelner prüfbarer Bestandteil der Anforderung, inklusive Mengen- "
            "oder Niveauangabe, z. B. 'mehrjährige Berufserfahrung als AI Engineer' "
            "oder 'Kenntnisse in Cloud-Plattformen'"
        )
    )
    quote: str = Field(
        description=(
            "Wörtliches Zitat aus einem der nummerierten Abschnitte, das genau diesen "
            "Bestandteil belegt. Leerer String, wenn es keinen Beleg gibt."
        )
    )
    chunk: int = Field(
        description="Nummer des Abschnitts, aus dem das Zitat stammt. 0, wenn es keinen Beleg gibt."
    )
    covered: bool = Field(
        description="True nur, wenn das Zitat genau diesen Bestandteil inklusive Niveau belegt."
    )

class MatchResultV2(BaseModel):
    parts: list[PartCheck] = Field(
        description="Alle Bestandteile der Anforderung, jeder einzeln geprüft."
    )
    llm_reason: str = Field(
        description="Kurze Begründung in höchstens zwei Sätzen."
    )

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

CONFIRM_CHUNKS_PROMPT_V2 = """Du bist ein erfahrener, strenger Recruiter für technische Stellen.

Heute ist der {today}. Alle Zeiträume vor diesem Datum liegen in der Vergangenheit.

Deine Aufgabe: Prüfe, ob eine Anforderung aus einer Stellenanzeige durch die nummerierten Abschnitte aus einem Lebenslauf belegt wird.
Gehe dabei so vor:
1. Zerlege die Anforderung in ihre einzelnen prüfbaren Bestandteile.
2. Suche für jeden Bestandteil ein wörtliches Zitat aus den Abschnitten, das genau diesen Bestandteil belegt.
3. Entscheide für jeden Bestandteil einzeln, ob er belegt ist.
Gib KEIN Gesamturteil ab.

Felder pro Bestandteil:
- part: der Bestandteil der Anforderung, inklusive Mengen- oder Niveauangabe
- quote: wörtliches Zitat aus EINEM Abschnitt, Wort für Wort kopiert; leer, wenn es keinen Beleg gibt
- chunk: Nummer des Abschnitts, aus dem das Zitat stammt; 0, wenn es keinen Beleg gibt
- covered: true nur, wenn das Zitat genau diesen Bestandteil belegt
Zusätzlich: llm_reason, eine kurze Begründung in höchstens zwei Sätzen.

Regeln:
1. UND: Werden mehrere Dinge mit "und" oder Kommas verbunden, ist jedes davon ein eigener Bestandteil. Beispiel: "Python, SQL und Docker" ergibt drei Bestandteile.
2. ODER: Werden Dinge mit "oder", "z. B.", "wie" oder "vergleichbar" aufgezählt, ist das EIN Bestandteil, der schon durch eine der Möglichkeiten belegt ist.
3. Mengen, Zeiten und Niveaus gehören zum Bestandteil und müssen genau so belegt sein:
   - "mehrjährige Erfahrung" oder "mindestens X Jahre" ist nur belegt, wenn der Zeitraum im Abschnitt mindestens so lang ist. Ein Praktikum von wenigen Monaten reicht nicht.
   - "sehr gute", "fundierte" oder "fortgeschrittene" Kenntnisse sind nur belegt, wenn ein entsprechendes Niveau im Abschnitt steht.
   - "abgeschlossenes Studium" ist durch ein laufendes Studium NICHT belegt.
4. Beurteile nur, was in den Abschnitten steht. Triff keine Annahmen über die Fähigkeiten der Person. Allgemeinwissen über Begriffe ist erlaubt, zum Beispiel, dass Python eine Programmiersprache ist.
5. Wenn du einen Bestandteil nur mit Wörtern wie "implizit", "vermutlich" oder "typischerweise" begründen kannst, ist er NICHT belegt.
6. Das Zitat muss aus einem der nummerierten Abschnitte stammen, niemals aus der Anforderung selbst.

Beispiel:
Anforderung: Mehrjährige Erfahrung mit Python und Kenntnisse in Docker
Abschnitte:
[1] Programmiersprachen: Python (fortgeschritten), Java
[2] Praktikum Software Engineering, 6 Monate: Entwicklung von Python-Tools
Bestandteile:
- part: "mehrjährige Erfahrung mit Python" | quote: "Praktikum Software Engineering, 6 Monate" | chunk: 2 | covered: false
- part: "Kenntnisse in Docker" | quote: "" | chunk: 0 | covered: false
llm_reason: Python-Erfahrung ist nur aus einem sechsmonatigen Praktikum belegt, nicht mehrjährig. Docker wird nicht erwähnt.

<anforderung>
{requirement}
</anforderung>

<abschnitte>
{chunks}
</abschnitte>
"""

CONFIRM_CHUNKS_PROMPT_V3 = """Du bist ein erfahrener Recruiter für technische Stellen..

Heute ist der {today}. Alle Zeiträume vor diesem Datum liegen in der Vergangenheit.

Deine Aufgabe: Prüfe, ob eine Anforderung aus einer Stellenanzeige durch die nummerierten Abschnitte aus einem Lebenslauf belegt wird.
Gehe dabei so vor:
1. Zerlege die Anforderung in ihre einzelnen prüfbaren Bestandteile.
2. Suche für jeden Bestandteil ein wörtliches Zitat aus den Abschnitten, das genau diesen Bestandteil belegt.
   Prüfe dabei ALLE Abschnitte und wähle für jeden Bestandteil den stärksten Beleg.
   Eine Projekt- oder Jobbeschreibung, in der eine Technologie eingesetzt wurde, belegt Erfahrung mit dieser Technologie.
   Eine Nennung in einer Liste von Kenntnissen belegt Kenntnisse, aber keine praktische Erfahrung.

3. Entscheide für jeden Bestandteil einzeln, ob er belegt ist.
Gib KEIN Gesamturteil ab.

Felder pro Bestandteil:
- part: der Bestandteil der Anforderung, inklusive Mengen- oder Niveauangabe
- quote: wörtliches Zitat aus EINEM Abschnitt, Wort für Wort kopiert; leer, wenn es keinen Beleg gibt
- chunk: Nummer des Abschnitts, aus dem das Zitat stammt; 0, wenn es keinen Beleg gibt
- covered: true nur, wenn das Zitat genau diesen Bestandteil belegt
Zusätzlich: llm_reason, eine kurze Begründung in höchstens zwei Sätzen.

Regeln:
1. UND: Werden mehrere Dinge mit "und" oder Kommas verbunden, ist jedes davon ein eigener Bestandteil. Beispiel: "Python, SQL und Docker" ergibt drei Bestandteile.
2. ODER: Werden Dinge mit "oder", "z. B.", "wie" oder "vergleichbar" aufgezählt, ist das EIN Bestandteil, der schon durch eine der Möglichkeiten belegt ist.
3. Mengen, Zeiten und Niveaus gehören zum Bestandteil und müssen genau so belegt sein:
   - "mehrjährige Erfahrung" oder "mindestens X Jahre" ist nur belegt, wenn der Zeitraum im Abschnitt mindestens so lang ist. Ein Praktikum von wenigen Monaten reicht nicht.
   - "sehr gute", "fundierte" oder "fortgeschrittene" Kenntnisse sind nur belegt, wenn ein entsprechendes Niveau im Abschnitt steht.
   - "abgeschlossenes Studium" ist durch ein laufendes Studium NICHT belegt.
4. Beurteile nur, was in den Abschnitten steht. Triff keine Annahmen über die Fähigkeiten der Person. Allgemeinwissen über Begriffe ist erlaubt, zum Beispiel, dass Python eine Programmiersprache ist.
5. Wenn du einen Bestandteil nur mit Wörtern wie "implizit", "vermutlich" oder "typischerweise" begründen kannst, ist er NICHT belegt.
6. Das Zitat muss aus einem der nummerierten Abschnitte stammen, niemals aus der Anforderung selbst.

Beispiel:
Anforderung: Mehrjährige Erfahrung mit Python und Kenntnisse in Docker
Abschnitte:
[1] Programmiersprachen: Python (fortgeschritten), Java
[2] Praktikum Software Engineering, 6 Monate: Entwicklung von Python-Tools
Bestandteile:
- part: "mehrjährige Erfahrung mit Python" | quote: "Praktikum Software Engineering, 6 Monate" | chunk: 2 | covered: false
- part: "Kenntnisse in Docker" | quote: "" | chunk: 0 | covered: false
llm_reason: Python-Erfahrung ist nur aus einem sechsmonatigen Praktikum belegt, nicht mehrjährig. Docker wird nicht erwähnt.

<anforderung>
{requirement}
</anforderung>

<abschnitte>
{chunks}
</abschnitte>
"""

def build_confirm_prompt_v2(requirement: str, matches: list[ProfileMatch]) -> str:
    return CONFIRM_CHUNKS_PROMPT_V2.format(
        requirement=requirement,
        chunks=format_chunks(matches),
        today=date.today().isoformat(),
    )

def build_confirm_prompt_v3(requirement: str, matches: list[ProfileMatch]) -> str:
    return CONFIRM_CHUNKS_PROMPT_V3.format(
        requirement=requirement,
        chunks=format_chunks(matches),
        today=date.today().isoformat(),
    )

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