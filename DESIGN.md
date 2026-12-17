---
name: AI Cart, team presentation sheets
description: A printed timing sheet for one car. Every claim is a row with a measured number, its unit and its condition.
colors:
  best-purple: "#7B1FA2"
  finished-green: "#14803C"
  caution-yellow: "#F2C200"
  ink: "#111111"
  paper: "#FFFFFF"
  soft-ink: "#474747"
  grid-grey: "#7A7A7A"
typography:
  display:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "54pt"
    fontWeight: 700
  headline:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "36pt"
    fontWeight: 700
  title:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "24pt"
    fontWeight: 700
  figure:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "16pt"
    fontWeight: 700
  body:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "14pt"
    fontWeight: 400
  label:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "12pt"
    fontWeight: 700
  caption:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "11pt"
    fontWeight: 400
  footer:
    fontFamily: "Arial, Helvetica, sans-serif"
    fontSize: "10pt"
    fontWeight: 400
spacing:
  page-margin: "0.6in"
  rail-top: "0.5in"
  rail-height: "0.34in"
  column-gap: "0.5in"
  row: "0.48in"
  row-two-line: "0.72in"
  cell-inset: "0.1in"
components:
  rail-cell:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.caption}"
    height: "{spacing.rail-height}"
  rail-cell-current:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.caption}"
    height: "{spacing.rail-height}"
  rail-cell-on-purple:
    backgroundColor: "{colors.best-purple}"
    textColor: "{colors.paper}"
    typography: "{typography.caption}"
    height: "{spacing.rail-height}"
  rail-cell-current-on-purple:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.best-purple}"
    typography: "{typography.caption}"
    height: "{spacing.rail-height}"
  sheet-row:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    height: "{spacing.row}"
  mark-finished:
    backgroundColor: "{colors.finished-green}"
    textColor: "{colors.paper}"
    typography: "{typography.figure}"
  mark-caution:
    backgroundColor: "{colors.caution-yellow}"
    textColor: "{colors.ink}"
    typography: "{typography.figure}"
  mark-best:
    backgroundColor: "{colors.best-purple}"
    textColor: "{colors.paper}"
    typography: "{typography.figure}"
  mark-submitted:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.figure}"
  result-cell:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    height: "0.5in"
    padding: "0 0.12in"
  result-cell-finished:
    backgroundColor: "{colors.finished-green}"
    textColor: "{colors.paper}"
    height: "0.5in"
    padding: "0 0.12in"
---

# Design System: AI Cart, team presentation sheets

## Overview

**Creative North Star: "Výsledková listina z časomíry" (the printed timing sheet from race control)**

This system covers the team's presentation artifacts: the six-slide deck `prezentace/MozekSit_trenink_a_technologie.pptx` and the one-page submission sheet `prezentace/Prezentace.pdf`. It does not describe the pygame game UI. Both artifacts look like a sheet that race control prints after a session: white paper, black Arial, hairline rules, and figures set in cells. A claim is a row with a label and a measured value. Nothing is decoration.

The page is dense and flat. Structure comes from rules and alignment, not from containers. A rail of cells sits at one fixed height at the top of every page and says where the reader is. Colour appears only where a value has a state: best, finished, or caution. The one place where colour is used at page scale is the cover slide, which is one flat purple field.

The system rejects the usual look of an "AI" deck: a dark navy ground, a neon network picture and bullet lists. The network is drawn as a plain ink diagram with its numbers counted.

**Key Characteristics:**
- White paper, ink text, hairline rules. No shadows, no gradients, no rounded corners.
- One face, Arial, so the files open on any computer without font installation.
- Three timing colours with fixed jobs, plus a solid ink strike for the one selected cell.
- Every figure carries its unit and the condition it was measured under.
- Figures are line drawings made from real data, in ink.
- Text is rows and sentences. There are no bullet lists.

## Colors

The palette is paper and ink, plus the three mark colours of a timing screen. Each mark colour has one job.

### Primary
- **Best-Lap Purple** (`best-purple`): marks the best value in a column, for example the best mean time among agents that finished every track. It is also the full-bleed ground of the cover slide. That flood is the single use of colour that is not a state mark.

### Secondary
- **Finished Green** (`finished-green`): a count cell where every lap finished (250 of 250). Text on it is paper.

### Tertiary
- **Caution Yellow** (`caution-yellow`): a count cell where some laps did not finish. Text on it is ink, not paper.

