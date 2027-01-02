# Changelog: photowright

Every change to [skills/photowright/SKILL.md](skills/photowright/SKILL.md) and its companions, newest first, each with the reason. Reasons cite lessons in [LEARNINGS.md](LEARNINGS.md) (`L-`) and test runs in [TESTS.md](TESTS.md) (`T-`).

Entry shape: `### C-YYYYMMDD-n · date · one-line summary`, then `because:`, `files:`, and a sentence on what changed.

## Unreleased

## Released

Every entry below is in a tagged release; the version is in each heading.

### C-20270101-1 · 2027-01-01 · 0.35.0: enlarging, rotating and warping ring less: pixels are interpolated on an S-curve of linear light
- because: R-20270101-1. Interpolating in linear light was the worst of three ways in every test: dark rims beside bright edges.
- files: scripts/phw/core.py (`to_sig`, `between_space`, `resize`, `rotate`, `--space`), scripts/phw/transform.py (`remap`), tests/test_phw.py, references/image-fundamentals.md (R6, R27), references/upscale-restore.md, skills/photowright/SKILL.md, README.md, version fields

Shrinking still runs in linear light. `resize` and `rotate` take `--space linear` for the pixels of 0.34.1; a recipe from an older version replays with the new interpolation unless its step says `"space": "linear"`. Values outside 0 to 1 stay in linear light. Also mended: colours just inside the edge of a cutout got brighter when the filter overshot, because the overshoot of the alpha channel was cut off before the division. And a TIFF in CMYK, Lab, a palette or black and white, saved as TIFF, came out as a file that no program opens, mostly without an error: the tags that describe how the source stored its pixels went along with its EXIF. The same happened to nearly every TIFF saved as TIFF in another size. They stay behind now (`TIFF_LAYOUT` in core.py), and a Lab picture no longer gains an alpha channel. A BigTIFF opens, and `resize` refuses a negative size, which gave a picture of one pixel.

### C-20270101-2 · 2027-01-01 · 0.35.0: `hdrtone --detail` without halos
- because: R-20270101-2. The detail layer was the picture minus a Gaussian blur of it, which draws a glow along every edge between bright and dark.
- files: scripts/phw/hdr.py (`edge_keeping_base`), tests/test_phw17.py

The base under the detail is a guided filter now, which leaves strong edges whole. The same `--detail` lifts texture about two thirds as much as in 0.34.1; go higher where that is too little. Without `--detail` nothing changes.

### C-20261223-1 · 2026-12-23 · 0.34.1: a caller's list stays whole: ffmpeg gets no standard input
- because: ffmpeg reads key presses from the input it inherits. In a shell loop such as `while read f; do ... "$f"; done` it took file names out of the list (of five names two were left), and a `q` in there ended a file early with exit code 0; `phw frames` wrote 933 of 2,250 frames.
- files: scripts/phw/docio.py, scripts/phw/pixelart.py, tests/test_child_stdin.py, version fields

### C-20261222-3 · 2026-12-22 · 0.34.0: an option value may start with a minus on every Python
- because: Python before 3.14 refused `--light -200,20,60` and `--shift -3,2` with "expected one argument": argparse took anything after a minus for an option unless it was a plain number. On 3.14 the same command ran.
- files: scripts/phw/core.py (`_Parser`), tests/test_phw12.py

The parser accepts what 3.14 accepts, so `--shift=-3,2` and `--shift -3,2` mean the same.

### C-20261222-2 · 2026-12-22 · 0.34.0: `decompose --keep-source`: the source's own pixels in the background layer
- because: R-20261222-2. A layer model repaints the whole background, so texture far from any subject changed too.
- files: scripts/phw/layered.py (`keep_source`), tests/test_phw22.py, skills/photowright/SKILL.md, RESEARCH.md, version fields

`decompose IMG --keep-source [GROW]` keeps the model's background only under the lifted subjects, grown by GROW pixels, and under a cast shadow the model removed; everywhere else the source's pixels stay. It takes the model's overall colour shift off first, fades the seam, and names what it could not put right. Off by default.

### C-20261221-4 · 2026-12-21 · 0.33.1: `drift` lines each round up and reports its move; a moved round is not composited back
- because: a moved round read as colour drift and was sent to the composite-back step, which doubles edges. After ausboss's Qwen Image 2.1 LoRA cards, which count repainting only after lining up. Entry written on 2026-12-22.
- files: scripts/phw/batchops.py, skills/photowright/SKILL.md (step 4)

New per round: `moved_px`, `scale`, `turn_deg`, `aligned_dE76_median` and `repaint_share`; `--move-px` (2) and `--no-geometry`; a MOVED flag with advice.

### C-20261221-3 · 2026-12-21 · 0.33.3: VTracer 1.0.0 from pip measured; a crash of 0.6 names the upgrade
- because: R-20261221-2's two open questions
- files: scripts/phw/vtrace.py (crash_hint, run_vtracer), tests/test_phw4.py, references/vectorize.md, kb/tools.json, RESEARCH.md, ai-docs/notes/bakeoff/vtracer-pip-1.0.0-2026-12-21.md and bakeoff_vtracer_pip.py, version fields

The pip package's default output equals 0.6.15's on the bake-off set, so `trace` keeps its settings. The `poster` preset stays an option: on 13 photos it raised the mean overlap from 0.851 to 0.896 but passed `vcheck` on 2 against 6. When the old binding crashes, the fallback note now says that 1.x runs the option.

