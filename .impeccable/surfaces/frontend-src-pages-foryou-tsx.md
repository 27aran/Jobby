---
version: 1
slug: "frontend-src-pages-foryou-tsx"
primary_target: "frontend/src/pages/ForYou.tsx"
related_targets: ["frontend/src/pages/JobDetail.tsx","frontend/src/pages/Documents.tsx"]
---

# Surface: Jobby app (Für dich, Stelle, Gemerkt, Dokumente)

Mode: Operate. Build path: code-led (no image generation available).

Audience and task: one job seeker on their own machine checks which fetched postings fit their CV, opens a job to read requirement-level verdicts with quoted evidence, bookmarks some, starts searches/matching, swaps the CV. Long runs (indexing, fetching, matching) must show live progress.

Constraints: German UI. Scores, verdicts and evidence come from the pipeline as-is; nothing invented. No Bewerbungen page. Switching CV deletes match results and must be confirmed.

## Direction contract

THESIS: A job list where every card is a tally of requirement boxes, not a vague percentage badge; the score always decomposes into the boxes behind it. Refuses the category default of logo-tile cards with tag chips and a single "AI match" ring.

OWN-WORLD: Cool light grey ground (#ECECEA), warm off-white cards, near-black ink, one signal red-orange used for the strongest matches, the brand square and progress. Archivo, heavy and tight for display, regular for UI. Square requirement boxes (filled / half / red outline / grey outline) are the component language; hairline rules, no shadows, square-ish 2px corners.

STORY: The user sees how many postings fit well, scans the ranked cards by score and must-requirement boxes, filters (Muss erfüllt, Home-Office, Neu), opens one to read each verdict with the CV sentence that proves it, bookmarks, and can start a search or a re-match from the same screen.

FIRST VIEWPORT: Top bar (red square + Jobby wordmark, nav Für dich / Gemerkt / Dokumente, CV status at right). Left: large two-line headline "3 Stellen passen gut zu deinem Lebenslauf." Right: two figures (Stellen geprüft, Anforderungen). Under it a full-width black rule whose red segment is the task progress bar, then filter tabs left and the search summary button right (primary action: opens search). Then a 3-column card grid.

FORM: seed: none (pinned) — user: "Erstelle ein frontend so wie dieses ca." with the attached Jobby dashboard screenshot. Signature move: requirement boxes that fill in live as matching judges each requirement, and the rule-as-progress-bar.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
