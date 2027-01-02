# photowright

![photowright: a photograph turning into vector curves and a laser-cut panel](.github/images/banner.jpg)

An agent plugin for Photoshop-like work on images you already have, and for tracing them to vectors. It runs free tools first and its own code before those. Photoshop is never required.

photowright is one skill for AI coding agents plus a command-line tool, `phw.py`, that needs Python with Pillow and NumPy ([how to install](https://github.com/m4bwav/photowright/wiki/Install-Python)). OpenCV, SciPy, scikit-image, VTracer, Inkscape and GIMP are used when they are installed and reported when they are not ([optional tools](https://github.com/m4bwav/photowright/wiki/Optional-Tools)); the model routes need a local ComfyUI ([how to install](https://github.com/m4bwav/photowright/wiki/Install-ComfyUI)).

## What it does

- **Adjust**: levels, curves, exposure, white balance, hue and saturation, LUTs, black and white, Camera Raw sliders (fitted to a reference photo's look with `camraw --match`), crop, straighten, resize (shrink in linear light, enlarge with less ringing), sharpen, denoise, dehaze, clarity, HDR toning, dodge and burn, format, bit depth and colour profile.
- **Select and cut out**: colour, luma, edge and flood selections, mask editing, a magnetic lasso, the parts in focus, a selection by words (needs a local model), background removal (GrabCut or colour key).
- **Retouch**: spot heal, clone stamp, object removal and content-aware fill, red eye, dust and scratches, old-photo pass, content-aware move and extend, camera-shake reduction.
- **Transform and merge**: mesh warp, liquify, perspective, lens and wide-angle correction, upscale (Lanczos, or SeedVR2 and Real-ESRGAN through ComfyUI), exposure fusion, merge to HDR and focus stacks, panorama stitch, new light from a side you name (`relight`).
- **Filters**: blurs with tilt-shift and lens bokeh, distortions, halftone, oil paint, textures, lens flare, gradients and patterns. `filtergallery` chains several and shows a preview.
- **Layers**: composite a layer recipe with blend modes, masks, clipping, text, shapes, layer styles and shadows; read and write PSD and ORA; export layers to files; one picture per row of a CSV file (`variables`); split a flat image into layers (`decompose`), and with `--keep-source` the background keeps the source's own pixels.
- **Batch**: one recipe over a folder, a dry run until `--apply`, never overwriting; before/after sheets, diffs (with a revision compare for drawings and scans, `--ink`: removed in red, added in blue), and drift across several edit rounds: colour, sharpness, and whether the picture moved (`drift`).
- **Sort a folder**: `pixelart` finds pixel art, in videos too, and `photo` tells real photographs from drawings and renders (with a CLIP model, so it needs PyTorch and Transformers). Both list their hits and move them only when you ask.
- **Trace to vectors**: logos, icons, line art, photos, pixel art and centrelines to SVG, checked by rendering the SVG back against the source; simplify; export SVG, PDF, EPS or DXF (millimetres for laser and vinyl cutters).

The wiki lists [every command with its options](https://github.com/m4bwav/photowright/wiki/Command-List) and shows [worked examples](https://github.com/m4bwav/photowright/wiki/Commands).

Every edit is a step in a recipe that `phw.py run` replays, and every result says which tool did each step and at which rung: own code (1), free tools (2), local models (3).

## Install

New to this? Start with [Getting started](https://github.com/m4bwav/photowright/wiki/Getting-Started).

```
claude plugin marketplace add m4bwav/photowright
claude plugin install photowright@photowright
```

Google Antigravity: `agy plugin install https://github.com/m4bwav/photowright`.

Then check the tools from a clone with `python scripts/phw.py doctor`; in an installed plugin the script is under the plugin root (`${CLAUDE_PLUGIN_ROOT}/scripts/phw.py doctor`).

## Privacy

photowright sends your images nowhere. The model routes talk to the ComfyUI at `http://127.0.0.1:8199`; if you point `PHW_COMFY_URL` at another computer, the images go there. `photo` loads its CLIP model through Transformers, which downloads it from Hugging Face the first time.

## Not for

Critiquing or ranking images (artwright), pixel art and sprites (pixelwright), brand marks made from nothing (brandwright), or generating new images (comfyui-gen).

## Tests

`python -m unittest discover -s tests` (run it again with `PHW_RUNG_MAX=1` to test own code alone). Skill evals: `python evals/run.py`, results in [TESTS.md](TESTS.md).

## Licence

MIT. Copyleft tools (GIMP, Inkscape, Potrace) are called as separate programs, never bundled.