### C-20261221-2 · 2026-12-21 · 0.33.2: darktable-mcp noted
- because: R-20261221-6
- files: references/rung2-free-tools.md, kb/tools.json, RESEARCH.md, version fields

### C-20261221-1 · 2026-12-21 · 0.33.1: `trace` works with VTracer 1.x from pip; version floors and BiRefNet-V2 noted
- because: R-20261221-2, R-20261221-3, R-20261221-4 in [RESEARCH.md](RESEARCH.md)
- files: scripts/phw/vtrace.py (VT_CODE, run_vtracer), tests/test_phw4.py (test_vtracer_1x_binding), skills/photowright/SKILL.md (Step 0), references/vectorize.md, references/selection-matting.md, references/rung1-own-code.md, references/rung2-free-tools.md, references/prior-art.md, kb/tools.json, RESEARCH.md (Search plan and Open questions added)

VTracer 1.0.0 has no `convert_image_to_svg_py`, so the subprocess now uses `Config` when the old call is missing and maps the 0.6 option names. A failed run reports the binding's own last error line instead of always saying it crashed. BiRefNet v1 stays the cut-out default.

### C-20261218-1 · 2026-12-18 · 0.33.0: `pixelart` reads videos
- because: the 2026-12-17 wallpaper sort skipped all 22 mp4s in the folder (image extensions only); 6 were pixel art (harvestwright:L-091).
- files: scripts/phw/pixelart.py (VIDEO_EXTS, video_frames, `videos` in the result), tests/test_phw_video.py, plugin.json, core.py VERSION
Videos are read as 4 frames through ffmpeg; codec blur lowers their scores, so every video under the threshold is listed for a look by eye.

### C-20261217-3 · 2026-12-17 · 0.32.0: `photo` tells real photographs from art and can move them aside
because: a folder of 32k wallpapers needed its photographs in a folder of their own.
files: scripts/phw/photo.py, scripts/phw/photo_clip.py, scripts/phw/__init__.py, tests/test_phw29.py, skills/photowright/SKILL.md, kb/tools.json, .claude-plugin/plugin.json, scripts/phw/core.py.
Own signals first, measured on a random 600-file sample of the folder: camera EXIF survived in 1 of 600 files (it stays a strong yes when present), and the noise residual (median 16 px patch std after a 3x3 mean: 3.5 for CLIP-art files vs 5.2 for CLIP-photo files, 10-90% ranges overlapping) and colour count did not separate, so they are reported, not scored. Rung 3 does the work: CLIP ViT-L/14 zero-shot, 14 photo prompts against 22 art prompts, softmax at temperature 25 (labelled check set of 73 photos and 86 artworks drawn from the sheets: AUC 0.990 vs 0.976 for 6+13 prompts at temperature 100). Threshold 0.38: 0.35 missed 1 of 73 photos and let in 3 of 86 artworks, 0.40 missed 8 and let in 2; the 0.28-0.42 band holds about 9% of files and is mixed (space renders, dark fantasy art, staged product shots), so 0.38 errs toward keeping the photos folder clean. Without rung 3, files with no camera EXIF score 0 and never move. The helper drops its own folder from sys.path because transformers imports a package named `kernels`, which scripts/phw/kernels.py shadowed.

### C-20261217-2 · 2026-12-17 · 0.31.1: `pixelart` 1x route tightened; report JSON fixed
because: the first full run over a 32k-wallpaper folder moved 188 files; a sheet showed the 20 that came through the 1x route were nearly all ink drawings, comics, flags and op-art, and `--report` crashed on numpy bools after the moves.
files: scripts/phw/pixelart.py, .claude-plugin/plugin.json, scripts/phw/core.py.
1x art now needs a long edge of 512 px or less, edge hardness 0.85+ and 64 or fewer colours for full score; scores and hit flags are plain floats and bools. The 20 were moved back. Known gap: large black-and-white ink drawings saved at 2x still pass (they really are a clean 2x grid with few colours); a later pass could look for the staircase line steps that pixel art has and inked lines lack.

### C-20261217-1 · 2026-12-17 · 0.31.0: `pixelart` finds pixel art in a folder and can move it aside
because: a folder of 32k wallpapers needed its pixel art sorted out, so that its techniques can be studied.
files: scripts/phw/pixelart.py, scripts/phw/__init__.py, tests/test_phw28.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json.
Signals: edge energy piling up on an integer k-grid (k 2-16), or a Fourier peak in the edge profile for fractional scales (2.5x); block purity (near-equal neighbour share against the 1 - 1/k floor nearest-neighbour scaling guarantees) rejects screentone; edge hardness rejects JPEG 8x8 tiles and smooth upscales; colour count at art resolution; 1x art only below 1024 px. Animated GIF/WebP: up to 4 frames, best kept. Calibrated on 600 real wallpapers: hits 0.82-1.0, best false positive 0.66, default threshold 0.75. Moves keep subfolders, write pixelart-moves.json, `--undo` restores. Block size: the largest k within 90% of the best grid score (divisors of the true size catch every edge too). pixelwright 1.33.0 carries the same detector as `pxw.py find` with native-pixel study copies.

### C-20261215-2 · 2026-12-15 · 0.31.0: `diff --ink`, a revision compare for drawings, scans and documents
- because: `diff` showed how much changed but not whether ink was added or removed, and a sheet scanned twice read as changed everywhere (39.9 times the true change on a held-out scan). Entry written on 2026-12-22.
- files: scripts/phw/batchops.py, skills/photowright/SKILL.md