### Neutral
- **Ink** (`ink`): all primary text, hairline rules, walls and track lines in figures, and the solid strike.
- **Paper** (`paper`): the page ground, and text on ink, green and purple.
- **Soft Ink** (`soft-ink`): captions, figure labels, footers, the slide number, sensor rays and leader lines.
- **Grid Grey** (`grid-grey`): the thinnest lines only: network connections, dividers between input cells, the frame of a circuit thumbnail.

### Named Rules
**The State-Only Rule.** A colour on a value means a state: purple is best, green is all finished, yellow is some not finished. A value with no state stays ink on paper. The purple cover field is the one exception, and it happens once per deck.

**The Strike Rule.** The one selected cell in a row of peers is struck solid: ink ground, paper text. In the rail the struck cell is also bold. It marks the current section in the rail, the submitted agent in the result list, the team cell on the submission sheet, and the active command among the four outputs. On the purple cover the strike inverts to a paper ground with purple text.

## Typography

**Display Font:** Arial (with Helvetica, sans-serif)
**Body Font:** Arial (with Helvetica, sans-serif)

**Character:** One system face in two weights, regular and bold. Arial is a deliberate constraint. The deck must open in the teacher's PowerPoint with no font installation, and Arial is also the face of a printed timing sheet. Hierarchy comes from size and weight only.

### Hierarchy
- **Display** (bold, 54 pt): the cover title, paper on purple. The cover's single result figure is bold 40 pt.
- **Headline** (bold, 36 pt): the title of a content slide, ink, top left under the rail. The one-page sheet uses bold 29 pt for the same role because it holds a whole deck on one page.
- **Title** (bold, 24 pt): one key line on a slide, for example the model formula. The cover subtitle uses 24 pt regular.
- **Figure** (bold, 16 pt): numbers in mark cells and result-list rows. Result cells on the one-page sheet use bold 21 pt.
- **Body** (regular, 14 pt): row values and sentences. Row labels are 14 pt bold. The one-page sheet uses 12.5 pt for the same role.
- **Label** (bold, 12 pt): table column heads and the head above a sheet. Figure annotations use 12 pt regular in soft ink.
- **Caption** (regular, 11 pt): rail cells, figure captions and method notes in soft ink. The current rail cell is bold.
- **Footer** (regular, 10 pt): footer line, slide number and the smallest figure labels, in soft ink.

### Named Rules
**The Unit Rule.** A number never stands alone. It carries its unit and its condition: "250 z 250", "25,0 s", "auto širší o 2 px na každou stranu". A non-breaking space joins the number to its unit. Decimals use the Czech comma, and negative numbers use a true minus sign.

**The Statement Rule.** The title of a content slide is a full statement that the slide then proves, for example "Auto čte 9 vzdáleností a dává 4 povely". It is not a topic word.

**The No-List Rule.** There are no bullet lists. Parallel items become rows of a sheet with a bold label and a value.

## Layout

The page is 13.333 in by 7.5 in (16:9) with a 0.6 in side margin. The same page size serves the deck and the one-page sheet.

- **Rail:** top at 0.5 in, height 0.34 in, full content width. This position is the same on every page.
- **Title:** starts under the rail (1.08 in on content slides).
- **Content:** starts at 2.25 in on content slides.
- **Footer:** on the deck's content slides, one 10 pt line at 6.78 in with the team, the event and the date, and the slide number at the right margin on the same line. The cover has no footer. The one-page sheet has a 10 pt method note in that place.
- **Two columns:** on the deck's two-column slides the right column starts at x 7.0 in on every slide, with a 0.5 in gap to the left column. The one-page sheet uses a 5.3 in left column and the same 0.5 in gap. A ranked table runs the full content width.
- **Row rhythm:** a sheet row is 0.48 in for one line and 0.72 in for two lines. Result-list rows are 0.54 in. Text sits 0.1 in inside its column.
- **Alignment:** labels and prose are left-aligned. Numbers and their column heads are right-aligned.

Density is high but even. Space comes from the row rhythm, not from large empty areas. The format is fixed for print and projection, so there are no responsive rules.

## Elevation & Depth

The system is flat. There are no shadows, no gradients, no blur and no overlapping layers. Order on the page comes from rule weight, bold type and the solid strike.

### Named Rules
**The Flat Paper Rule.** Nothing rises off the page. If an item must stand out, strike it solid or give it a mark colour that states its condition.

