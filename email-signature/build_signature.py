#!/usr/bin/env python3
"""Build the UCT email signature images and HTML in this folder.

Run from anywhere with a Python that has Pillow and matplotlib (for the DejaVu Sans Mono fonts):
    python3 email-signature/build_signature.py

Inputs:  uct-logo.png, portrait.png (300x300 round photo with its blue ring)
Outputs: sig-top.png, sig-personal.png, sig-civil.png, paul-namalomba-signature.png,
         signature.html (self-contained, base64 images), signature-hosted.html (images from the site)
All images are drawn at 2x and shown at half size, so they stay sharp on high-DPI screens.
"""
from __future__ import annotations

import base64
from html import escape
import os
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf"
SF_MONO = Path("/System/Library/Fonts/SFNSMono.ttf")

NAME = "Paul Namalomba"
TITLE_LINES = ["CHIEF TECHNICAL OFFICER (DATA & IT)", "CIVIL ENGINEERING · EBE"]
ALT_TOP = "Paul Namalomba, Chief Technical Officer (Data & IT), Civil Engineering, University of Cape Town"
PERSONAL = ("paulnamalomba.github.io", "https://paulnamalomba.github.io")
CIVIL = ("civil.uct.ac.za", "https://ebe.uct.ac.za/department-civil-engineering")
HOSTED_BASE = "https://paulnamalomba.github.io/email-signature/"

BLUE = (10, 84, 181)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
W, TOP_H, BAR_H = 1200, 384, 80


def title_font(size: int) -> ImageFont.FreeTypeFont:
    if SF_MONO.exists():
        f = ImageFont.truetype(str(SF_MONO), size)
        try:
            f.set_variation_by_name("Light")
        except (OSError, ValueError):
            pass
        return f
    return ImageFont.truetype(str(FONTS / "DejaVuSansMono.ttf"), size)


def spaced(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font, fill, tracking: int) -> None:
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking


def top() -> Image.Image:
    img = Image.new("RGB", (W, TOP_H), WHITE)
    d = ImageDraw.Draw(img)
    d.text((0, 8), NAME, font=ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), 50), fill=BLACK)
    d.rectangle((0, 76, 139, 83), fill=BLACK)
    tf = title_font(26)
    for i, line in enumerate(TITLE_LINES):
        spaced(d, (0, 106 + i * 38), line, tf, BLUE, 5)
    logo = Image.open(HERE / "uct-logo.png").convert("RGBA")
    logo = logo.crop(logo.getchannel("A").getbbox())  # drop the file's transparent margin so it lines up at x=0
    logo = logo.resize((round(logo.width * 90 / logo.height), 90), Image.LANCZOS)
    img.paste(logo, (0, 229), logo)
    portrait = Image.open(HERE / "portrait.png").convert("RGBA")
    img.paste(portrait, (872, 24), portrait)
    d.rectangle((0, 376, W - 1, TOP_H - 1), fill=BLACK)
    return img


def bar(text: str, align: str) -> Image.Image:
    img = Image.new("RGB", (600, BAR_H), BLUE)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), 26)
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    x = 16 if align == "left" else 600 - 16 - (r - l)
    d.text((x - l, (BAR_H - (b - t)) // 2 - t), text, font=f, fill=WHITE)
    return img


def extract_portrait() -> None:
    """One-off: cut the round photo out of the old sig-top.png into portrait.png."""
    src = Image.open(HERE / "sig-top.png").convert("RGBA").crop((872, 24, 1172, 324))
    mask = Image.new("L", (300 * 4, 300 * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 300 * 4 - 1, 300 * 4 - 1), fill=255)
    src.putalpha(mask.resize((300, 300), Image.LANCZOS))
    src.save(HERE / "portrait.png")


def cell(src: str, w: int, h: int, alt: str, href: str, colspan: bool = False) -> str:
    img = (f'<img src="{src}" width="{w}" height="{h}" alt="{escape(alt)}" '
           'style="display:block;border:0;outline:none;text-decoration:none;">')
    span = ' colspan="2"' if colspan else ""
    return f'<td{span} style="padding:0;"><a href="{href}" target="_blank">{img}</a></td>'


def html(srcs: dict[str, str], note: str) -> str:
    rows = (
        f"  <tr>{cell(srcs['top'], 600, 192, ALT_TOP, PERSONAL[1], colspan=True)}</tr>\n"
        "  <tr>\n"
        f"    {cell(srcs['personal'], 300, 40, PERSONAL[0], PERSONAL[1])}\n"
        f"    {cell(srcs['civil'], 300, 40, CIVIL[0], CIVIL[1])}\n"
        "  </tr>\n"
    )
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        "<title>Paul Namalomba – UCT Email Signature</title></head>\n"
        '<body style="margin:24px;font-family:Arial,sans-serif;">\n'
        f"<!-- {note} -->\n<!-- SIGNATURE START -->\n"
        '<table cellpadding="0" cellspacing="0" border="0" role="presentation" '
        'style="border-collapse:collapse;width:600px;max-width:600px;">\n'
        f"{rows}</table>\n<!-- SIGNATURE END -->\n</body></html>\n"
    )


def main() -> None:
    if not (HERE / "portrait.png").exists():
        extract_portrait()
    files = {"top": "sig-top.png", "personal": "sig-personal.png", "civil": "sig-civil.png"}
    images = {"top": top(), "personal": bar(PERSONAL[0], "left"), "civil": bar(CIVIL[0], "right")}
    for key, im in images.items():
        im.save(HERE / files[key], optimize=True)

    full = Image.new("RGB", (W, TOP_H + BAR_H), WHITE)
    full.paste(images["top"], (0, 0))
    full.paste(images["personal"], (0, TOP_H))
    full.paste(images["civil"], (600, TOP_H))
    full.save(HERE / "paul-namalomba-signature.png", optimize=True)

    def data_uri(name: str) -> str:
        return "data:image/png;base64," + base64.b64encode((HERE / name).read_bytes()).decode()

    (HERE / "signature.html").write_text(html(
        {k: data_uri(v) for k, v in files.items()},
        "Self-contained: open in a browser, Ctrl+A, Ctrl+C, paste into Outlook / Apple Mail / Thunderbird signature settings.",
    ), encoding="utf-8")
    (HERE / "signature-hosted.html").write_text(html(
        {k: HOSTED_BASE + v for k, v in files.items()},
        f"For Gmail: push this folder so the PNGs are live under {HOSTED_BASE}, then open this file, copy and paste into Gmail signature.",
    ), encoding="utf-8")
    print("built:", ", ".join([*files.values(), "paul-namalomba-signature.png", "signature.html", "signature-hosted.html"]))


if __name__ == "__main__":
    os.chdir(HERE)
    main()