Red is removed, blue is added, grey is kept, with pixel counts and boxes. `--align N` finds a whole-pixel shift, `--tolerance` and `--min-region` drop scan noise. After pdf2takeoff's revision overlay (https://github.com/ajflow/pdf2takeoff, Apache-2.0), written fresh.

### C-20261215-1 · 2026-12-15 · 0.31.0: what a stronger `denoise` default costs at light noise
- because: Noise2Self (arXiv 1901.11365) calibrates a denoiser on the noisy picture itself; measured on Kodak photos, the median default lost 6 dB on a photo with sigma 5, and self-calibration was mixed: better at sigma 5 and 30, worse at 15. Entry written on 2026-12-22.
- files: references/upscale-restore.md

`denoise` is unchanged.

### C-20261204-1 · 2026-12-04 · 0.30.0: `resize` decodes JPEGs with shrink-on-load (Pillow draft); `--no-draft` opts out
because: a harvest of pyvips (github.com/libvips/pyvips, MIT; API called in a scratch venv, nothing copied) measured Pillow's draft at 1185 MB -> 48 MB and 1.16 s -> 0.71 s on a 300 MP JPEG downscale, matching pyvips' own thumbnail.
files: scripts/phw/core.py, tests/test_phw27.py, references/rung2-free-tools.md, .claude-plugin/plugin.json.
When the input is JPEG and the requested size is at most half the source on both axes, load() asks Pillow for a DCT-scaled decode no smaller than the target, then the usual linear-light Lanczos lands on the exact size (PSNR above 40 dB against the full decode). PNG and other inputs are untouched. The measured pyvips table is in rung2-free-tools.md.

### C-20261203-1 · 2026-12-03 · 0.29.0: `upscale --method realesrgan` runs Real-ESRGAN x4plus through ComfyUI
because: a harvest of an upscaling guide (insiderllm.com, ideas only) measured Real-ESRGAN x4plus against Lanczos on three generated stills: far sharper edges (Laplacian variance 94 vs 2 on the held-out still, original 57) at lower PSNR (31.7 vs 37.3 dB).
files: scripts/phw/comfy.py, scripts/phw/transform.py, tests/test_comfy.py, tests/test_phw3.py, references/upscale-restore.md, scripts/phw/core.py, .claude-plugin/plugin.json.
The stub that refused `--method realesrgan` is now a rung 3 route on ComfyUI core nodes (UpscaleModelLoader, ImageUpscaleWithModel), recorded with invented_detail: true and falling back to Lanczos when the server or model is missing. Real-ESRGAN is BSD-3-Clause; phw downloads nothing.

### C-20261129-2 · 2026-11-29 · 0.28.1: provenance headers on facade.py and its test name the harvest notes
because: harvestwright's final check needs the notes id and source URL in each built file.
files: scripts/phw/facade.py, tests/test_phw26.py, scripts/phw/core.py, .claude-plugin/plugin.json.
Comment-only change.

### C-20261129-1 · 2026-11-29 · 0.28.0: facade cuts metric wall textures out of 360 panoramas (harvest of louis-e/orthofacade)
because: harvest notes technique-harvest/ai-docs/sources/local/louis-e-orthofacade.md; `perspective` on an equirectangular image cannot straighten its curved lines.
files: scripts/phw/facade.py, scripts/phw/__init__.py, tests/test_phw26.py, skills/photowright/SKILL.md, references/transform-merge.md, scripts/phw/core.py, .claude-plugin/plugin.json.
New `facade` command: output-driven ray sampling of a known wall rectangle, multi-view median, `--mask-green`, unseen texels transparent. Synthetic MAE 0.020 vs 0.088 for corner homography; held-out 0.102 vs 0.155.

### C-20261120-2 · 2026-11-20 · 0.27.0: camraw --match fits the Camera Raw sliders to a reference (arXiv:2610.36896, PREEN)
because: technique harvest of arXiv:2610.36896 (PREEN: Exemplar-Based Color Style Transfer with Smartphone Editor Presets), verdict adopt-partly. The paper matches a reference's look by predicting editor presets rather than remapping colours, so the result stays editable; photowright's only route was `tone --match` (Reinhard Lab transfer), which leaves nothing to tweak.
files: scripts/phw/rawio.py (match_sliders, fit_sliders, lab_signature, hist_overlap, small_copy), tests/test_phw25.py, skills/photowright/SKILL.md, README.md, scripts/phw/core.py, .claude-plugin/plugin.json, ai-docs/notes/bakeoff/camraw-match-2026-11-20.md
`camraw SRC --match REF [--amount A] [--sliders temp,tint,exposure,contrast,whites,blacks,vibrance,saturation] [--fit-size 160]`: a deterministic NumPy pattern search (Hooke-Jeeves) fits the listed sliders on 160 px copies to the reference's Lab mean, spread and 5/25/50/75/95 percentiles with a small pull toward 0, then applies them at full size as an ordinary camraw call; the values are printed with a `replay` line and recorded in the recipe. `--amount` scales temp, tint, vibrance and saturation. Warns when the reference looks like a different scene (Lab signature still over 2.5 apart after the fit, or L or a/b histogram overlap under 0.5), since matching then copies content, not the grade. Written fresh from the paper's idea (no code released; the paper trains a predictor, this fits directly). On the half-image fixture mean dE76 to the truth is 0.29 against Reinhard's 1.55; on 12 same-scene halves of six images 4.94 against 5.56 (fit wins 9 of 12), about 6 s per fit.

