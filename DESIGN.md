---
name: Jobby
description: Local, evidence-backed job matching; every score is a tally of requirement boxes.
colors:
  ground: "#ececea"
  card: "#f7f5f2"
  card-hover: "#fbfaf8"
  ink: "#161616"
  ink-2: "#4b4b48"
  ink-3: "#686865"
  hair: "rgba(22, 22, 22, 0.12)"
  hair-strong: "rgba(22, 22, 22, 0.24)"
  wash: "rgba(22, 22, 22, 0.05)"
  signal: "#e5361a"
  signal-ink: "#b42a0e"
  signal-wash: "#f9e2dc"
  partial: "#f4c6ba"
  pending: "#b9b9b5"
typography:
  display:
    fontFamily: "Archivo Variable, Archivo, system-ui, sans-serif"
    fontSize: "clamp(2.375rem, 4.6vw, 3.5rem)"
    fontWeight: 700
    lineHeight: 1.02
    letterSpacing: "-0.03em"
    fontVariation: "'wdth' 106"
  headline:
    fontFamily: "Archivo Variable, Archivo, system-ui, sans-serif"
    fontSize: "clamp(2rem, 4vw, 3rem)"
    fontWeight: 700
    lineHeight: 1.06
    letterSpacing: "-0.025em"
    fontVariation: "'wdth' 104"
  score:
    fontFamily: "Archivo Variable, Archivo, system-ui, sans-serif"
    fontSize: "44px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.03em"
    fontVariation: "'wdth' 104"
  title:
    fontFamily: "Archivo Variable, Archivo, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 102"
  body:
    fontFamily: "Archivo Variable, Archivo, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "'tnum'"
  label:
    fontFamily: "Archivo Variable, Archivo, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.4
rounded:
  base: "2px"
spacing:
  page-x: "clamp(20px, 4vw, 40px)"
  max: "1240px"
  gap-grid: "20px"
  card-pad: "24px"
  section: "48px"
  hero-top: "64px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.ground}"
    rounded: "{rounded.base}"
    padding: "0 16px"
    height: "40px"
  button-primary-hover:
    backgroundColor: "#000000"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "0 16px"
    height: "40px"
  button-quiet-hover:
    backgroundColor: "{colors.wash}"
  button-danger:
    backgroundColor: "{colors.signal-ink}"
    textColor: "#ffffff"
    rounded: "{rounded.base}"
    padding: "0 16px"
    height: "40px"
  button-sm:
    height: "32px"
    padding: "0 12px"
  input:
    backgroundColor: "#ffffff"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "0 12px"
    height: "40px"
  job-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "24px 24px 20px"
  job-card-hover:
    backgroundColor: "{colors.card-hover}"
  box:
    size: "14px"
  box-lg:
    size: "18px"
  box-sm:
    size: "10px"
  box-met:
    backgroundColor: "{colors.ink}"
  box-partial:
    backgroundColor: "{colors.partial}"
  quote:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink-2}"
    padding: "14px 16px"
  notice:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.ground}"
    padding: "10px 8px 10px 16px"
  notice-error:
    backgroundColor: "{colors.signal-ink}"
    textColor: "#ffffff"
---

# Design System: Jobby

## Overview

**Creative North Star: "The Tally Sheet"**

Jobby is a ledger, not a dashboard. Every match score is written as a large heavy number and immediately broken down into a row of small squares, one per judgeable requirement, filled in black, half-toned, outlined in red or left grey. The reader never has to trust a percentage on its own; the boxes beneath it are the proof, and the job page itself turns each box into a line with its verdict and the CV sentence behind it.

The world is quiet and printed: a cool light grey ground, warm off-white cards laid flat on it, near-black ink, hairline rules, 2px corners, no shadows on resting surfaces. One signal red-orange is reserved for the things that matter: the strongest matches, the brand square, the progress segment that runs along the black rule, and missed requirements. Archivo carries everything, pushed wide and heavy for headlines and figures, regular for the interface. The interface language is German throughout.

Density is moderate: a three-column card grid on desktop, generous top padding on page heads, tight internal rhythm inside cards. Motion is functional and sparse: cards rise in once, and a box only "lands" with a small scale-in when a verdict is actually arriving.

