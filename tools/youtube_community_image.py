#!/usr/bin/env python3
"""Square (1080x1080) image for a YouTube Community post of a research note.

YouTube shows Community post images as squares and crops wider ones (such as the
1200x630 blog share image), so every note gets this 1:1 card instead.

Usage:
    python3 tools/youtube_community_image.py OUT.png --title "Note title" --date "10 Dec 2026" \
        [--stat "+109%|First HoldCo, 16 Feb to 10 Dec"] [--stat "-43%|International Breweries"]

Up to three --stat lines ("BIG NUMBER|what it is"). Output is a 1080x1080 PNG, well under 1 MB.
"""
import argparse
import textwrap

from PIL import Image, ImageDraw, ImageFont

GREEN = (18, 42, 12)
GOLD = (212, 168, 90)
WHITE = (255, 255, 255)
SOFT = (205, 215, 195)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)


def make(out, title, date, stats):
    W = H = 1080
    im = Image.new("RGB", (W, H), GREEN)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 12], fill=GOLD)
    d.text((80, 80), "STREET RESEARCH", font=font(INTER % "Bold", 34), fill=GOLD)
    y = 150
    tf = font(SERIF, 66)
    for ln in textwrap.wrap(title, 24)[:5]:
        d.text((80, y), ln, font=tf, fill=WHITE)
        y += 84
    y += 40
    for big, small in stats[:3]:
        d.rectangle([80, y + 6, 88, y + 96], fill=GOLD)
        d.text((112, y), big, font=font(INTER % "ExtraBold", 64), fill=WHITE)
        d.text((112, y + 72), small, font=font(INTER % "Medium", 28), fill=SOFT)
        y += 130
    d.text((80, H - 150), "The MoloneyStreetRe", font=font(INTER % "Bold", 34), fill=GOLD)
    d.text((80, H - 100), f"{date}  ·  moloneystreetre.com/blog", font=font(INTER % "Medium", 28), fill=SOFT)
    d.text((W - 80, H - 100), "Not personal advice", font=font(INTER % "Medium", 24), fill=SOFT, anchor="ra")
    im.save(out, optimize=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--title", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--stat", action="append", default=[])
    a = p.parse_args()
    make(a.out, a.title, a.date, [tuple((s.split("|", 1) + [""])[:2]) for s in a.stat])