### C-20261120-1 · 2026-11-20 · 0.26.0: drift meter for multi-round edits (arXiv:2611.06741, TailSteer)
because: technique harvest of arXiv:2611.06741 (TailSteer: Trajectory-Tail Steering for Drift-Resistant Multi-turn Image Editing), verdict adopt-partly. The paper finds multi-turn edits drift through late-step colour and detail error that compounds with each re-encode; nothing in photowright scored a chain of rounds against round 0.
files: scripts/phw/batchops.py (drift, drift_pair, de2000), tests/test_phw24.py, skills/photowright/SKILL.md, scripts/phw/core.py, .claude-plugin/plugin.json, ai-docs/notes/bakeoff/drift-tailsteer-2026-11-20.md
New `drift ROUND0 ROUND1 ... [--prev] [--mask M]... [--global N[,M]] [--limit-de 4] [--size 1024] [--json]`: per round, median CIE76 and CIEDE2000 dE, share over dE 10, mean L/a/b shift, chroma and Laplacian sharpness ratios, PSNR and block SSIM against round 0 (the previous round with --prev, the latest --global round after one), outside the edit masks only when given; flags "restart from the original or composite back" past the limit. Written fresh from the paper's description (method, not code). On the paper's released example chain it trips at base turn 3 (dE 4.53, b* +2.69) while the TailSteer chain stays under 4 until its intended global change at turn 8.

### C-20261118-23 · 2026-11-18 · 0.25.2: SVG lengths in percent; lineart-trace bake-off
because: the centreline bake-off against lineart-trace 0.2.0 (ai-docs/notes/bakeoff/lineart-trace-2026-11-18.md) crashed `vcheck` on its `<rect width="100%" height="100%">` background.
files: scripts/phw/vector.py (_geom), tests/test_phw23.py, scripts/phw/core.py, .claude-plugin/plugin.json
rect x/y/width/height now accept percentages of the viewport and unit lengths. The bake-off kept the own centreline tracer: it matched or beat lineart-trace on overlap in all four drawings.

### C-20261118-22 · 2026-11-18 · 0.25.1: decompose names a split that did not separate
because: the first real-image run (864x480 game still, Qwen-Image-Layered, 4 layers, seed 7) came back with alpha coverage [1, 1, 1, 0] and recomposite 32.6 dB: layer 3 opaque over layers 1-2 and layer 4 empty, with no warning. Cold 212 s, warm 209 s: sampling, not model load, is the cost.
files: scripts/phw/layered.py (split_warnings), tests/test_phw22.py (SplitWarnings).
decompose now adds a note naming layers hidden under an opaque layer and empty layers, with the fixes to try.

### C-20261118-21 · 2026-11-18 · 0.25.0: decompose an image into RGBA layers (Qwen-Image-Layered, rung 3)
because: references/comfyui-nodes.md listed Qwen-Image-Layered (core, Apache-2.0) as installed on 8199 but not wired.
files: scripts/phw/comfy.py, scripts/phw/layered.py, scripts/phw/core.py, tests/test_phw22.py, skills/photowright/SKILL.md, references/comfyui-nodes.md, .claude-plugin/plugin.json
New `decompose IMG --layers N -o out.psd|out.ora|folder [--png DIR] [--prompt "caption"] [--seed N] [--steps 20]`: core Qwen-Image-Layered after the blueprint "Image to Layers (Qwen-Image-Layered)" at about 640x640 (multiples of 16), layers resized back with Lanczos, bottom first; reports alpha coverage per layer and the recomposite PSNR. Refuses a busy queue; falls back (and `--method colour` runs) to an own k-means colour split that flattens back exactly. Live on 8199: 3 layers in 177 s, recomposite 36.3 dB (ai-docs/notes/bakeoff/layered-live-2026-11-18.md).

### C-20261118-20 · 2026-11-18 · 0.24.0: relight --keep-detail (source detail over IC-Light's lighting)
because: the first live relight run (ai-docs/notes/bakeoff/relight-live-2026-11-18.md) showed IC-Light repaints the whole frame (high-pass correlation with the source 0.46; the car and tail emblem vanished).
files: scripts/phw/transform.py, tests/test_comfy.py, skills/photowright/SKILL.md, scripts/phw/core.py, .claude-plugin/plugin.json
New `relight --keep-detail SIGMA`: Gaussian lows of the relit frame plus the source's highs above SIGMA px; `invented_detail` is false when set. Live on 8199 with sigma 4: high-pass correlation 0.965 (was 0.455), same colour shift. A faint halo can show along hard edges where the lighting changes sharply.

### C-20261118-19 · 2026-11-18 · 0.23.0: relight by prompt and direction (IC-Light + Depth Anything V2 Small, rung 3)
because: references/comfyui-nodes.md listed IC-Light and controlnet_aux DA-V2 Small as installed on 8199 but not wired.
files: scripts/phw/comfy.py, scripts/phw/transform.py, scripts/phw/core.py, tests/test_comfy.py, skills/photowright/SKILL.md, references/comfyui-nodes.md, .claude-plugin/plugin.json
New `relight IMG --prompt "..." --light left|right|top|bottom|none [--seed N]`: kijai IC-Light v1 fc (`LoadAndApplyICLightUnet` + `ICLightConditioning`, iclight_sd15_fc on SD1.5 v1-5-pruned-emaonly) sampled from a direction gradient multiplied by the Depth Anything V2 Small depth (`DepthAnythingV2Preprocessor`, vits only for the licence), at about 0.33 MP in multiples of 64, resized back with Lanczos, alpha kept, `invented_detail` set. Refuses a busy queue like qwen-edit; falls back (and `--method own` runs) to an own directional gain ramp in linear light. Input names checked on /object_info 2026-11-18; no live render yet (GPU busy).

