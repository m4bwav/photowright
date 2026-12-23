# Upscale, denoise, restore
<!-- harvestwright: al-upscaling https://insiderllm.com/guides/ai-upscaling-locally-real-esrgan-supir-comfyui/ tier - 2026-12-03 -->

Checked 2026-11-16.

## Resampling done right (rung 1)
- Decode sRGB to linear light, resize, encode back; resizing gamma-encoded values darkens fine detail. https://www.ericbrasseur.org/gamma.html
- Downscaling needs a kernel widened by the scale factor (antialiasing); Pillow's `resize` does this. https://pillow.readthedocs.io/en/stable/handbook/concepts.html#filters
- Lanczos-3 for photos, nearest for pixel art; premultiply alpha before resampling. https://www.libvips.org/API/current/libvips-resample.html
- Recovered vs invented: classic resampling invents nothing. Any model output is flagged invented in the recipe; measure it by downscaling the result back to source size and diffing against the source (large residual = hallucinated detail), and keep the source as its own layer. `upscale` prints that distance as `back_psnr` for every model route.

## Denoise
| Tool | Licence | Default? | Source |
|---|---|---|---|
| Non-local means | OpenCV Apache-2.0 | YES | https://docs.opencv.org/4.x/d5/d69/tutorial_py_non_local_means.html |
| BM3D (`bm3d` package) | own terms, not verified commercial | NO until checked | https://pypi.org/project/bm3d/ |
| SCUNet | Apache-2.0 | YES | https://github.com/cszn/SCUNet |
| NAFNet | MIT | YES | https://github.com/megvii-research/NAFNet |

