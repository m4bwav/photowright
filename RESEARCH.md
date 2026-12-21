# Research: photowright

Findings that back [skills/photowright/SKILL.md](skills/photowright/SKILL.md). Changes they caused are logged in [CHANGELOG.md](CHANGELOG.md); procedural lessons live in [LEARNINGS.md](LEARNINGS.md); test runs in [TESTS.md](TESTS.md); schedule and state in `evergreen.json`. Protocol: [MAINTENANCE.md](MAINTENANCE.md).

Topic: image editing tools (Photoshop features and free equivalents), matting and restore models, raster-to-vector tracers, vector and layered file formats. Tier `moderate`. Last refresh 2026-11-17; next due 2026-12-17.

## Current understanding

The sourced research lives in [references/](references/) (13 files, checked 2026-11-16/17) and licence rows in [kb/tools.json](kb/tools.json) (103 rows). This section is the summary a refresh checks.

- Settled: colour management, linear-light resampling, bit depth and alpha rules R1-R26 ([image-fundamentals.md](references/image-fundamentals.md)); Poisson blending, PatchMatch fill, GrabCut, homography ([retouch-fill.md](references/retouch-fill.md), [selection-matting.md](references/selection-matting.md), [transform-merge.md](references/transform-merge.md)); SVG subset, DXF R12, PDF and EPS ([vector-formats.md](references/vector-formats.md)); PSD and ORA layouts ([layered-formats.md](references/layered-formats.md)).
- Moving: matting and upscaling models (BiRefNet, Real-ESRGAN and successors, [upscale-restore.md](references/upscale-restore.md)); tracers (VTracer releases, Potrace, AI vectorizers, [vectorize.md](references/vectorize.md)); agent image-editing skills and MCP servers ([prior-art.md](references/prior-art.md)).
- Licence facts that bite: seam carving left out (Adobe patent flag); copyleft tools only as subprocesses; imagetracerpy and Photopea terms not yet verified at source.
- Community practice: the everscout `image-editing` beat (built 2026-11-17, not scanned yet).

### R-20261221-1 · 2026-12-21 · Edit rounds that move: worst-corner shift and repainting after lining up (ausboss's Qwen Image 2.1 LoRA cards)
- Summary: ausboss's Consistency, Outpaint and Restore LoRA cards for Qwen Image 2.1 measure every edit as two numbers: how far the result sits from the original at its worst corner (px), and, after lining the result up, how much of the rest changed (dE > 5, PSNR). Plain Qwen 2.1 restyles came back 24 px off (median, 36 held-out edits) and a moved result cannot be pasted back over its original without doubled edges. `drift` scored colour only, so a moved round read as colour drift and got the advice to composite round 0 back through the mask, the step that doubles edges. `drift` now lines each round up (similarity, coarse to fine from no move) and reports `moved_px`, `aligned_dE76_median` and `repaint_share`; past `--move-px` (2) it advises lining up or redoing the edit at round 0's size instead. Synthetic bench: 23.86 px true move read as 23.86, held-out 14.57 read as 14.53 (scale 0.985 and 0.6 degree turn read as 0.9852 and 0.602); unmoved rounds read 0.2-0.3 px.
- Track: subject
- Sources: https://huggingface.co/ausboss/Qwen-Image-2.1-Consistency-LoRA, https://huggingface.co/ausboss/Qwen-Image-2.1-Outpaint-LoRA, https://huggingface.co/ausboss/Qwen-Image-2.1-Restore-LoRA (cards read 2026-12-21; LoRAs not downloaded or run)
- Magnitude: minor
- Applied: `drift` line-up check (scripts/phw/batchops.py, tests/test_phw24.py DriftGeometry)

### R-20261217-1 · 2026-12-17 · 2D Gaussian Splatting for Bezier Spline Line Art Vectorization
- Summary: Splits the sketch skeleton graph into strokes using depth and semantic features, then fits Bezier strokes; claims state of the art for line art. Watch for code as an upgrade to photowright's tracing route for sketches.
- Track: subject
- Sources: https://doi.org/10.1145/3799902.3811211
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-keepers.json)

### R-20261219-1 · 2026-12-19 · CropReward: A Human-Preference Benchmark and Reward Model for Aesthetic Image Cropping
- Summary: Human-preference benchmark and reward model for aesthetic crops; IoU and generic aesthetic scores track human choice poorly. For photowright: score crop suggestions with a preference model, not IoU.
- Track: subject
- Sources: https://arxiv.org/abs/2610.34221
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)
