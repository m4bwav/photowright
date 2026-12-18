# Continue prompt: harvest pixel-art techniques from D:/Backgrounds/pixel art

Work in the plugin each find lands in (pixelwright, artwright, others that fit). One worktree and branch per repo off
origin/main; never switch a shared clone. Each repo's AGENTS.md rules apply.

## Load state
1. Read pixelwright's ai-docs/HANDOFF.md and ai-docs/notes/2026-12-17-pixelart-techniques-harvest.md (the corpus
   numbers, the ledger and what is not settled), then the newest ai-docs/log files of photowright and pixelwright.
2. Load the harvestwright skill before anything else and follow its flow. Also read pixelwright (Studying found pixel
   art) and artwright-pixel (the judge and its critique rules).
3. Source: D:/Backgrounds/pixel art (manifest pixelart-moves.json there). It is Mark's private wallpaper folder:
   no file names, images or paths from it in any repo.

## Order of work
1. Every technique is one harvest item: `hw.py start local <id> --title ... --url "local folder" --targets
   pixelwright,artwright,<any other plugin it could fit>`. Run `hw.py similar` on each before building.
2. Measure with pixelwright's own CLI inside the item: `pxw.py find "D:/Backgrounds/pixel art" --study <scratch>/study`,
   then `pxw.py tech <scratch>/study --md ... --json ...`. Open the best examples on contact sheets and read them.
3. Open items from the notes: a per-step hue-shift measure along a ramp, to test artwright-pixel's "up to about 20
   degrees a step" rule against the corpus; GIF frame counts and frame timing (find --study keeps frames, not
   durations). Build winners as fresh code with offline tests and before/after numbers on held-out pieces.
4. Close each item with `hw.py done <id> --verdict ... --generalized "<plugin>:<url>,..."` (or "none: reason")
   naming every plugin the find fits. Version bump, CHANGELOG, PR, merge once checks pass, tag and release, update
   the installed plugins.

## Stop points and hand-over
- Decisions for Mark go on an askwright page with a best guess applied; keep working. Status: waiting items are
  skipped, not waited on.
- Nothing waits on Mark: releases of these plugins are pre-approved; publishing to a registry still needs his go-ahead.
- Keep going through every item in the same conversation; do not hand over after one. Stop when every open item from
  the notes has a `done` verdict.
- At the end: run the evergreen-wrapup, update pixelwright's ai-docs/HANDOFF.md with what shipped and what is left,
  run `chain.py check` on this prompt, and print the same one-line start command:
  `Execute D:/m4bwa/Claude/Projects/Ai/photowright/ai-docs/plans/2026-12-17-pixelart-techniques-continue-prompt.md`
