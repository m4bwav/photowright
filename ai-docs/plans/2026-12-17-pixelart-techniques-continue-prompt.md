# Continue prompt: harvest pixel-art techniques from D:/Backgrounds/pixel art into pixelwright

Work in D:/m4bwa/Claude/Projects/Ai/pixelwright. One worktree and branch off origin/main for the session;
never switch the shared clone. Pixelwright's AGENTS.md rules apply (pxw.py one CLI, offline tests, CHANGELOG).

## Load state
1. Read pixelwright AGENTS.md, README, skills/pixelwright/SKILL.md ("Studying found pixel art"), its HANDOFF
   if present, and the newest ai-docs/log files of photowright and pixelwright.
2. Skills: pixelwright, harvestwright (the harvest flow: shortlist, evaluate, verdict, build, ship),
   artwright-pixel (the judge), harvest-every-relevant-plugin rule (artwright, sfxwright... if a find fits).
3. Source: D:/Backgrounds/pixel art (moved there by `phw pixelart` on 2026-12-17; manifest pixelart-moves.json
   there). This is Mark's private wallpaper folder: no file names, images or paths from it in any repo.

## Order of work
1. `python skills/pixelwright/scripts/pxw.py find "D:/Backgrounds/pixel art" --study <scratch>/study`, then
   `pxw.py tech <scratch>/study --md <scratch>/techniques.md --json <scratch>/techniques.json`.
2. Open the best examples per technique (contact sheets, read them yourself). For each technique the numbers
   or the eye show (hue-shifted ramps, selout, dither patterns, AA, cluster sizes, palette sizes, animation
   frame counts and timing in the GIFs), compare with what pixelwright already does (make, palette, clean,
   aa, clusters, anim effects). Write each finding as a harvest ledger row: technique, evidence (measured
   numbers, no source images), what pixelwright lacks, verdict.
3. Build the winners as fresh code with offline tests (fixtures drawn in code), plus pxtech.py measures that
   proved too coarse. Before/after measured on held-out pieces.
4. Version bump, CHANGELOG, PR, merge once checks pass, tag and release, update the installed plugin.

## Stop points and hand-over
- Decisions for Mark go on an askwright page with a best guess applied; keep working.
- At the end: run the evergreen-wrapup, update pixelwright's HANDOFF (or the newest log) with what shipped and
  what is left, and print the same one-line start command:
  `Execute D:/m4bwa/Claude/Projects/Ai/photowright/ai-docs/plans/2026-12-17-pixelart-techniques-continue-prompt.md`
