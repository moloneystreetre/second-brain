#!/usr/bin/env python3
"""Vertical thumbnail (1080x1920 PNG) for a voiced reel, in the live Shorts look: photo, dark-green fade,
gold wordmark, big headline with the key line in gold, one supporting line, site footer.

Usage: reel_thumbnail.py PICTURE OUT.png --head "White part" --key "Gold part" --body "Supporting line"
Matches tools/voiced_reel.py, minus the progress bar and captions, with a headline that reads at phone size.
"""
import argparse
from PIL import Image, ImageDraw
from voiced_reel import BRAND, CREAM, FOREST_DARK, GOLD, H, W, font, wrap


def make(picture, out, head, key, body):
    img = Image.open(picture).convert("RGB")
    k = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    img = img.crop((x, y, x + W, y + H)).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    hf, bf = font(124, "ExtraBold"), font(50, "SemiBold")
    lines = [(t, CREAM) for t in wrap(d, head, hf, W - 130)] + [(t, GOLD) for t in wrap(d, key, hf, W - 130)]
    sub = wrap(d, body, bf, W - 170)
    top = 1640 - len(lines) * 136 - 40 - len(sub) * 64
    for r in range(360):
        d.line([(0, r), (W, r)], fill=FOREST_DARK + (int(245 * (1 - r / 360) ** 0.8),))
    fade = top - 260
    for r in range(fade, H):
        d.line([(0, r), (W, r)], fill=FOREST_DARK + (int(242 * min(1, (r - fade) / 330)),))
    d.text((60, 84), BRAND, font=font(58, "ExtraBold"), fill=GOLD)
    d.rectangle([60, 162, 200, 169], fill=GOLD)
    yy = top
    for t, c in lines:
        d.text((64, yy), t, font=hf, fill=c); yy += 136
    yy += 40
    d.rectangle([66, yy + 4, 74, yy + len(sub) * 64 - 8], fill=GOLD)
    for t in sub:
        d.text((102, yy), t, font=bf, fill=CREAM); yy += 64
    d.text((W // 2, 1752), "moloneystreetre.com", font=font(52), fill=CREAM, anchor="mm")
    d.text((W // 2, 1832), "Research and education, not personal advice.", font=font(32, "Medium"), fill=CREAM, anchor="mm")
    Image.alpha_composite(img, ov).convert("RGB").save(out)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("picture"); a.add_argument("out")
    for n in ("head", "key", "body"):
        a.add_argument("--" + n, required=True)
    a = a.parse_args(); make(a.picture, a.out, a.head, a.key, a.body)