**Key Characteristics:**
- Scores always decompose into requirement boxes (met / partial / missed / pending).
- One signal red, used for strong matches, progress, the brand mark and misses only.
- Flat paper surfaces with hairline rules; elevation only for overlays (dialog, notices).
- Archivo with width axis: wide (102-106%) and tight-tracked for display, normal width for UI.
- A full-width black rule under page heads that doubles as the progress bar (and the score bar on a job).
- 2px corners everywhere; squares are the native shape.

## Colors

A neutral grey-and-paper ramp with one hot red-orange signal split into a fill value and a text-safe ink value.

### Primary
- **Signal Red-Orange** (`signal`): large score figures of strong matches (at or above the good-match threshold), the brand square, the progress/score segment on the rule, the missed-requirement box outline, the card arrow, the loader's "signal" tone, drag-over border. Fill and large-type use only.
- **Signal Ink** (`signal-ink`): the darker red for small text and thin borders on light grounds: active nav link, "Neu" flag, field errors, the warning tag outline, "nicht erfüllt" verdict text, the danger button and error notices.
- **Signal Wash** (`signal-wash`): pale red ground for callouts, the offline banner, drop-zone drag-over and text selection.
- **Partial Blush** (`partial`): fill of the partially-met requirement box. It sits between ink and empty so the tally reads as a gradient of fit.

### Neutral
- **Cool Ground** (`ground`): page background; also the text color on ink surfaces (primary buttons, notices, file icons).
- **Warm Card** (`card`): cards, quotes, the search panel, dialogs, chunk rows. Hover lifts to **Card Hover** (`card-hover`), a lighter paper, never a shadow.
- **Ink** (`ink`): body text, met boxes, the rule, primary buttons, focus rings.
- **Ink 2** (`ink-2`): secondary text: meta lines, captions, reasons, labels.
- **Ink 3** (`ink-3`): tertiary text: counts, dates, placeholders, notes.
- **Pending Grey** (`pending`): outline of unjudged requirement boxes, idle loader cells and todo step marks.
- **Hairline** (`hair`) and **Strong Hairline** (`hair-strong`): row dividers and section/topbar rules respectively; `hair-strong` also outlines quiet buttons and inputs.
- **Wash** (`wash`): hover fill for quiet buttons, icon buttons and the search trigger.

### Named Rules
**The Two Reds Rule.** `signal` is for fills, outlines of graphic marks and type at 28px and up; anything smaller that must be read in red uses `signal-ink`.

**The Earned Red Rule.** Red marks a strong match, progress, the brand or a miss. A middling score stays ink; red is never decoration.

## Typography

**Display Font:** Archivo Variable (with Archivo, system-ui, sans-serif)
**Body Font:** Archivo Variable (same family)

**Character:** One grotesque doing two jobs: widened with `font-stretch` and tightly tracked it becomes a heavy poster voice for headlines and scores; at normal width and weight it is a plain, legible UI face. Tabular figures are on globally so scores and counts align.

### Hierarchy
- **Display** (700, clamp(2.375rem, 4.6vw, 3.5rem), 1.02, stretch 106%, -0.03em): the Für dich hero headline; page heads (Gemerkt, Dokumente) use a near-identical clamp(2.25rem, 4.4vw, 3.25rem) at 1.04.
- **Headline** (700, clamp(2rem, 4vw, 3rem), 1.06, stretch 104%, -0.025em, max 22ch): job title on the detail page.
- **Score** (700, 44px on cards, clamp(3.5rem, 6vw, 4.5rem) on detail, stretch 104%, -0.03 to -0.04em): match percentage; the % unit is set smaller (30px / 40px) on the same baseline. Hero figures use 28px / 680.
- **Title** (650, 18px, 1.25, stretch 102%): card titles (two-line clamp); section titles step to 20px (requirement groups, empty states) and 16px (Dokumente sections); dialog titles 22px / 700.
- **Body** (400, 15px, 1.5): running text, posting text (max 76ch), requirement text at 16px / 520 (max 70ch), reasons at 14px.
- **Label** (400-600, 12-14px): nav and tabs 14px, buttons 14px / 550, captions and meta 13px, counts and legends 12px. Sentence case; never uppercase or letter-spaced.

### Named Rules
**The Stretch Rule.** Width is the display lever: headings and figures widen to 102-106% and track negative; UI text stays at default width and tracking.

**The Weight Ladder Rule.** Hierarchy steps by weight (400 / 520 / 550 / 600 / 650 / 700) as much as size; the variable axis is used for intermediate weights rather than adding colors.