## Shapes

Every corner is square (radius 0). Cells are rectangles. The only round forms are data points: small filled dots where a sensor ray meets a wall, and the circles of network nodes.

Rules have three weights:
- **Hairline, 0.75 pt:** row rules and rail borders in ink; sensor rays and leader lines in soft ink; the frame of a circuit thumbnail in grid grey. This is the default.
- **Heavy, 1.5 pt ink:** the top and bottom of a ranked table, a section head underline on the one-page sheet, and the top and bottom of a result cell.
- **Fine, 0.5 pt grid grey:** network connections and dividers between input cells.

Lines in figures that stand for walls or a track are 2.25 pt ink.

## Components

### Rail (navigation)
A single row of bordered cells at the fixed rail position, 11 pt, centred text, 0.75 pt ink border on every cell. In the deck it has six equal cells, one per section (Úvod, Úloha, Model, Trénink, Výsledky, Odolnost), and the current cell is struck solid. On the one-page sheet it has four cells that identify the submission (team, agent, model file, event and date), and the team cell is struck. On the purple cover the rail inverts: paper borders and text, and the current cell is paper with purple text.

### Sheet (label and value rows)
The basic container for facts. Each row has a hairline above it, a bold label column and a regular value column. A final hairline closes the sheet. There is no fill and no outer frame. A row may carry a mark: its value then becomes a right-aligned figure in a filled cell.

### Mark cell
A filled rectangle behind one right-aligned bold figure, inset inside the row so the hairlines stay visible (about 0.07 in above and below). Green means all finished, yellow means some not finished, purple means the best value, and ink means the submitted item. In the deck it is 1.2 in wide in the ranked table and 1.7 in wide in a sheet row.

### Ranked table (result list)
A full-width table with a 1.5 pt rule at the top and bottom and a hairline above each row. Column heads are 12 pt bold. Names and figures are 16 pt bold, and the description column is 14 pt regular. Under it come a legend of small square swatches (0.22 in) with 12 pt labels that names every mark, one bold sentence that states the conclusion, and one soft-ink note that states how the order and the time were computed.

### Result cell
A wide cell, 0.5 in high, with a 1.5 pt rule above and below, a label at the left and a large bold figure at the right. On the cover it is a single cell in paper on purple, set at the bottom right. On the one-page sheet three cells sit in a row above the footer, and a cell whose result is "all finished" is filled green.

### Output cells
Four stacked rows for the four commands (plyn, brzda, vlevo, vpravo), name at the left and value at the right, hairline between rows. The command whose value is above 0.5 is struck solid.

### Input cells
One row of nine equal cells between two hairlines, with fine grey dividers. Each cell is right-aligned: the angle in 10 pt soft ink above, the distance in 13 pt bold below.

### Line figure
A drawing made from real data, in ink only. Walls and tracks are 2.25 pt lines. Sensor rays are 0.75 pt soft-ink lines that end in a small ink dot at the wall. The car is a small solid ink rectangle. Labels are 10 to 12 pt soft ink and sit next to the item they name, or are pinned to it by a hairline leader. A one- or two-sentence caption under the figure explains the symbols. A circuit thumbnail is a square with a hairline grid-grey frame, the route as one 2.25 pt line, and a small open square at the start.

## Do's and Don'ts

### Do:
- **Do** put the rail at 0.5 in from the top on every page and strike exactly one cell.
- **Do** give every number its unit and its condition, in the cell or in the column head.
- **Do** use purple, green and yellow only for their fixed states.
- **Do** use ink text on yellow and paper text on green, purple and ink.
- **Do** write the title of a content slide as a full statement.
- **Do** set parallel facts as sheet rows with a bold label.
- **Do** draw figures as ink lines from real project data, with labels next to the items they name.
- **Do** keep Arial for every text so the files open without font installation.

### Don't:
- **Don't** use a colour for emphasis, decoration or grouping. A coloured cell must mean best, finished or caution.
- **Don't** flood a page with colour, except the one purple cover.
- **Don't** add shadows, gradients, rounded corners or boxed panels with their own fill around groups of content. Filled square cells that carry a state are part of the system.
- **Don't** use photographs, raster pictures, icons or decorative illustration. Line figures drawn from data are part of the system.
- **Don't** use bullet lists.
- **Don't** show a figure without its unit, or a result without the condition it was measured under.
- **Don't** add a second typeface or a font that needs installation.