### C-20261118-18 · 2026-11-18 · 0.22.0: Inkscape manual lessons for trace, simplify, vcheck and export
because: ai-docs/notes/inkscape-manual.md (session 35) listed build candidates 1-7, 9 and 12 as open.
files: scripts/phw/vtrace.py, scripts/phw/vector.py, scripts/phw/core.py, tests/test_phw21.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json, ai-docs/notes/inkscape-manual.md
`trace` gains `--speckle A` (drop closed loops under A px^2), `--blur R` (Gaussian pre-blur for halftone screens), `--stack` (each colour also covers the ones above it), `--no-background` (drop the page layer) and `--scans N` (exactly N brightness steps with the thresholds reported; Inkscape gives N+1); the option flags force the own region tracer. The path parser converts arcs exactly to cubics (they were read as lines). `export --units mm|in` writes a viewBox in the same unit (1 user unit = 1 mm). A clip-path is reported in the notes instead of dropped silently. Already built: implicit repeats, H/V, S/T and open-path reports in the parser; simplify tolerance was already absolute (now proven by a test). Not built: clips as a boolean and text to outlines before DXF (no polygon boolean or font outliner at rung 1). tests/test_phw20.py restores PHW_RUNG_MAX and skips its rung 2 tests at rung 1 (the rung 1 suite had 8 failures from that leak).

### C-20261118-17 · 2026-11-18 · 0.21.0: PDF/EPS open, video frames (`frames`), page and frame suffixes
because: HANDOFF session 33 left PDF/EPS open and video layers as the only open coverage rows (8199 busy, so model-route checks waited again).
files: scripts/phw/docio.py, scripts/phw/core.py (sha256 strips a page suffix), scripts/phw/__init__.py, tests/test_phw20.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json, ai-docs/notes/coverage-gaps-2026-11-17.md
Any command now opens `doc.pdf[2]` (pdftoppm or mutool), `art.eps` (Ghostscript) and `clip.mp4[48]` (ffmpeg) as rung 2 external programs, never bundled; `PHW_DOC_DPI` sets the render resolution; `frames VIDEO OUTDIR --every N --max K --width W` writes numbered PNG frames. Each refuses with the install hint when the program is absent or PHW_RUNG_MAX is below 2.

### C-20261118-16 · 2026-11-18 · 0.20.0: `camraw`, HEIC/JXL/camera raw read, `inspect --c2pa-verify`
because: HANDOFF session 32 named the remaining rung 2 rows next (8199 busy, so model-route checks waited again).
files: scripts/phw/rawio.py, scripts/phw/core.py (LOAD_HOOKS, inspect flag), scripts/phw/__init__.py, tests/test_phw19.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json, ai-docs/notes/coverage-gaps-2026-11-17.md
`camraw` is the Camera Raw Basic panel as one recipe of the plugin's own ops in Camera Raw's order. Loading `.heic/.heif/.jxl` registers pillow-heif or pillow-jxl-plugin when present and otherwise refuses with the pip line; camera raw files (`.dng .cr2 .cr3 .nef .arw .raf .orf .rw2` ...) decode through rawpy to 16-bit sRGB. `inspect --c2pa-verify` hands the file to c2patool when it is on PATH.

### C-20261118-15 · 2026-11-18 · 0.19.0: `autoalign --model` rotation/scale/perspective, `hdrmerge --response recover`, layered TIFF, C2PA detection
because: HANDOFF session 31 named the two partial rows (Auto-Align rotation/perspective, HDR camera response) as next, then the rung 2 rows; layered TIFF and Content Credentials detection turned out doable in rung 1.
files: scripts/phw/hdr.py, scripts/phw/layered.py, scripts/phw/core.py, tests/test_phw18.py, tests/test_phw2.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json, ai-docs/notes/coverage-gaps-2026-11-17.md
Auto-Align now takes --model rigid|similarity|homography (Fourier-Mellin log-polar guesses, then pyramid Gauss-Newton Lucas-Kanade; corners within 0.5 px of the true warp). Merge to HDR recovers the camera response (Debevec gsolve, per channel, saved/reused as JSON; under 5% radiance error on a cube-root camera where the sRGB guess is over 2x worse). `save x.tif` writes a layered TIFF (Photoshop tag 37724 holding PSD layer info; GIMP 3 opens the layers) and `open` reads it back. `lensprofile` corrects distortion and vignetting from a lensfun database the user points at (data never bundled; coefficients stored in the recipe). `inspect` reports Content Credentials (JPEG APP11, PNG caBX, JUMBF) with the claim generator.