## Layout

Single centered column, max 1240px, horizontal padding clamp(20px, 4vw, 40px). The top bar is 60px tall with a strong hairline beneath: brand left, nav next to it (24px gaps), CV status pushed right.

Page heads open with 64px top padding. On Für dich the head is a two-column grid (headline left, figures right, aligned to the bottom), followed 40px later by the black rule, an optional live task line, then a toolbar with filter tabs left and the search trigger right. Cards sit in a 3-column grid with 20px gaps. The job detail page is a two-column head (title and actions left, big score with its score rule and legend right), then requirement groups 48px apart, each a list of rows in a fixed grid (box 18px / text / 120px verdict) divided by hairlines. Dokumente is a 400px side column next to a fluid column.

Spacing rhythm is multiples of 4: 4 / 8 / 12 / 16 / 20 / 24 / 32 / 40 / 48 / 64 / 96.

Responsive breakpoints:
- **1040px**: card grid drops to 2 columns.
- **860px**: hero, detail head and Dokumente grid collapse to one column; hero top padding 40px; CV status text hides, leaving the icon square.
- **640px**: single-column cards with 12px gaps and no minimum height; toolbar stacks; tabs wrap; requirement rows move the verdict above the text; search actions go full width; the live box feed in the task line hides; notices span the viewport.

## Elevation & Depth

Flat by default. Resting surfaces separate by tone (paper card on grey ground) and by hairlines, never by shadow. Interactive emphasis uses inset strokes drawn with `box-shadow` (a 1.5px ink inset for the card currently being matched, a 2px ink ring when a card holds focus), which are lines, not depth. Real shadows exist only for things that float above the page.

### Shadow Vocabulary
- **Dialog** (`box-shadow: 0 24px 64px rgba(0, 0, 0, 0.18)`), with a `rgba(22, 22, 22, 0.32)` backdrop: confirmation dialogs (CV switch, deletes).
- **Notice** (`box-shadow: 0 8px 24px rgba(0, 0, 0, 0.14)`): toast notices bottom-left.

### Named Rules
**The Flat Paper Rule.** Cards, panels and quotes never cast shadows; hover lightens the paper, focus draws an ink ring. Only overlays float.

## Shapes

Everything is square or near-square: a single 2px radius on buttons, inputs, cards, tags and the dialog. The requirement box, the brand mark, the loader cells, step marks and file/CV icon tiles are true squares with no radius. Borders are hairlines (1px) for structure and 1.5px insets for the box outlines; the drop zone is the only dashed line. The posting text uses square list markers, echoing the boxes.

**The Square Rule.** If a status needs a mark, it is a square in one of the four box states, not a dot, ring or pill.

## Components

### Requirement Boxes (signature)
The tally that replaces a match badge. One square per judgeable requirement (soft skills excluded), must-requirements first, then a 10px gap, then nice-to-haves.
- **Sizes:** 14px on cards (4px gaps), 18px in large groups and requirement rows (5px gaps), 10px in legends and the live feed.
- **Met:** solid ink. **Partial:** solid partial blush. **Missed:** transparent with a 1.5px signal inset. **Pending:** transparent with a 1.5px pending-grey inset.
- **Transition:** fill and outline change over the mid duration on the shared ease.
- **Landing:** a 320ms scale-from-0.55 with fade, applied only where a verdict is arriving: boxes in the card currently being matched, the live feed in the task line, and chunk boxes during CV indexing. Static lists never animate their boxes.
- **Accessibility:** each group is a single `role="img"` with a German count label ("Muss-Anforderungen: 3 erfüllt, 1 nicht erfüllt").

### The Rule (progress and score bar)
A full-width 2px ink line under page heads. Its red segment (4px tall, overhanging 1px each side) is the meaning:
- **Static:** a 24px red stub at the left edge (Gemerkt, Dokumente).
- **Running:** the segment scales across the width with task progress (minimum 2%), 600ms transitions.
- **Indeterminate:** a 28%-wide segment scans across in 1.4s on the shared ease.
- **Score (job detail):** the segment's width is the match score, growing from zero on entry over 700ms.

### Loader
Three 6px squares that fill in turn (960ms cycle, 160ms offsets, stepped, not eased), outline in pending grey, fill in ink or signal depending on context. Shrinks to 4px cells inside step marks. Used in place of spinners everywhere.

