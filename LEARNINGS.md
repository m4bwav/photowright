# Learnings: photowright

Research: [RESEARCH.md](RESEARCH.md).

Procedural lessons for [skills/photowright/SKILL.md](skills/photowright/SKILL.md). Changes are logged in [CHANGELOG.md](CHANGELOG.md); test runs in [TESTS.md](TESTS.md). Trigger and Hypothesis are required.

## Active

### L-20261118-1 · 2026-11-17 · check-py-leaks-the-answer
- Trigger: a baseline (no-plugin) action run read evals/check.py from its work folder, learnt the phw recipe format from it and passed the layered-PSD case.
- Hypothesis: a checker names the tool and the format it looks for, so it reads like a manual.
- Rule: keep the evidence script out of the folder while the model works; run.py copies it in only after the run. This goes for any eval whose checker names the tool or format under test.
- Evidence: that baseline run, 2026-11-17
- Status: active · helpful 0 · harmful 0 · last_confirmed 2026-11-17

## 2026-11-18 from the everscout image-editing beat (scan 2) - for review
- Moebius (hustvl/Moebius, ECCV 2026): 0.2B inpainting model; repo licence Apache-2.0 (GitHub API), write-ups say weights too. Claimed near FLUX.1-Fill-dev quality at ~15x speed (claim, not measured). ComfyUI node: b2renger/ComfyUI_moebius_inpainting. Candidate rung-3 engine for remove/fill; check CPU speed and the HF weights licence before adopting.
- Background-removal licences unchanged in 2026: BiRefNet code and weights MIT; BRIA RMBG-1.4/2.0 non-commercial. BiRefNet stays the default.
- ImageMagick November 2026 advisories fixed in 7.1.2-35 (Windows policy bypass mixing / and \, raw decoder DoS, XMP resource limit). If phw shells out to ImageMagick, require 7.1.2-38+ (raised 2026-12-21, R-20261221-4).
- libvips 8.18 (Dec 2025): UltraHDR gain-map load/save, camera RAW via libraw, Oklab colourspace.
- VTracer 1.0.0 is stable since 2026-11-30 and changed the Python API; the wrapper handles both (C-20261221-1).

### L-20261217-1 · 2026-12-17 · helper scripts in scripts/phw/ shadow third-party packages
- Trigger: a script run as `python scripts/phw/x.py` gets scripts/phw/ on sys.path, and scripts/phw/kernels.py then hides the `kernels` package that transformers 5 imports (ImportError on a relative import).
- Hypothesis: Python puts the script's own folder first, so a helper with a common name hides an installed package.
- Rule: a helper meant for another interpreter drops its own folder from sys.path first (photo_clip.py does).
- Evidence: the ImportError of 2026-12-17. Seen the same day: wallpaper folders keep camera EXIF on only about 0.5% of files, so photo detection there rests on rung 3
- Status: active · helpful 0 · harmful 0 · last_confirmed 2026-12-17