### C-20261118-14 · 2026-11-18 · 0.18.0: `hdrmerge`, `hdrtone`, `autoalign`, `lasso`, `vpclone`, `widefix`, `comps`, `assets`
because: the gap note's build-next list after 0.17.0 (8199 busy, so the model-route checks waited again).
files: scripts/phw/hdr.py, scripts/phw/comps.py, scripts/phw/__init__.py, scripts/phw/core.py, tests/test_phw17.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json, ai-docs/notes/coverage-gaps-2026-11-17.md.
Merge to HDR (Debevec radiance from brackets with known times, Reinhard or linear output, optional .npy radiance), HDR Toning (Reinhard with a log-detail boost), Auto-Align Layers (translation by phase correlation), Magnetic Lasso (intelligent scissors to a mask) Vanishing Point clone (homography between quads), Adaptive Wide Angle (fisheye to rectilinear, four lens models), Layer Comps (named visibility/opacity/position overrides, one PNG each) and Generator image assets (layers named like files, with % or WxH sizes), each with a numeric proof in tests/test_phw17.py.

### C-20261118-13 · 2026-11-18 · 0.17.0: `caextend`, `shake`, `indexed`, `layerstyle --satin`; live ComfyUI tests never hang
because: the gap note's build-next list after 0.16.0, and the full suite hung in tests/test_comfy.py while another session's render held 8199.
files: scripts/phw/extend.py, scripts/phw/fills.py, scripts/phw/core.py (run --upto), scripts/phw/__init__.py, scripts/phw/core.py, tests/test_phw16.py, tests/test_comfy.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json.
Content-Aware Extend (copy + Poisson blend), Shake Reduction for a known straight trace (Richardson-Lucy), Indexed Color with a dither choice (none, Floyd-Steinberg, ordered Bayer, seeded noise; auto, web, grey, .hex/.gpl palettes) the Satin layer style and History snapshots (`run --upto N`), each with a numeric proof in tests/test_phw16.py. The live ComfyUI tests now skip when the queue is busy or the server takes over 3 s to answer, and cap each wait at PHW_COMFY_TEST_WAIT (240 s).

### C-20261118-12 · 2026-11-18 · 0.16.0: `gradient`, `pattern`, fill layers, `layerstyle`, `blendif`, `replacecolor`, `focusarea`, `erase`, `bucket`
because: the gap note's build-next list after 0.15.0 (ai-docs/notes/coverage-gaps-2026-11-17.md), rung 1 rows.
files: scripts/phw/fills.py, scripts/phw/compose.py, scripts/phw/__init__.py, scripts/phw/core.py, tests/test_phw15.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json.
Gradient tool and gradient/pattern fill layers, layer styles (overlays, inner shadow, inner/outer glow, bevel), Blend If, Replace Color as one command, Focus Area select, Eraser, Magic Eraser and Paint Bucket, NumPy and Pillow only, each with a numeric proof in tests/test_phw15.py.

### C-20261118-11 · 2026-11-18 · 0.15.0: `blurgallery --iris/--path`, `filtergallery`, `paint`, `camove`, `export-layers`, `cropstraighten`
because: the gap note's build-next list after 0.14.0 (ai-docs/notes/coverage-gaps-2026-11-17.md), rung 1 rows.
files: scripts/phw/gallery.py, scripts/phw/toolbox.py, scripts/phw/__init__.py, scripts/phw/core.py, tests/test_phw14.py, skills/photowright/SKILL.md, .claude-plugin/plugin.json.
Iris and Path Blur, Filter Gallery (chain of phw edit commands with a preview sheet), Blur/Sharpen/Smudge brushes along strokes, Content-Aware Move, Export Layers/Artboards to Files and Crop and Straighten Photos, NumPy and Pillow only, each with a numeric proof in tests/test_phw14.py.

### C-20261118-10 · 2026-11-18 · 0.14.0: `variables`, `blurgallery`, `fibers`, `deinterlace`, `ntsc`, `liquify --mode twirl|pucker|bloat`
because: the gap note's build-next list (ai-docs/notes/coverage-gaps-2026-11-17.md), rung 1 rows.
files: scripts/phw/datamerge.py, scripts/phw/gallery.py, scripts/phw/kernels.py, scripts/phw/__init__.py, tests/test_phw13.py, skills/photowright/SKILL.md, scripts/phw/core.py, .claude-plugin/plugin.json.
Variables (CSV data sets over a layers recipe, manifest-skipped reruns, bad rows reported), Tilt-Shift and Field Blur, Fibers, De-Interlace, NTSC Colors and the Twirl/Pucker/Bloat liquify brushes, NumPy only, each with a numeric proof in tests/test_phw13.py.

### C-20261118-9 · 2026-11-18 · 0.13.0: `apply-image`, `fx`, `lensblur`, `liquify`, `filter --kernel`, `canvas --reveal-all`
because: the gap note's build-next list (ai-docs/notes/coverage-gaps-2026-11-17.md); 8199 busy again, so rung 1 rows instead of the model measurements.
files: scripts/phw/kernels.py, scripts/phw/filters.py, scripts/phw/tonal.py, scripts/phw/__init__.py, tests/test_phw12.py, skills/photowright/SKILL.md, scripts/phw/core.py, .claude-plugin/plugin.json.
Twelve rung 1 rows (Custom kernel, Reveal All, Apply Image/Calculations, Texture, Pointillize, Extrude, Tiles, Lens Blur, Shape Blur, Lens Flare, Lighting Effects, Liquify push), NumPy only, each with a numeric proof in tests/test_phw12.py.