### Buttons
- **Shape:** 2px corners, 40px tall (32px small), 16px / 12px horizontal padding, 14px / 550 label.
- **Primary:** ink fill, ground text; hover goes to pure black.
- **Quiet:** transparent with a strong hairline; hover adds the wash.
- **Danger:** signal-ink fill, white text; only for destructive confirmations.
- **Press:** scale 0.97 on the fast duration. **Disabled:** 45% opacity.
- **Icon button:** 32px square, ink-3 icon, hover to ink with wash, press scale 0.94. Icons are Lucide line icons at 16-18px, stroke 1.75.

### Cards / Containers
- **Job card:** warm card fill, 2px corners, no border, 24px / 24px / 20px padding, 236px minimum height. Order: score (with "Match" label) and flags, title, company and place, requirement boxes with a must caption, footer with workplace and relative date plus a red arrow that nudges 3px right on hover. The whole card is one link via a stretched pseudo-element; the bookmark sits above it.
- **States:** good match turns the score red; unmatched shows "Noch nicht abgeglichen" in ink-3; the card being matched gets an ink inset stroke and a signal loader.
- **Entrance:** rise 10px and fade over the slow duration, staggered 45ms per index, index capped at 8.
- **Skeleton:** the same card with breathing blocks (score, title, meta, boxes, foot).
- **Quote / chunk rows / search panel:** card fill, 1px hairline where they sit on card-adjacent grounds, no radius.

### Inputs / Fields
- **Style:** 40px, white fill, strong hairline, 2px corners, 15px text, label above at 13px ink-2.
- **Focus:** 2px ink outline flush with an ink border. **Hover:** border darkens to ink-3.
- **Error:** message below in signal-ink, 14px.

### Navigation
- **Top bar:** red 14px brand square plus "Jobby" (18px / 700, stretch 104%). Nav links at 14px ink; hover ink-2; active in signal-ink with no underline or pill. Counts sit beside labels at 12px ink-3.
- **Filter tabs:** text-only, 14px ink-2; selected goes ink at 650 weight; counts at 12px. No underline, no chip.
- **CV status:** right-aligned label and filename beside a 32px ink square with a file icon; the text hides under 860px.

### Requirement Row (job detail)
Grid of box (18px), body and a right-aligned verdict word (13px / 600): ink for erfüllt, ink-2 for teilweise, signal-ink for nicht erfüllt, ink-3 regular for unbewertet. Body carries the requirement (16px / 520), a meta line (12px ink-3, where an unverified quote gets a 20px signal-ink outlined warning tag, "Beleg nicht verifiziert"), the reason, and an expandable evidence list of quotes (card fill, hairline, 14px text, source at 12px).

### Notices and Dialog
Notices are ink bars (error variant signal-ink) bottom-left, entering with an 8px rise. The dialog is a 520px card-colored panel with 28px padding, 22px wide-set title and right-aligned actions, entering from 6px below at 0.98 scale over 200ms.

## Do's and Don'ts

### Do:
- **Do** show a score only together with its requirement boxes or a path to them.
- **Do** use the four box states (met / partial / missed / pending) for any requirement-level status, at 10, 14 or 18px.
- **Do** use `signal` for fills and figures, `signal-ink` for small red text and thin borders.
- **Do** put progress on the black rule's red segment rather than adding a separate progress bar.
- **Do** use the three-box loader for waiting states.
- **Do** keep motion on the one ease curve `cubic-bezier(0.22, 1, 0.36, 1)` and the fast / mid / slow durations (140 / 240 / 420ms).
- **Do** animate a box landing only where a verdict is arriving live.
- **Do** cap entrance staggers at 8 items (45ms steps).
- **Do** keep state and feedback under reduced motion but drop travel: entrances and box landings become fades, the indeterminate rule becomes a breathing full-width segment, press scales and the expanding search panel stop moving.
- **Do** write interface copy in German, sentence case.

### Don't:
- **Don't** reduce a match to a single percentage badge or ring with nothing behind it.
- **Don't** put shadows on cards, panels or quotes; only the dialog and notices float.
- **Don't** use corner radii other than 2px, or round the requirement boxes.
- **Don't** turn red for middling scores or decoration.
- **Don't** use tag chips, logo tiles or spinners on job cards.
- **Don't** set UI labels in uppercase or with wide letter-spacing.
