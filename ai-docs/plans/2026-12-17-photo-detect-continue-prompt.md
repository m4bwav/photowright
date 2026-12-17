# Continue prompt: photo detector for photowright (sort photographs into a "photos" subfolder)

Work in D:/m4bwa/Claude/Projects/Ai/photowright. One worktree and branch off origin/main for the session
(`git worktree add ../photowright-photodetect -b photo-detect origin/main`); never switch the shared clone.

## Load state
1. Read AGENTS.md, ai-docs/HANDOFF.md (newest entries first) and the newest files in ai-docs/log/.
2. Read scripts/phw/pixelart.py and tests/test_phw28.py: the photo detector copies their shape (score per file,
   still + animated frames, dry run, `--move-to DIR --apply`, pixelart-moves.json style manifest, `--undo`,
   `--report`), and the pixel-art sort already moved pixel art out of D:/Backgrounds into
   D:/Backgrounds/pixel art.
3. Skills to read: photowright (skills/photowright/SKILL.md), pythonwright for the Windows shell traps.

## Goal
`phw photo PATHS [--threshold T] [--move-to DIR --apply] [--undo MANIFEST] [--report R]`: says whether each image
is a real photograph (camera picture, including edited photos and phone shots) as opposed to illustration,
digital painting, 3D render, anime, pixel art, vector, screenshot or text graphic. Test: run it over
D:/Backgrounds (about 32k files; skip `pixel art/` and the output folder) and move the photographs into
D:/Backgrounds/photos, keeping subfolders, with a manifest for undo.

## Order of work
1. Signals, own code first (Pillow + NumPy, the tool ladder in AGENTS.md): EXIF camera make/model/exposure
   (strong yes when present); sensor noise residual (high-pass, its level flat across brightness tiers, as photo
   noise is); colour count and gradient smoothness; share of flat regions and hard outlines (art); JPEG
   re-encoding is weak evidence only. If own signals can't separate photos from photoreal renders and paintings,
   rung 3 is a local open-weight classifier (CLIP-style zero-shot "a photograph" vs "a digital illustration",
   one licence row in kb/tools.json, run in a venv). Downloads for tests are pre-approved.
2. Calibrate on a random 600-file sample of D:/Backgrounds: contact sheets of the top, the bottom and the
   band around the threshold (`phw sheet`, read the image yourself), adjust, repeat until a clear gap shows.
   Write the numbers in the CHANGELOG entry.
3. Tests in tests/test_phw29.py with fixtures drawn in code (noisy natural-image stand-in vs flat art, EXIF
   tagged JPEG, move + undo). Full suite: `python -m unittest discover -s tests`.
4. Run the full sort in the background (it takes about an hour at 600 files a minute), report counts and a
   sheet of 40 random moved files and 40 random kept ones so Mark can see both sides.
5. Version bump (plugin.json and core.VERSION), SKILL.md table row, CHANGELOG; PR, merge, tag and release.

## Stop points and hand-over
- Moving files is approved for D:/Backgrounds only, with the manifest. Never delete.
- A question for Mark (e.g. whether photoreal renders count as photos) goes on an askwright page with a best
  guess applied meanwhile; do not stop for it.
- At the end: run the evergreen-wrapup, add a dated HANDOFF.md entry (what moved, the threshold, open
  doubts), log events in ai-docs/log/, remove the worktree, and print the same one-line start command:
  `Execute D:/m4bwa/Claude/Projects/Ai/photowright/ai-docs/plans/2026-12-17-photo-detect-continue-prompt.md`