### C-20261118-8 · 2026-11-18 · 0.12.0: `warpfx`, `stylize`, `blurfx`, `tonebrush` commands
because: the gap note's build-next list (ai-docs/notes/coverage-gaps-2026-11-17.md); 8199 busy again, so rung 1 rows instead of the model measurements.
files: scripts/phw/stylize.py, scripts/phw/__init__.py, tests/test_phw11.py, skills/photowright/SKILL.md, scripts/phw/core.py, .claude-plugin/plugin.json.
Seventeen rung 1 rows (Wave, Ripple, Spherize, ZigZag, Lens Correction, Crystallize, Color Halftone, Trace Contour, Diffuse, Wind, Oil Paint, Clouds, Radial spin, Radial zoom, Surface Blur, Dodge/Burn, Sponge), NumPy only, each with a numeric proof in tests/test_phw11.py.

### C-20261118-7 · 2026-11-18 · 0.11.0: `grade`, `detail`, `distort`, `pixelate` commands and a module-shadowing guard
because: the gap note's build-next list (ai-docs/notes/coverage-gaps-2026-11-17.md), and session 24's trap (a module named like a core function was silently replaced by it).
files: scripts/phw/grading.py, scripts/phw/__init__.py, tests/test_phw10.py, skills/photowright/SKILL.md, scripts/phw/core.py, .claude-plugin/plugin.json.
Fourteen rung 1 rows (Brightness/Contrast, Color Balance, Photo Filter, Selective Color, Desaturate, Dehaze, Clarity, Smart Sharpen, Frequency separation, Pinch, Twirl, Polar, Skew, Mosaic), NumPy only, each with a numeric proof; ModuleShadowing test fails if a module in scripts/phw shares a name with a public core attribute.

### C-20261118-6 · 2026-11-18 · 0.10.0: `tone`, `effect` and `canvas` commands for the next rung 1 gaps
because: the coverage gap note's build-next list (ai-docs/notes/coverage-gaps-2026-11-17.md): Auto Tone/Contrast/Color, Vibrance, Shadows/Highlights, Match Color, Add Noise, Emboss, Find Edges, Canvas Size, Trim.
files: scripts/phw/tonal.py, scripts/phw/__init__.py, tests/test_phw9.py, skills/photowright/SKILL.md, scripts/phw/core.py, .claude-plugin/plugin.json.
NumPy only; Match Color stores the reference's Lab statistics in the step so a replay needs no reference file. Module is `tonal.py` because `core.tone` already exists and `from . import tone` silently returned that function. Proofs in tests/test_phw9.py.

### C-20261118-5 · 2026-11-18 · 0.9.0: `filter` and `color` commands for rung 1 gaps in the coverage table
because: coverage sweep (ai-docs/notes/coverage-gaps-2026-11-17.md) found Gaussian/Box/Motion Blur, High Pass, Maximum/Minimum, Offset, Invert, Posterize, Threshold, Solarize, Channel Mixer and Gradient Map rows (all rung 1) unbuilt.
files: scripts/phw/filters.py, scripts/phw/__init__.py, tests/test_phw8.py, scripts/phw/core.py, .claude-plugin/plugin.json.
New `filter` (blur gaussian|box|motion, --high-pass, --maximum, --minimum, --offset) and `color` (--invert, --posterize, --threshold, --solarize, --mixer, --gradient-map) commands, NumPy only, encoded values, --mask and --recipe like every op; proofs in tests/test_phw8.py.

### C-20261117-10 · 2026-11-17 · opt-in VTracer 1.x CLI backend after a measured photo win
because: bake-off (ai-docs/notes/bakeoff/vtracer1-2026-11-17.md): VTracer 1.0.0-alpha.4 `--preset poster` scores 0.884 vs 0.840 overlap on the photo, in budget; default 1.0 output equals 0.6.15.
files: scripts/phw/vtrace.py, tests/test_phw4.py, kb/tools.json, references/vectorize.md.
`trace --backend vtracer1` runs the 1.x CLI found via PHW_VTRACER or PATH (photo with --preset poster) and falls back to the own tracer with a note; auto stays on 0.6.15 while 1.0 is alpha.

### C-20261117-9 · 2026-11-17 · 0.8.0: bridge to free editors (GIMP run and compare, Krita, Photopea/Photoshop scripts)
because: Mark's ruling (bridge last, free editors, Photoshop documentation only); measured GIMP 3 reading ORA layers in linear light (mean 8.9, max 60 of 255 off).
files: scripts/phw/bridge.py, tests/test_phw7.py, skills/photowright/SKILL.md.
New `bridge` command; GIMP script forces the blend space so its flatten matches phw within 0.4/255 for ORA and PSD in both spaces.

### C-20261118-4 · 2026-11-18 · 0.7.2: stack/stitch recipes replay after the job folder moves
- because: HANDOFF batch 4 note "`run` was not extended to stack/stitch recipes (they store `others` as absolute paths ... untested)"; design.md says a recipe folder replays to the same pixels
- files: scripts/phw/core.py, scripts/phw/transform.py, tests/test_phw6.py, .claude-plugin/plugin.json
- With `--recipe`, stack and stitch now store the other inputs relative to the recipe folder plus `others_sha256`; `apply_steps` resolves relative `others` against the recipe folder; `run` adds a note naming any other input that is missing or changed. Old recipes with absolute paths still replay. Test: stack recipe copied to a new folder replays bit-identical; changing one input names it in the notes.

