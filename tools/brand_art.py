"""Brand art from existing assets (assets/ui/logo.png, assets/ui/cards/hero.png): the boot splash, the app icon and
the Android adaptive icon. One background colour everywhere = the night-blue wallpaper of the title screen, so the
OS splash → Godot splash → in-game cover → title never flashes.
Run: python3 tools/brand_art.py   Out: assets/brand/*.png"""
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "brand")
BG = (0x0E, 0x56, 0x7C)          # application/boot_splash/bg_color (title wallpaper)
os.makedirs(OUT, exist_ok=True)

logo = Image.open(os.path.join(ROOT, "assets", "ui", "logo.png")).convert("RGBA")
hero = Image.open(os.path.join(ROOT, "assets", "ui", "cards", "hero.png")).convert("RGBA")

def soft_shadow(im, off=(0, 10), blur=14, alpha=110):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh.putalpha(a); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", (im.width + abs(off[0]) * 2, im.height + abs(off[1]) * 2), (0, 0, 0, 0))
    out.alpha_composite(sh, (abs(off[0]) + off[0], abs(off[1]) + off[1])); out.alpha_composite(im, (abs(off[0]), abs(off[1])))
    return out

# ── boot splash: 1920×1080 canvas, logo centred (stretch mode "Keep": phones wider than 16:9 get bg-colour sides) ──
W, H = 1920, 1080
sp = Image.new("RGBA", (W, H), BG + (255,))
lh = 470; lw = round(logo.width * lh / logo.height)
lg = soft_shadow(logo.resize((lw, lh), Image.LANCZOS))
sp.alpha_composite(lg, ((W - lg.width) // 2, (H - lg.height) // 2 - 20))
sp.convert("RGB").save(os.path.join(OUT, "splash.png"))

# ── the hero's face: crumpled paper + two sewing-button eyes (reads at 48 px, unlike the word) ──
bbox = hero.getbbox()
# whole arm span (so the pipe-cleaner arms end naturally) and the body down past the visible area (no hard cut)
face = hero.crop((58, 72, 458, 472))
EYE_Y = (180 - 72) / 400                   # eyes' height inside the crop

def icon_fg(size, frac, eye_at=0.46):
    """transparent canvas; the face `frac` of the canvas wide, eyes at `eye_at` of the height; the body runs off
    the bottom edge so the launcher mask, not a crop line, ends it"""
    c = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    s = round(size * frac); f = face.resize((s, s), Image.LANCZOS)
    c.alpha_composite(f, ((size - s) // 2, round(size * eye_at - EYE_Y * s)))
    return c

# Android adaptive icon 432×432: the visible mask is the centre 288 px, the always-safe circle 264 px
icon_fg(432, 0.74).save(os.path.join(OUT, "icon_fg_432.png"))
Image.new("RGB", (432, 432), BG).save(os.path.join(OUT, "icon_bg_432.png"))
# monochrome (themed icons, Android 13): the face silhouette in white
mono = icon_fg(432, 0.74); a = mono.split()[3]
Image.merge("RGBA", (a.point(lambda v: 255),) * 3 + (a,)).save(os.path.join(OUT, "icon_mono_432.png"))

# legacy / project icon: rounded square in the brand colour with the face
def square_icon(size):
    c = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 5, fill=255)
    bg = Image.new("RGBA", (size, size), BG + (255,)); c.paste(bg, (0, 0), m)
    c.alpha_composite(icon_fg(size, 1.05, 0.44))
    c.putalpha(Image.composite(c.split()[3], Image.new("L", (size, size), 0), m))   # clip to the rounded square
    return c
square_icon(192).save(os.path.join(OUT, "icon_192.png"))
square_icon(512).save(os.path.join(OUT, "icon_512.png"))

# preview board for review: splash, adaptive icon in a circle mask and a squircle mask, legacy icon at 48 px
board = Image.new("RGB", (1500, 560), (30, 30, 36)); bd = ImageDraw.Draw(board)
board.paste(sp.convert("RGB").resize((768, 432)), (20, 60))
full = Image.alpha_composite(Image.new("RGBA", (432, 432), BG + (255,)), Image.open(os.path.join(OUT, "icon_fg_432.png")))
crop = full.crop((72, 72, 360, 360))               # what the launcher shows (288 px)
for k, shape in enumerate(("circle", "squircle")):
    m = Image.new("L", (288, 288), 0); d = ImageDraw.Draw(m)
    if shape == "circle": d.ellipse((0, 0, 287, 287), fill=255)
    else: d.rounded_rectangle((0, 0, 287, 287), radius=90, fill=255)
    board.paste(crop, (820 + k * 310, 60), m)
small = square_icon(192).resize((48, 48), Image.LANCZOS)
board.paste(small, (820, 400), small); board.paste(square_icon(192).resize((96, 96), Image.LANCZOS), (900, 380), square_icon(192).resize((96, 96), Image.LANCZOS))
board.save(os.path.join(ROOT, "docs", "art", "brand_board.png"))
print("BRAND OK", sp.size, bbox)
