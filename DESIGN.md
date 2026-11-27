---
name: ConfDesk Admin
description: Conference and paper review admin, set like printed conference proceedings.
colors:
  ink: "#13307a"
  ink-hover: "#0e2560"
  ink-soft: "#e7ecf8"
  proceedings-yellow: "#ffd100"
  yellow-soft: "#fff5c2"
  on-yellow-muted: "#34497f"
  ground: "#f3f4f7"
  surface: "#ffffff"
  surface-2: "#f1f3f8"
  text: "#121933"
  muted: "#535b72"
  line: "#dfe3ec"
  line-strong: "#c6ccda"
  ok: "#0d7350"
  bad: "#b42d29"
  warn: "#8c5208"
  info: "#1f55b0"
  gray: "#525a6b"
  dark-ground: "#0b1022"
  dark-surface: "#111831"
  dark-band: "#13307a"
  dark-rail: "#0a1638"
typography:
  page-title:
    fontFamily: "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.02em"
  section-title:
    fontFamily: "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "19px"
    fontWeight: 700
    lineHeight: 1.3
  body:
    fontFamily: "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  byline:
    fontFamily: "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "11.5px"
    fontWeight: 600
    letterSpacing: "0.07em"
rounded:
  sm: "4px"
  md: "6px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    padding: "7px 14px"
    height: "36px"
  button-primary-hover:
    backgroundColor: "{colors.ink-hover}"
  nav-item-active:
    backgroundColor: "{colors.proceedings-yellow}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
  header-band:
    backgroundColor: "{colors.proceedings-yellow}"
    textColor: "{colors.ink}"
    padding: "26px 32px 22px"
  rail:
    backgroundColor: "{colors.ink}"
    width: "220px"
  conference-code:
    backgroundColor: "{colors.proceedings-yellow}"
    textColor: "{colors.ink}"
    rounded: "3px"
---

## Overview

ConfDesk is a working admin screen in the visual language of printed conference proceedings. Ink blue owns the full-height rail and every primary action. Proceedings yellow owns the page-header band, the active navigation item and conference codes. Content sits on white panels over a cool grey ground. The signature piece is the Papers list, set as a proceedings table of contents: conference, then track, then entries with dotted leaders running to the paper number, and bylines in tracked capitals.

## Colors

- **Ink blue `#13307a`:** the rail, primary buttons, links, table headings and the 2px rules under section heads.
- **Proceedings yellow `#ffd100`:** the header band, the active navigation item, conference codes, the "current" version tag and text selection. Text on yellow is always ink blue, and secondary text on yellow is `#34497f`, never grey.
- **State colours** (`ok`, `bad`, `warn`, `info`, `gray`) appear only on status badges, check results and notifications.
- **Dark mode:** the band becomes ink blue with white text, primary actions turn yellow with ink text, and surfaces are deep navy.

## Typography

One system sans throughout, with tabular numerals for IDs, dates, times and counts. Page titles are 26px bold. Table headings, track names and section labels are 11.5–13px uppercase with 0.07–0.08em tracking in ink blue. Author bylines use the same tracked-capitals style.

## Layout

A 220px ink rail beside the content (it becomes a top bar below 860px), then a full-width yellow band with the title and actions, then content padded 24–32px. The Overview has a five-stage review pipeline, then the programme timetable (wide column) beside the required checks and conferences (narrow column).

## Elevation & Depth

Panels have a 1px border and a soft two-layer shadow. The edit panel and confirmation dialog float on a navy-tinted backdrop with a larger shadow. Nothing else is elevated.

## Shapes

Corners are small: 4px for controls, 6px for panels, 3px for yellow code blocks. Badges are pills.

## Components

- **Edit panel:** a right-side dialog whose header is the yellow band. Sections are labelled in tracked capitals over a 2px ink rule.
- **Table of contents entry:** title, dotted leader, then the paper number in ink; byline; file version, session and keywords. Status and actions sit in a fixed 196px column so numbers align.
- **Tables:** uppercase ink headings over a 2px ink rule; the headings are buttons that sort the column.
- **Notifications:** bottom right; red ones stay until dismissed and show the server's reason.

## Do's and Don'ts

- Do keep yellow for whole regions and selection, not scattered accents.
- Do show rejections with the server's own message.
- Don't add hero-metric cards, gradients, emoji icons or one-sided coloured bars on boxes.
- Don't use grey text on the yellow band.
