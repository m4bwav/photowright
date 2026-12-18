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
0. Coverage first (harvestwright L-091): `hw.py coverage "D:/Backgrounds" --read <the detector's extensions>`; any media type not read (videos) gets ffmpeg frames and a look by eye before any verdict. A `left-skip: covered by X` names its side-by-side (L-092).
1. Look first (harvestwright L-089): `pxw.py find "D:/Backgrounds/pixel art" --study <scratch>/study` (about 15 min:
   run it in the background), then `pxw.py tech <scratch>/study --sheets <scratch>/sheets` and open every sheet,
   or hand them to one fresh agent that opens all of them. Numbers alone missed every motion technique.
2. Work the open `left:` lines in harvest-local/candidates/local-pixelart-motion.md (rain, glitch, dissolve,
   block wipe, relight, scanline glint, smoke billow, stipple particles; compare snow and lightning with the
   existing `snow`, `flash` and `strike` first). Each is one harvest item: `hw.py start local <id>` (with
   `--config D:/m4bwa/Claude/Projects/Ai/harvest-local/harvest.config.json` before the command): `start local <id> --title ... --url "local folder"
   --targets pixelwright,artwright,<any other plugin it fits>`, after `hw.py similar`. Move the line to an `- item:`
   line, or mark it `left-skip: <reason>`.
3. Build each winner as a pixelwright effect with offline tests. Measure it against the real piece (a crop, a
   tuned half and a held-out half) and against the nearest existing effect. Look at a contact sheet of the result
   before calling it done.
4. Before each merge, run `hw.py check <id> --final` on the branch (L-088): provenance in the first 40 lines, a
   `rev:` line, and the independent line. Close each item with `hw.py done <id> --verdict ... --generalized "..."`.
   Then version bump, CHANGELOG, PR, merge once checks pass, tag and release.

## Stop points and hand-over
- Decisions for Mark go on an askwright page with a best guess applied; keep working. Status: waiting items are
  skipped, not waited on.
- Nothing waits on Mark: releases of these plugins are pre-approved; publishing to a registry still needs his go-ahead.
- Keep going through every item in the same conversation; do not hand over after one. Stop when `hw.py leftovers` shows no open
  `left:` line for this source and every item has a `done` verdict.
- At the end: run the evergreen-wrapup, update pixelwright's ai-docs/HANDOFF.md with what shipped and what is left,
  run `chain.py check` on this prompt, and print the same one-line start command:
  `Execute D:/m4bwa/Claude/Projects/Ai/photowright/ai-docs/plans/2026-12-17-pixelart-techniques-continue-prompt.md`
