"""Mistwright Lite covers in the Mendbox style: navy gradient, name with an orange second part, orange benefit
line, one result image, orange FREE pill, 8 % margins, readable at 300 px (see cleanquad's make_lite_covers.py and
mistwright/marketing/scripts/make_cover.py). The image is the full version's hero render
../mistwright/marketing/renders/hero/hall_after.png: a hall, the God Rays preset, one click of Fog to Camera -
a preset and a button Lite has, on the same fog material.
  uv run --no-project --with pillow python marketing/make_cover.py -> marketing/cover/*.jpg|png"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "cover")
HERO = os.path.join(HERE, "../../mistwright/marketing/renders/hero/hall_after.png")
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
WHITE, ORANGE, DIM = (232, 240, 250), (255, 138, 31), (120, 150, 182)
TOP, BOT = (20, 58, 92), (5, 13, 22)
P1, P2 = "Mistwright ", "Lite"
BENEFIT = "Fog & god rays in one click"
SUB = "Free Blender add-on"
FOOT = "EEVEE + Cycles  |  Blender 4.2+"


def f(px):
    return ImageFont.truetype(FONT, int(px))


def background(W, H):
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        u = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * u) for a, b in zip(TOP, BOT)))
    return bg


def cover_crop(im, aspect, fx=0.60, fy=0.42):
    W, H = im.size
    w, h = (int(H * aspect), H) if W / H > aspect else (W, int(W / aspect))
    x = min(max(0, int(W * fx - w / 2)), W - w)
    y = min(max(0, int(H * fy - h / 2)), H - h)
    return im.crop((x, y, x + w, y + h))


def fade_mask(w, h, left=0.0, bottom=0.0):
    m = Image.new("L", (w, h), 255)
    px = m.load()
    for x in range(w):
        for y in range(h):
            a = 1.0
            if left and x < w * left:
                u = x / (w * left)
                a = min(a, u * u * (3 - 2 * u))
            if bottom and y > h * (1 - bottom):
                u = (h - 1 - y) / (h * bottom)
                a = min(a, u * u * (3 - 2 * u))
            px[x, y] = int(255 * a)
    return m


def hero():
    return Image.open(HERO).convert("RGB").point(lambda v: min(255, int(v * 1.18)))


def logo(d, x, y, px, maxw, center=False):
    while f(px).getlength(P1 + P2) > maxw:
        px -= 1
    w = f(px).getlength(P1 + P2)
    if center:
        x = x - w / 2
    d.text((x, y), P1, font=f(px), fill=WHITE)
    d.text((x + f(px).getlength(P1), y), P2, font=f(px), fill=ORANGE)
    return px


def pill(d, x1, y0, s, px):
    w = f(px).getlength(s) + px * 1.1
    h = px * 1.6
    d.rounded_rectangle((x1 - w, y0, x1, y0 + h), radius=h / 2, fill=ORANGE)
    d.text((x1 - w / 2, y0 + h / 2), s, font=f(px), fill="white", anchor="mm")


def tall(W, H, name, foot=True):
    """square / itch: picture on top fading into the navy, the text under it"""
    bg = background(W, H)
    ih = int(H * 0.58)
    img = cover_crop(hero(), W / ih).resize((W, ih), Image.LANCZOS)
    bg.paste(img, (0, 0), fade_mask(W, ih, bottom=0.35))
    d = ImageDraw.Draw(bg)
    s = H / 1024
    m = int(min(W, H) * 0.08)
    pill(d, W - m, m * 0.6, "FREE", 46 * s)
    px = logo(d, W / 2, H * 0.57, 150 * s, W - 2 * m, center=True)
    y = H * 0.57 + px * 1.55
    d.text((W / 2, y), BENEFIT, font=f(60 * s), fill=ORANGE, anchor="mm")
    d.text((W / 2, y + 84 * s), SUB, font=f(46 * s), fill=WHITE, anchor="mm")
    if foot:
        d.text((W / 2, H - m * 0.75), FOOT, font=f(28 * s), fill=DIM, anchor="mm")
    bg.save(os.path.join(OUT, name), quality=93)


def wide(W, H, name):
    bg = background(W, H)
    iw = int(W * 0.60)
    img = cover_crop(hero(), iw / H, fx=0.62, fy=0.45).resize((iw, H), Image.LANCZOS)
    bg.paste(img, (W - iw, 0), fade_mask(iw, H, left=0.42))
    d = ImageDraw.Draw(bg)
    s = H / 720
    m = int(W * 0.06)
    pill(d, W - m, m * 0.7, "FREE", 34 * s)
    px = logo(d, m, H * 0.20, 104 * s, W * 0.56)
    d.text((m + 3 * s, H * 0.20 + px * 1.45), BENEFIT, font=f(46 * s), fill=ORANGE)
    d.text((m + 3 * s, H * 0.20 + px * 1.45 + 72 * s), SUB, font=f(38 * s), fill=WHITE)
    d.text((m + 3 * s, H * 0.84), FOOT + "  |  Mendbox Studio", font=f(22 * s), fill=DIM)
    bg.save(os.path.join(OUT, name), quality=93)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    tall(1024, 1024, "cover_square_1024.jpg")        # Gumroad thumbnail, Blendkit thumbnail
    tall(630, 500, "cover_itch_630x500.jpg", foot=False)   # itch.io cover
    wide(1280, 720, "cover_1280x720.jpg")            # GitHub social preview, Gumroad first cover
    sheet = Image.new("RGB", (300 + 10 + 300 + 10 + 300, 300), (40, 40, 40))   # each at 300 px wide
    sheet.paste(Image.open(OUT + "/cover_square_1024.jpg").resize((300, 300), Image.LANCZOS), (0, 0))
    sheet.paste(Image.open(OUT + "/cover_itch_630x500.jpg").resize((300, 238), Image.LANCZOS), (310, 0))
    sheet.paste(Image.open(OUT + "/cover_1280x720.jpg").resize((300, 169), Image.LANCZOS), (620, 0))
    sheet.save(OUT + "/contact_300.jpg", quality=90)
    print("covers done", OUT)
