"""Rung 3 helper for `phw photo`: CLIP ViT-L/14 zero-shot "photograph vs artwork" score per image.

Runs in a Python that has torch + transformers (PHW_TORCH_PYTHON), not in phw's own interpreter.
Reads image paths from the file named in argv[1], one per line; prints one JSON line per image:
{"path": ..., "clip": 0..1} or {"path": ..., "error": ...}. The score is the softmax mass (temperature 25)
on the photo prompts against the art prompts; calibrated on 600 wallpapers on 2026-12-17 (see CHANGELOG).
"""
import json
import os
import sys

# this folder holds kernels.py etc.; transformers imports a package named `kernels`, so keep it off the path
sys.path = [q for q in sys.path if os.path.abspath(q or ".") != os.path.dirname(os.path.abspath(__file__))]

MODEL = "openai/clip-vit-large-patch14"
PHOTO = ["a photograph", "a photo taken with a camera", "a landscape photograph", "a portrait photograph",
         "a photo of a city", "a nature photograph", "a close-up photo", "a wildlife photo", "an aerial photo",
         "a black and white photograph", "a photo of food", "a photo of a building",
         "a long exposure photograph", "a space telescope image"]
ART = ["a digital illustration", "a digital painting", "a 3D render", "an anime drawing", "pixel art",
       "a vector graphic", "a screenshot of a video game", "a text graphic", "a cartoon", "concept art",
       "an oil painting", "a CGI render", "a fantasy artwork", "a woodblock print", "an engraving",
       "a comic book page", "a watercolor painting", "a poster", "a pencil sketch", "an AI generated image",
       "a manga illustration", "a painting of a landscape"]
TEMP = 25.0
BATCH = 32


def main():
    import torch
    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    dt = torch.float16 if dev == "cuda" else torch.float32
    m = CLIPModel.from_pretrained(MODEL, torch_dtype=dt).to(dev).eval()
    pr = CLIPProcessor.from_pretrained(MODEL)

    def unit(f):
        f = getattr(f, "pooler_output", f)          # transformers 5 returns an output object
        return f / f.norm(dim=-1, keepdim=True)

    with torch.no_grad():
        t = pr(text=PHOTO + ART, return_tensors="pt", padding=True).to(dev)
        tf = unit(m.get_text_features(**t))
    paths = [p.strip() for p in open(sys.argv[1], encoding="utf-8") if p.strip()]
    out = sys.stdout
    for i in range(0, len(paths), BATCH):
        ims, ok = [], []
        for p in paths[i:i + BATCH]:
            try:
                with Image.open(p) as im:
                    im.seek(0)
                    ims.append(im.convert("RGB"))
                ok.append(p)
            except Exception as e:  # noqa: BLE001
                out.write(json.dumps({"path": p, "error": str(e)[:200]}) + "\n")
        if not ims:
            continue
        x = pr(images=ims, return_tensors="pt")["pixel_values"].to(dev, dt)
        with torch.no_grad():
            z = (TEMP * unit(m.get_image_features(pixel_values=x)) @ tf.T).float().softmax(-1)
        for p, row in zip(ok, z):
            out.write(json.dumps({"path": p, "clip": round(float(row[:len(PHOTO)].sum()), 4)}) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