### C-20261118-3 · 2026-11-18 · 0.7.1: fill --model qwen-edit --prompt (rung 3, Qwen-Image-Edit-2511)
- because: HANDOFF next item "wire fill by instruction (Qwen-Image-Edit-2511)"; weights, Lightning LoRA, text encoder and VAE are on the 8199 server, core nodes (Apache-2.0, references/comfyui-nodes.md)
- files: scripts/phw/comfy.py, scripts/phw/retouch.py, tests/test_comfy.py, skills/photowright/SKILL.md, references/comfyui-nodes.md, references/retouch-fill.md, .claude-plugin/plugin.json, scripts/phw/core.py
- `phw fill|remove --model qwen-edit --prompt "..." [--seed N]` builds the core 2511 graph (Lightning 4 steps, SetLatentNoiseMask), resizes the result back and composites through the mask, so outside pixels are the source's bit for bit. The step records rung 3, model, LoRA, seed, prompt and invented_detail: true. Server down, rung hidden, node or model missing, or any job already queued (`PHW_COMFY_MAX_AHEAD`, default 0): falls back to the rung 1/2 fill with a `fell back:` note. Chose a `--model` value on `fill` over a new `edit --instruction` command: it reuses region flags, the mask composite and the fallback path. Offline tests only; live run not measured (8199 busy with an H3 render).

### C-20261118-2 · 2026-11-18 · upscale --method seedvr2 (rung 3, ComfyUI core SeedVR2)
- because: HANDOFF next item "wire remaining rung 3 routes"; SeedVR2 3B/7B int8 weights and the core SeedVR2 nodes are on the 8199 server (Apache-2.0 code and weights, references/comfyui-nodes.md)
- files: scripts/phw/comfy.py, scripts/phw/transform.py, tests/test_comfy.py
- `phw upscale --method seedvr2 [--size 3b|7b] [--seed N]` runs one still through the core blueprint's graph (Lanczos to size, SeedVR2Preprocess, tiled VAE, one KSampler step, PostProcessing lab colour fix). The step records model, seed and invented_detail: true and notes to check text and faces; alpha stays Lanczos. Server down or rung hidden: falls back to Lanczos with a `fell back:` note. Offline tests mock the server; the live run is not yet measured (server was busy with a long render).

### C-20261118-1 · 2026-11-17 · worth follow-ups: separating action case, shorter description, DXF/PSD detail on demand
- because: evergreen-worth lite run (ai-docs/log.md 2026-11-17); T-20261117-3; L-20261118-1
- files: evals/evals.json, evals/check.py, evals/run.py, skills/photowright/SKILL.md, references/layered-formats.md, references/vector-formats.md
- action-trace-logo (passed without the skill) is replaced by action-layered-psd: a 2-layer PSD with names, Multiply and 70% opacity plus a layers recipe that `phw run` rebuilds. The description is about 150 tokens with the same neighbour exclusions. The `phw layers` recipe shape and the DXF `--units mm --dpi` sizing moved into "Using phw" sections of the two references. run.py hides check.py from the model until the evidence step.

### C-20261117-3 · 2026-11-17 · 0.7.0: Szeliski proposals built
- because: ai-docs/notes/szeliski.md proposals 1-10; tests/test_phw6.py
- files: scripts/phw/core.py, scripts/phw/transform.py, scripts/phw/compose.py, tests/test_phw6.py, tests/test_phw.py, skills/photowright/SKILL.md, references/image-fundamentals.md, references/retouch-fill.md, references/transform-merge.md
- levels, curves and the new equalize act on luminance by default (`--on channels` keeps the old look; recipes without `on` replay per channel); `--equalize S --tiles N` with interpolated tile curves; `denoise --method bilateral` (Lab Delta E, rung 1); warp and perspective prefilter by mip-mapping where they shrink >2x (zone plate 4x: RMS 0.077 against 0.373 unfiltered); layer `"pyramid": true` multiband paste; `stack --mode median`; upscale records `invented_detail`. Docs: Pillow bicubic a = -0.5, fill routing, stitch projection limit.

### C-20261117-2 · 2026-11-17 · 0.6.0: rung 3 routes through the local ComfyUI
- because: HANDOFF Next item 0 (wire rung 3 to the installed nodes)
- files: scripts/phw/comfy.py (new), scripts/phw/masks.py, scripts/phw/retouch.py, tests/test_comfy.py, skills/photowright/SKILL.md, references/comfyui-nodes.md
- `cutout --model birefnet` (core RemoveBackground), `fill`/`remove --model lama` (Acly inpaint nodes, big-lama) and `select --text` (Florence-2-large boxes into SAM 2.1 base_plus) run through ComfyUI over stdlib HTTP, record model and seed in the recipe step, paste back through the mask, and fall back to rung 1/2 with "fell back: <reason>". `--model` is an alias of `--method`.

### C-20261117-1 · 2026-11-17 · 0.5.0: plugin, hub skill, evals, README, SECURITY
- because: Step F of the continue prompt; T-20261117-1
- files: .claude-plugin/, skills/photowright/SKILL.md, evals/, README.md, SECURITY.md, LICENSE, evergreen companions, scripts/phw/core.py
- One hub skill (no siblings: the trigger evals did not show it losing prompts), an eval suite with decoys for artwright, pixelwright, brandwright and comfyui-gen, and a no-skill baseline. phw 0.5.0: raster saves now create the output's parent folder (an `-o out/x.jpg` into a missing folder crashed).
