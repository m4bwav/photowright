# Research: photowright

Findings that back [skills/photowright/SKILL.md](skills/photowright/SKILL.md). Changes they caused are logged in [CHANGELOG.md](CHANGELOG.md); procedural lessons live in [LEARNINGS.md](LEARNINGS.md); test runs in [TESTS.md](TESTS.md); schedule and state in `evergreen.json`. Protocol: [MAINTENANCE.md](MAINTENANCE.md).

Topic: image editing tools (Photoshop features and free equivalents), matting and restore models, raster-to-vector tracers, vector and layered file formats. Tier `moderate`. Last refresh 2026-12-21; next due date in `evergreen.json`.

## Current understanding

The sourced research lives in [references/](references/) (13 files, checked 2026-11-16/17) and licence rows in [kb/tools.json](kb/tools.json) (111 rows). This section is the summary a refresh checks.

- Settled: colour management, linear-light resampling, bit depth and alpha rules R1-R26 ([image-fundamentals.md](references/image-fundamentals.md)); Poisson blending, PatchMatch fill, GrabCut, homography ([retouch-fill.md](references/retouch-fill.md), [selection-matting.md](references/selection-matting.md), [transform-merge.md](references/transform-merge.md)); SVG subset, DXF R12, PDF and EPS ([vector-formats.md](references/vector-formats.md)); PSD and ORA layouts ([layered-formats.md](references/layered-formats.md)).
- Moving: matting and upscaling models (BiRefNet v1 is still the general-use default although V2's benchmark weights are out; Real-ESRGAN and successors, [upscale-restore.md](references/upscale-restore.md)); tracers (VTracer 1.0.0 is stable and is what pip installs, with a new Python API; Potrace, AI vectorizers, [vectorize.md](references/vectorize.md)); agent image-editing skills and MCP servers ([prior-art.md](references/prior-art.md)).
- Licence facts that bite: seam carving left out (Adobe patent flag); copyleft tools only as subprocesses; imagetracerpy and Photopea terms not yet verified at source.
- Untrusted files: Pillow 13.0.0 and ImageMagick 7.1.2-38 are the floors ([rung1-own-code.md](references/rung1-own-code.md), [rung2-free-tools.md](references/rung2-free-tools.md)).
- Community practice: the everscout `image-editing` beat (built 2026-11-17).

## Open questions

- When do BiRefNet-V2's general-use weights appear, and do the DINOv3 use restrictions rule them out as a default?
- Terms of imagetracerpy and Photopea, still unverified.

## Search plan

Four tracks; every refresh runs at least one query on each, scoped to the time since the last check.

Subject:

- Version sweep first (cheap, and it found the one breaking change of 2026-12-21): the PyPI JSON of Pillow, numpy, opencv-python, scikit-image, vtracer, rembg, pymatting, psd-tools, pillow-heif, rawpy, ezdxf and pyvips; `releases` of visioncortex/vtracer, ImageMagick, libvips and PhotoshopAPI on the GitHub API. Read the changelog of anything that crossed a major version and check it against the call sites in `scripts/phw/`.
- Security: https://github.com/ImageMagick/ImageMagick/security/advisories and Pillow's release notes (https://pillow.readthedocs.io/en/stable/releasenotes/).
- Models: `background removal OR matting model <month year>`, the BiRefNet and BiRefNet-V2 READMEs (News section), https://comfyui-wiki.com/news as a lead only. Read the licence of any embedded backbone, not just the repo's tag.
- Forums and news: https://www.gimp.org/news/ , https://krita.org/en/posts/ , https://inkscape.org/news/ , https://community.adobe.com/ (Photoshop announcements; the helpx release notes answer 403 to scripts), GitHub Discussions of vtracer and psd-tools.

Tooling:

- `photo editing skill` on GitHub, sorted by updated; stars and last push of the projects in [prior-art.md](references/prior-art.md); `photoshop`, `gimp`, `photopea` and `vectorize` in the MCP registry.

Practice:

- `hn.algolia.com/api/v1/search_by_date?query=image editing`; the everscout `image-editing` beat's notes.

Testing:

- `site:arxiv.org image editing agent benchmark locality OR preservation <year>`: what others measure outside the edited region, for `diff` and `drift`.

Noisy: "top background removal tools" listicles, and MCP directories without dates.

## Findings log

### R-20270101-2 · 2027-01-01 · A detail boost over a Gaussian base draws halos; a guided filter does not
- Summary: dividing a picture by a blurred copy is the textbook cause of halos in tone mapping, and `hdrtone --detail` did that on log luminance. Measured as the detail layer's size on smooth ground beside a strong edge over its size on texture (0 is no halo): 23 Kodak photos 1.17 before, 0.48 with a guided filter of the same radius; 14 other pictures, held out, 1.25 and 0.40, lower on 13 and level on one. By eye the glow round a lighthouse, two parrots and a barn roof was gone. Smaller `eps` leaves too little detail (texture 0.04 to 0.10 against 0.20); 0.2 keeps 0.13.
- Tried and left out: pulling colours above 1 towards gray at their own luminance. It keeps the luminance to the digit where cutting off loses 0.03, in the 1.6% of pixels concerned, and turns the Lab hue more (2.6 against 1.6 degrees).
- Track: subject
- Sources: Steve Marschner and Peter Shirley, Fundamentals of Computer Graphics, 4th ed. (CRC Press, 2016), ch. 21.3, 21.8 and 21.12, paraphrased; the guided filter of He, Sun and Tang, written from its formula; own runs
- Magnitude: 0.2
- Applied: C-20270101-2

### R-20270101-1 · 2027-01-01 · Where to interpolate: linear light is right for shrinking and the worst choice for enlarging and rotating
- Summary: a textbook chapter on filters says that one with negative lobes overshoots at every edge. `resize` enlarged and `rotate` turned in linear light, where a small undershoot on the dark side is large to the eye. Three ways on the 24 Kodak photos and 24 banners: linear light had the lowest mean PSNR in every test and was best on none of the 48, for enlargements of 1.5, 2 and 3 times from three kinds of small copies and for a turn of 3, 17 and 45 degrees and back. Encoded values and an S-curve (contrast 6.5, midpoint 0.5, the values ImageMagick documents for enlarging) were within 0.2 dB of each other for enlarging; for turning encoded values led by 0.5 to 0.9 dB. Then text, stars, a halftone and noise: turned in encoded values the halftone lost 18% of its light, on the S-curve none. So the S-curve. SSIM of lightness and the mean colour difference (dE2000) agree with PSNR.
- Held out, through the command line, 0.34.1 against 0.35.0, 16 other pictures (portraits, medical, moon, page, textures): enlarged twice 32.6 to 33.2 dB, dE 1.81 to 1.72, better on 15; turned 7 degrees and back 38.8 to 41.3 dB, dE 0.71 to 0.59, pixels more than 8 L* too dark 0.89% to 0.23%, better on 16. Bilinear warps of 11 of them: 35.2 to 36.1 dB, better on all.
- Limits: PSNR counted in linear light favours linear light for shrinking and sees hardly any difference for turning. Mild shrinking (a seventh to a half off) looked better on the S-curve too by three of four measures; left in linear light, because shrinking averages and must keep the light of fine dots. Pencil noise came out a little softer in a turn.
- Track: subject
- Sources: Steve Marschner and Peter Shirley, Fundamentals of Computer Graphics, 4th ed. (CRC Press, 2016), ch. 9.3 and 9.4, paraphrased; https://usage.imagemagick.org/resize/ (idea and the two numbers); own runs
- Magnitude: 0.3
- Applied: C-20270101-1

### R-20261223-4 · 2026-12-23 · Qwen-Image-Layered lays translucent films over a plain ground: the first live run of `--keep-source`
- Summary: The first live runs, on made-up scenes whose true background is known. On textured grounds (bricks with a notice, boards, patterned tiles) the flag did what R-20261222-2 says: the source to the bit away from the subjects, and warnings where the model left a shadow behind. On plain grounds the model often splits the ground itself: a background that is too light or too dark plus one or two translucent layers over the whole frame that make up for it. The films counted as subject, so on such a split the flag kept nothing of the source, and a faint uneven haze darkened the kept pixels, so that the flattened picture was further from the source than without the flag. A film is in the source already, so it now goes into the background layer first: the background then comes close to the true one, and pictures without a film come out byte for byte as before. Not repairable: a split that puts the ground in an upper layer with the subject cut out of it (another seed was clean), and pale ghosts of the subjects painted into the background, which no note names. To see it yourself: render a subject with a soft shadow over a plain ground you keep, run the line under Sources with a few seeds, with and without the flag, and compare the background layer with the ground.
- Track: subject
- Sources: own runs on made-up scenes (`decompose IMG --layers 4 --seed 7 --keep-source`, seeds 1, 2 and 7), measured against the true background
- Magnitude: 0.3
- Applied: scripts/phw/layered.py (`fold_films`), tests/test_phw22.py

### R-20261223-3 · 2026-12-23 · Upscalers change what the source already showed: one round of back-projection brings it back (from Steppe 2.0)
- Summary: Steppe 2.0 upscales 2x in the latent space of its own image VAE, AyVAE, in one step (MIT). Its card says lettering and small faces can change and scores a lower PSNR than bicubic. The author publishes source, output and true photo, so any upscaler can be scored on them. SeedVR2 and Real-ESRGAN have the same fault: shrunk back, their results agree with the source less than a Lanczos enlargement does. Adding the enlarged difference once raised PSNR and SSIM on every pair tried, tuning set and held-out Kodak photos alike. Plain Lanczos still beat matched SeedVR2 on the Kodak photos, while matched Real-ESRGAN mostly beat it. It returns noise and undoes sharpening on damaged sources and does not repair rewritten lettering, so it is a flag. Encoded values beat linear light (the sources were shrunk in encoded values). Three rounds added little on clean sources and cost more on noisy ones.
- Track: subject
- Sources: https://www.reddit.com/r/StableDiffusion/comments/1yq3zyn/ (thread not readable, the author's pages read instead), https://github.com/TensorForger/ComfyUI-Steppe , https://huggingface.co/TensorForger/Steppe-AyVAE-2D/blob/main/BENCHMARK.md , https://doi.org/10.1016/1049-9652%2891%2990045-L
- Magnitude: 0.3
- Applied: scripts/phw/transform.py (`upscale --match-source`, `--method file`, `back_psnr`), references/upscale-restore.md, kb/tools.json

### R-20261222-2 · 2026-12-22 · Google's guide for a model that splits layers: keep the original background, use the model's only in the hole
- Summary: Google's image-generation guide says a layer split redraws the whole background, so untouched pixels move, and advises keeping the original and blending the model's background only inside a grown mask of the foreground layers. `decompose` had the same fault. On photos with a pasted subject (the true background known) and a background redrawn by a local edit model, that rule alone kept a cast shadow the model had removed, showed the model's overall colour shift as a patch, and could not repair a frame the model had recoloured. `--keep-source` therefore follows a removed shadow, takes the overall shift off first, and warns when the area round the subject was recoloured. An independent check then found the shift misread when a subject fills most of the frame (the only part in view was a strip the model had repainted), so it is now used only with half the picture in view, up to 40/255, and when it fits the subject's surroundings; shadows that start further off or are tinted, and objects the model half erased, are named, not repaired. Following every change, or matching the colour of a ring round the hole, made worse pictures and was dropped. Not run on Qwen-Image-Layered itself yet. The guide also notes that empty areas can hold alpha 1 to 5: count alpha under 16 as empty.
- Track: practice
- Sources: https://aistudio.google.com/docs/image-generation (Layer compositing tips, Prompting tips for alpha transparency; read 2026-12-22)
- Magnitude: 0.3
- Applied: scripts/phw/layered.py (`decompose --keep-source`), skills/photowright/SKILL.md

### R-20261221-2 · 2026-12-21 · VTracer 1.0.0 is stable on PyPI and drops the call photowright used
- Summary: VTracer 1.0.0 was released on 2026-11-30 on GitHub and PyPI. Its Python binding has no `convert_image_to_svg_py`; it takes a `Config` and `convert_file`, renames `colormode` to `clustering` and mode `none` to `pixel`. On a machine that ran `pip install vtracer` after that date, every `trace --kind logo|icon|line|photo` would have fallen back to the own tracer with a note blaming a crash. The maintainers list the CPython 3.14 segfault as fixed and `max_colors` as rebuilt on a 3x3 vote. Read from the tagged type stub, binding source and changelog; the 1.0.0 wheel was run later the same day: its default output equals 0.6.15's on the bake-off set, and `Config.poster()` is no better as the photo default ([note](ai-docs/notes/bakeoff/vtracer-pip-1.0.0-2026-12-21.md)).
- Track: subject
- Sources: https://pypi.org/project/vtracer/ , https://github.com/visioncortex/vtracer/blob/1.0.0/crates/vtracer-py/vtracer.pyi , https://github.com/visioncortex/vtracer/blob/1.0.0/CHANGELOG.md
- Magnitude: 0.5
- Applied: C-20261221-1

### R-20261221-3 · 2026-12-21 · BiRefNet-V2 weights are out, for benchmarks; v1 stays the default cut-out
- Summary: BiRefNet-V2 (paper 2026-11-08, weights 2026-12-04, ComfyUI core from v0.48.0) lifts max F on DIS-TE1-4 from .896 to .936 with a DINOv3-L backbone. News posts call it the successor to the model ComfyUI ships, but the author's README says only benchmark weights exist and v1's general-use weights remain the ones for applications. The weights carry Meta's DINOv3 License on top of MIT (commercial use allowed, some uses barred). BEN3 (2026-12-01) has the same embedded backbone, and its published scores belong to the unreleased fusion model.
- Track: subject
- Sources: https://github.com/ZhengPeng7/BiRefNet-V2 , https://arxiv.org/abs/2611.11272 , https://huggingface.co/pramallc/ben3
- Magnitude: 0.2
- Applied: C-20261221-1

### R-20261221-4 · 2026-12-21 · Security floors: Pillow 13.0.0 and ImageMagick 7.1.2-38
- Summary: Pillow 13.0.0 (2026-10-16) fixes two critical and about 40 lesser holes in decoders photowright relies on; its removals do not touch any call in `scripts/phw/` (checked by reading, not by running on 13). ImageMagick 7.1.2-37 and -38 (2026-12-06 and 12-13) fix twenty more advisories, so the 7.1.2-35 floor in LEARNINGS is out of date. photowright does not call ImageMagick itself.
- Track: subject
- Sources: https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html , https://github.com/ImageMagick/ImageMagick/security/advisories
- Magnitude: 0.3
- Applied: C-20261221-1

### R-20261221-5 · 2026-12-21 · Tooling, practice and testing sweep
- Summary: Tooling: nothing that replaces a phw command. AutoTrace 0.40.0 and 0.40.1 (2026-12-11 and 12-12, via beat image-editing) add gradient fills, sub-pixel edges and corner restoring, worth a bake-off if banded gradients ever matter. alisaitteke/photoshop-mcp (1,182 stars) and gimp-mcp (v0.12.0, 2026-12-16) are active; three new photo-editing skills have 0 or 1 stars. libvips 8.19.0, psd-tools 1.28.0 and OpenCV 5.1.0 are out with nothing here to change. GIMP (3.2.8) and Krita (5.3.5) had bug-fix releases only. Practice: no discussion with more than a few comments. Testing: VAO-Bench (1,573 tasks) scores the requested edit, the updates that depend on it and preservation of the rest separately, and tool-using agents did best overall; that is the split `diff` and `drift` already make between the edited and untouched regions. The three failing trigger cases recorded in `evergreen.json` were not a research question: the prompts named no file, and T-20261117-2 and T-20261117-3 had already fixed and re-run them.
- Track: tooling, practice, testing
- Sources: https://github.com/autotrace/autotrace/releases , https://github.com/alisaitteke/photoshop-mcp , https://github.com/gimp-mcp/gimp-mcp , https://github.com/libvips/libvips/releases , https://arxiv.org/abs/2610.16444 , https://www.gimp.org/news/ , https://krita.org/en/posts/
- Magnitude: 0
- Applied: none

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

### R-20261221-6 · 2026-12-21 · darktable 5.8.0 has its own MCP server; rembg 2.0.94 fixes three silent errors
- Summary: darktable-mcp drives the raw pipeline headless (module schemas, previews, channel statistics). rembg 2.0.94 stacks multi-mask cut-outs on one canvas, maps cloth labels straight to grey masks, and scales 16-bit PGM input to 8 bits where it used to clip. No script here imports rembg (its U2-Net weights are a listed option only), so nothing to fix; anyone who installs it should take 2.0.94 or later.
- Track: subject
- Sources: https://github.com/darktable-org/darktable/releases/tag/release-5.8.0, https://github.com/danielgatis/rembg/releases/tag/v2.0.94
- Magnitude: minor
- Applied: C-20261221-2

### R-20261221-7 · 2026-12-21 · SAM 3 masks as training labels for a small cut-out model
- Summary: A photographer is labelling stones in walls with SAM 3 to train a small network. The thread has no result, dataset or model yet, and SAM 3 weights are gated, so there is nothing to use. The idea itself is standard: label with a big model, train a small one, hold back hand-made masks to test it.
- Track: subject
- Sources: https://discuss.pixls.us/t/neural-nets-finding-stones-in-walls/63675
- Magnitude: minor
- Applied: none (kept as a note)
