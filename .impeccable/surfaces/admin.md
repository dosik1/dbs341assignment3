# Surface brief: admin (webapp/static/index.html)

Mode: Operate. Audience: conference organisers and the graders of CSCI 341 Assignment 3, weighted equally. Task: CRUD for users, papers, reviews and sessions; show the two required rejections. Build path: code-led (Operate surface; no image generation in this session). Constraint: a single static file with no dependencies; the API is unchanged.

## Direction contract

THESIS: The admin reads like a conference's printed proceedings: papers are a table of contents grouped by conference and track, not a generic data grid. It refuses the default SaaS look of white cards, an indigo accent and a hero-metric row.

OWN-WORLD: Proceedings yellow (#FFD100) owns the page-header band and the active navigation item. Ink blue (#13307A) owns the full-height rail, primary actions, links and paper numbers. White paper surfaces on a cool grey ground. One system sans; author names in tracked capitals, like proceedings bylines; tabular numerals throughout. State colours appear only on status badges.

STORY: Organisers see where every paper stands, then open, fix or schedule it. Graders find every CRUD action and both rule checks within seconds.

FIRST VIEWPORT: Blue rail on the left. A yellow header band with the page title, a one-line summary and actions. On Overview: a review-pipeline strip, then the programme timetable (left) beside the required checks and conferences (right). The primary action on each list page sits at the right of the band.

FORM: the proceedings table of contents. Rank 1 of 7 on my list. seed: none (unavailable)

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