Measured 2026-12-15 (harvestwright ishandutta2007-image-denoising-landscape; Noise2Self, Batson and Royer 2019, https://arxiv.org/abs/1901.11365, ideas only; rung 1 only, no OpenCV): four Kodak photos (http://r0k.us/graphics/kodak/) with Gaussian noise added at sigma 5, 15 and 30 on the 8-bit scale, PSNR against the clean photo, averaged over the four.
- The fixed defaults hurt light noise. At sigma 5, `denoise` (median radius 1) took 34.18 dB down to 28.05 dB, and `--method bilateral` (colour sigma 8) to 33.28 dB. At sigma 30 the bilateral default barely helped (18.88 to 19.75 dB) where colour sigma 32 reached 22.96 dB. Look at a photo's noise before denoising it, and raise the bilateral colour sigma with the noise.
- Noise2Self calibration needs no clean reference. Make a J-invariant copy of the filter: split the pixels into a 4 by 4 grid of offsets, replace each group by its 4-neighbour mean, filter, and keep the filter's output only on that group. The strength whose copy best predicts the noisy image is the best strength for that copy. With a guard that keeps the input when the best loss is at least twice the noise variance (estimated from the finest diagonal Haar band), calibrated on a 256 px centre crop, the result was mixed. It kept light-noise photos untouched (median at sigma 5: 34.18 against 28.05 dB) and found strong bilateral settings for heavy noise (sigma 30: 23.30 against 19.75 dB). At sigma 15 it lost (bilateral 25.86 against 27.00 dB, median 25.36 against 26.14 dB). The J-invariant output throws away each pixel's own value, and a crop's best strength does not always hold for the whole frame.
- Held out (scikit-image's astronaut photo, NASA, another family): the same pattern. Median at sigma 5 went from 34.51 dB with the input kept to 31.55 dB with the default. Bilateral at sigma 30 went from 20.40 dB with the default to 25.24 dB calibrated. The calibrated median lost 0.75 dB at sigma 15. Not wired into `denoise`: the part worth building next is a noise check (the Haar estimate) that warns or skips before a light-noise photo is smoothed.

## Upscalers
| Model | Licence | Default? | Source |
|---|---|---|---|
| Real-ESRGAN (x4plus, anime6B) | BSD-3-Clause, weights in repo releases | YES | https://github.com/xinntao/Real-ESRGAN |
| SwinIR | Apache-2.0 | YES | https://github.com/JingyunLiang/SwinIR |
| HAT | Apache-2.0 | YES | https://github.com/XPixelGroup/HAT |
| Steppe 2.0 with its AyVAE codec (2x, RGB and RGBA) | MIT, code and weights; translators for other VAEs carry their own terms | NO: not run here | https://github.com/TensorForger/ComfyUI-Steppe |
| 4x-UltraSharp | CC BY-NC-SA 4.0 | NO | https://openmodeldb.info/models/4x-UltraSharp |

Measured 2026-12-03 (harvestwright al-upscaling, insiderllm.com upscaling guide; ideas only): three generated stills shrunk 4x with a box filter and brought back up. Real-ESRGAN x4plus kept Laplacian variance near the original's (54 to 212 against originals of 100 to 389) where Lanczos fell to 2 to 12; PSNR went the other way on two of three (held-out 31.7 dB against Lanczos 37.3 dB), the usual sharpness-versus-fidelity trade. About 1.1 s per still on a 16 GB card once loaded (13 s cold). Opt-in, never the default; flag invented detail on text and faces.

Community upscalers on OpenModelDB each carry their own licence; check per model. https://openmodeldb.info/

### Pulling an enlargement back to its source: `--match-source`
<!-- harvestwright: 1yq3zyn-steppe2-ayvae https://www.reddit.com/r/StableDiffusion/comments/1yq3zyn/ tier - 2026-12-23 -->
`upscale IN --method seedvr2 --match-source`, or for a picture any other upscaler made from IN: `upscale IN --method file --enlarged BIG.png --match-source`. One round of back-projection (Irani and Peleg 1991, https://doi.org/10.1016/1049-9652%2891%2990045-L): shrink the enlargement to the source's size, enlarge what is missing, add it.

Measured 2026-12-23 against true photos, PSNR and SSIM on luma. Tuning set: six Axis-V1 photos (refine-axis, CC BY 4.0) in the source and output pairs that Steppe's author publishes. Held out: Kodak photos 1, 5, 8, 19 and 23 (http://r0k.us/graphics/kodak/), shrunk to half with Lanczos.

| Kodak, mean of five | PSNR before | after | SSIM before | after |
|---|---:|---:|---:|---:|
| SeedVR2 7B | 22.58 | 25.46 | 0.665 | 0.790 |
| SeedVR2 3B | 21.33 | 25.08 | 0.620 | 0.784 |
| Real-ESRGAN x4plus | 27.02 | 28.58 | 0.831 | 0.867 |
| Lanczos (no model) | 27.63 | | 0.849 | |

On a clean source the flag makes SeedVR2 more faithful, not more faithful than Lanczos, so use a model there for texture, not for accuracy.

- Both scores rose on 15 of 15 Kodak pairs, and on all 18 Axis-V1 pairs (SeedVR2 7B, Real-ESRGAN and Steppe outputs). Matching only the mean and contrast of each channel gave under 0.7 dB on the five pairs tried, so the gain is not just colour.
- Use it on a clean, sharp source: a render, a scan, a photo that was only shrunk. A source with noise (sigma 8) got its noise back: SSIM fell on 5 of 6. On a blurred source it undid the sharpening: PSNR fell on 2 of 6 and the added edges fitted the photo worse on 6 of 6. That is why it is off by default.
- Look at 1:1 afterwards. Where the model moved an edge, a faint second edge can show. Lettering the model rewrote stays rewritten: paste the Lanczos enlargement over it.
- On clean sources Real-ESRGAN stays closer to the photo than SeedVR2 7B (all five Kodak photos and the four Axis-V1 photos at 2x). SeedVR2 is for damaged ones.

Steppe 2.0 (TensorForger, 2026-12-21), read and scored from the author's published pictures, not run: at 2x it stayed closer to the photo than SeedVR2 7B on 4 of 4 (PSNR 31.7 against 29.4, 29.1 against 25.3, 25.1 against 23.7, 22.3 against 21.2), at 4x a little behind on 2 of 2. The author picked the pictures and tuned the settings for each. Small lettering that is readable in the plain enlargement came out as invented signs. Its ComfyUI loaders download missing weights by themselves.

## Face and old-photo restore
| Model | Licence | Default? | Source |
|---|---|---|---|
| GFPGAN | Apache-2.0 (third-party parts listed in LICENSE) | YES, flagged invented | https://github.com/TencentARC/GFPGAN/blob/master/LICENSE |
| CodeFormer | S-Lab License 1.0, non-commercial | NO | https://github.com/sczhou/CodeFormer/blob/master/LICENSE |
| Bringing Old Photos Back to Life | MIT | YES (old stack, heavy setup) | https://github.com/microsoft/Bringing-Old-Photos-Back-to-Life |

Face restorers change identity; output them as a separate masked layer flagged invented.

## On disk
`models/upscale_models` holds `RealESRGAN_x4plus.pth` (64 MB, since 2026-12-03; `upscale --method realesrgan`). Also video latent upscalers (LTX, MiniMax H3). Face locators present: `ultralytics/bbox/face_yolov8m.pt`, `detection/mediapipe_face_fp32.safetensors`.
