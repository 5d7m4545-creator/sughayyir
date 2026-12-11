"""Touch buttons as real stationery (addendum 1 (ج)):
jump = blue pen cap, attack = red sewing button with a pencil, shield = red bottle cap with a star,
transform = ruled paper with an origami crane, interact = yellow sticky note, joystick = paper disc + sewing-button knob.
Drawn 4× and downsampled (clean edges). Run: python3 tools/ui_buttons.py → assets/ui/*.png + docs/art/ui_buttons.png"""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "ui"); os.makedirs(OUT, exist_ok=True)
N = 256; K = 4; S = N * K
R = random.Random(5)

def canvas(): return Image.new("RGBA", (S, S), (0, 0, 0, 0))
def done(im, name):
    im = im.resize((N, N), Image.LANCZOS); im.save(os.path.join(OUT, name + ".png")); return im
def shadow(im, off=(0, 18), blur=22, alpha=110):
    a = im.split()[3].point(lambda v: alpha if v > 10 else 0)
    sh = Image.new("RGBA", im.size, (20, 12, 30, 0)); sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base = Image.new("RGBA", im.size, (0, 0, 0, 0)); base.paste(sh, off, sh)
    return Image.alpha_composite(base, im)
def glow(im, c, r, rgba):
    """soft highlight composited over the art (a direct alpha fill would punch a dark hole)"""
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=rgba)
    ov = ov.filter(ImageFilter.GaussianBlur(r * 0.35)); return Image.alpha_composite(im, ov)
def circle(d, c, r, **kw): d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], **kw)
def grain(im, amt=10, seed=1):
    rr = random.Random(seed); px = im.load()
    for _ in range(S * 40):
        x, y = rr.randrange(S), rr.randrange(S); p = px[x, y]
        if p[3] > 0:
            k = rr.randint(-amt, amt); px[x, y] = (max(0, min(255, p[0] + k)), max(0, min(255, p[1] + k)), max(0, min(255, p[2] + k)), p[3])
    return im
def holes(d, c, r, col=(40, 20, 25, 255)):
    for a in (45, 135, 225, 315):
        x = c[0] + math.cos(math.radians(a)) * r; y = c[1] + math.sin(math.radians(a)) * r
        circle(d, (x, y), r * 0.42, fill=col)
C = (S // 2, S // 2 - 10)

# ── jump: blue pen cap seen from above (round top, ridges, the clip) ──
im = canvas(); d = ImageDraw.Draw(im)
d.rounded_rectangle([C[0] - 40, C[1] - 400, C[0] + 40, C[1] + 120], 40, fill=(20, 60, 170, 255))          # clip
d.rounded_rectangle([C[0] - 24, C[1] - 380, C[0] + 24, C[1] + 90], 24, fill=(70, 120, 235, 255))
circle(d, C, 360, fill=(22, 72, 200, 255)); circle(d, C, 330, fill=(35, 95, 225, 255))
for i in range(28):                                                                                       # grip ridges
    a = i / 28 * math.tau
    d.line([C[0] + math.cos(a) * 270, C[1] + math.sin(a) * 270, C[0] + math.cos(a) * 325, C[1] + math.sin(a) * 325], fill=(18, 60, 170, 255), width=14)
circle(d, C, 250, fill=(45, 110, 240, 255))
im = glow(im, (C[0] - 90, C[1] - 110), 130, (170, 200, 255, 120)); d = ImageDraw.Draw(im)                # highlight
for k in range(3):                                                                                        # bite dents
    a = math.radians(200 + k * 25); circle(d, (C[0] + math.cos(a) * 345, C[1] + math.sin(a) * 345), 26, fill=(0, 0, 0, 0))
# arrow up (jump)
d.polygon([(C[0], C[1] - 150), (C[0] + 120, C[1] + 10), (C[0] + 45, C[1] + 10), (C[0] + 45, C[1] + 130), (C[0] - 45, C[1] + 130), (C[0] - 45, C[1] + 10), (C[0] - 120, C[1] + 10)], fill=(255, 255, 255, 235))
jump = done(shadow(im), "btn_jump")

# ── attack: red sewing button with a pencil across it ──
im = canvas(); d = ImageDraw.Draw(im)
circle(d, C, 380, fill=(170, 20, 30, 255)); circle(d, C, 350, fill=(217, 38, 43, 255)); circle(d, C, 250, fill=(195, 28, 36, 255))
im = glow(im, (C[0] - 130, C[1] - 140), 150, (255, 170, 170, 110)); d = ImageDraw.Draw(im)
holes(d, C, 120)
pen = Image.new("RGBA", (S, S), (0, 0, 0, 0)); pd = ImageDraw.Draw(pen)
L0, L1, W = C[0] - 330, C[0] + 330, 70
pd.rectangle([L0 + 90, C[1] - W, L1 - 120, C[1] + W], fill=(255, 196, 40, 255))                          # yellow body
pd.line([L0 + 90, C[1] - 22, L1 - 120, C[1] - 22], fill=(230, 160, 20, 255), width=14)
pd.line([L0 + 90, C[1] + 25, L1 - 120, C[1] + 25], fill=(240, 175, 25, 255), width=14)
pd.rectangle([L0, C[1] - W, L0 + 90, C[1] + W], fill=(250, 140, 160, 255))                               # eraser
pd.rectangle([L0 + 70, C[1] - W - 6, L0 + 110, C[1] + W + 6], fill=(200, 200, 205, 255))                  # ferrule
pd.polygon([(L1 - 120, C[1] - W), (L1, C[1]), (L1 - 120, C[1] + W)], fill=(240, 210, 160, 255))           # wood tip
pd.polygon([(L1 - 45, C[1] - 26), (L1, C[1]), (L1 - 45, C[1] + 26)], fill=(40, 40, 50, 255))
for x in (L0 + 200, L0 + 260):                                                                            # bite marks
    circle(pd, (x, C[1] - W), 18, fill=(0, 0, 0, 0))
pen = pen.rotate(35, resample=Image.BICUBIC, center=C)
pen = shadow(pen, off=(10, 14), blur=12, alpha=120)
im = Image.alpha_composite(im, pen)
attack = done(shadow(im), "btn_attack")

# ── shield: red bottle cap, crimped edge, white star ──
im = canvas(); d = ImageDraw.Draw(im)
pts = []
for i in range(84):
    a = i / 84 * math.tau; r = 390 if i % 2 == 0 else 355
    pts.append((C[0] + math.cos(a) * r, C[1] + math.sin(a) * r))
d.polygon(pts, fill=(180, 18, 26, 255))
circle(d, C, 330, fill=(226, 36, 40, 255)); circle(d, C, 300, fill=(205, 28, 34, 255))
im = glow(im, (C[0] - 120, C[1] - 130), 160, (255, 180, 180, 100)); d = ImageDraw.Draw(im)
star = []
for i in range(10):
    a = -math.pi / 2 + i * math.pi / 5; r = 200 if i % 2 == 0 else 85
    star.append((C[0] + math.cos(a) * r, C[1] + 15 + math.sin(a) * r))
d.polygon(star, fill=(255, 250, 240, 255))
shield = done(shadow(im), "btn_shield")
# dodge (before the shield is earned): the same cap, a white swoosh arrow instead of the star
im = canvas(); d = ImageDraw.Draw(im)
d.polygon(pts, fill=(180, 18, 26, 255))
circle(d, C, 330, fill=(226, 36, 40, 255)); circle(d, C, 300, fill=(205, 28, 34, 255))
im = glow(im, (C[0] - 120, C[1] - 130), 160, (255, 180, 180, 100)); d = ImageDraw.Draw(im)
d.arc([C[0] - 170, C[1] - 150, C[0] + 170, C[1] + 190], 160, 380, fill=(255, 250, 240, 255), width=60)
ax, ay = C[0] + math.cos(math.radians(20)) * 170, C[1] + 20 + math.sin(math.radians(20)) * 170
d.polygon([(ax - 90, ay - 10), (ax + 80, ay - 30), (ax + 10, ay + 120)], fill=(255, 250, 240, 255))
for k in range(3): d.line([C[0] - 250 + k * 40, C[1] + 150 + k * 30, C[0] - 160 + k * 40, C[1] + 150 + k * 30], fill=(255, 220, 220, 200), width=18)
dodge = done(shadow(im), "btn_dodge")

# ── transform: ruled paper with an origami crane ──
im = canvas()
pap = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(pap)
d.rectangle([C[0] - 330, C[1] - 330, C[0] + 330, C[1] + 330], fill=(250, 246, 234, 255))
for y in range(C[1] - 250, C[1] + 330, 75): d.line([C[0] - 330, y, C[0] + 330, y], fill=(120, 160, 230, 255), width=7)
d.line([C[0] - 230, C[1] - 330, C[0] - 230, C[1] + 330], fill=(230, 90, 90, 255), width=8)
X, Y = C[0], C[1] + 60
d.polygon([(X - 40, Y - 230), (X + 30, Y + 10), (X - 90, Y + 20)], fill=(205, 52, 58, 255))               # back wing
d.polygon([(X - 120, Y + 30), (X + 10, Y - 40), (X + 120, Y + 30), (X, Y + 110)], fill=(232, 72, 72, 255))  # body
d.polygon([(X + 10, Y - 40), (X + 60, Y - 280), (X + 110, Y + 10)], fill=(245, 96, 92, 255))               # front wing
d.polygon([(X - 110, Y + 30), (X - 250, Y - 140), (X - 215, Y - 150), (X - 70, Y + 20)], fill=(232, 72, 72, 255))  # neck
d.polygon([(X - 250, Y - 140), (X - 300, Y - 110), (X - 215, Y - 150)], fill=(200, 50, 55, 255))          # beak
d.polygon([(X + 110, Y + 30), (X + 270, Y - 90), (X + 240, Y - 70), (X + 80, Y + 50)], fill=(232, 72, 72, 255))   # tail
d.line([(X + 10, Y - 40), (X, Y + 110)], fill=(170, 40, 40, 255), width=8)
pap = grain(pap, 8, 2).rotate(-6, resample=Image.BICUBIC, center=C)
im = Image.alpha_composite(im, pap)
transform = done(shadow(im), "btn_transform")

# ── interact: yellow sticky note with a folded corner and a hand ──
im = canvas(); d = ImageDraw.Draw(im)
d.polygon([(C[0] - 320, C[1] - 320), (C[0] + 320, C[1] - 320), (C[0] + 320, C[1] + 170), (C[0] + 170, C[1] + 320), (C[0] - 320, C[1] + 320)], fill=(255, 217, 59, 255))
d.polygon([(C[0] + 320, C[1] + 170), (C[0] + 170, C[1] + 170), (C[0] + 170, C[1] + 320)], fill=(225, 180, 30, 255))
d.rectangle([C[0] - 320, C[1] - 320, C[0] + 320, C[1] - 260], fill=(245, 200, 40, 255))                  # glue strip
# speech dots "…" = talk / use
for k in (-1, 0, 1): circle(d, (C[0] + k * 130, C[1] + 20), 52, fill=(31, 79, 184, 255))
im = grain(im, 8, 3)
interact = done(shadow(im), "btn_interact")

# ── joystick: paper disc + sewing-button knob ──
im = canvas(); d = ImageDraw.Draw(im)
circle(d, C, 400, fill=(246, 240, 226, 235)); circle(d, C, 400, outline=(190, 175, 150, 255), width=10)
for a in range(4):   # faint pencil arrows
    ang = a * math.pi / 2; tip = (C[0] + math.cos(ang) * 340, C[1] + math.sin(ang) * 340)
    l = (C[0] + math.cos(ang + 0.18) * 270, C[1] + math.sin(ang + 0.18) * 270); r_ = (C[0] + math.cos(ang - 0.18) * 270, C[1] + math.sin(ang - 0.18) * 270)
    d.polygon([tip, l, r_], fill=(120, 120, 135, 160))
for k in range(5): circle(d, C, 120 + k * 50, outline=(215, 205, 185, 120), width=4)
joy = done(grain(im, 6, 4), "joy_base")
im = canvas(); d = ImageDraw.Draw(im)
circle(d, C, 300, fill=(20, 120, 115, 255)); circle(d, C, 275, fill=(43, 179, 166, 255)); circle(d, C, 190, fill=(33, 160, 150, 255))
im = glow(im, (C[0] - 100, C[1] - 100), 120, (190, 255, 245, 110)); d = ImageDraw.Draw(im)
holes(d, C, 95, (15, 70, 65, 255))
d.line([C[0] - 67, C[1] - 67, C[0] + 67, C[1] + 67], fill=(250, 240, 220, 255), width=22)                  # X thread like the hero's eye
d.line([C[0] + 67, C[1] - 67, C[0] - 67, C[1] + 67], fill=(250, 240, 220, 255), width=22)
knob = done(shadow(im, blur=16), "joy_knob")

# preview board
font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Lalezar-Regular.ttf"), 26)
tiles = [("قفز — غطاء قلم أزرق", jump), ("هجوم — زر خياطة وقلم", attack), ("درع — غطاء قارورة بنجمة", shield), ("مراوغة — قبل الدرع", dodge),
         ("تحوّل — ورقة مسطرة وكركي", transform), ("تفاعل — ورقة لاصقة", interact), ("العصا — قرص ورق", joy), ("مقبض العصا — زر خياطة", knob)]
board = Image.new("RGB", (len(tiles) * 280 + 20, 340), (40, 30, 52)); bd = ImageDraw.Draw(board)
for i, (lab, t) in enumerate(tiles):
    x = 20 + i * 280
    board.paste(t, (x + 2, 60), t)
    bd.text((x + 260, 18), lab, font=font, fill=(255, 240, 220), anchor="ra", direction="rtl", language="ar")
board.save(os.path.join(ROOT, "docs", "art", "ui_buttons.png")); print("UI BUTTONS OK")

# ── logo: «صُغير» in blue ink, its dots replaced by sewing buttons (addendum 1 (ج)) ──
# render the dotted word and a dotless twin (ع for غ, ٮ for ي); their difference is exactly the dots
from PIL import ImageChops
LF = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "ArefRuqaa-Regular.ttf"), 520)
def word(t):
    im = Image.new("L", (1500, 1000), 0); ImageDraw.Draw(im).text((750, 520), t, font=LF, fill=255, anchor="mm", direction="rtl", language="ar")
    return im
dotted, dotless = word("صغير"), word("صعٮر")
dots = ImageChops.subtract(dotted, dotless).point(lambda v: 255 if v > 128 else 0)
# connected blobs of the dot mask → centres
px = dots.load(); seen = set(); blobs = []
for y in range(0, 1000, 3):
    for x in range(0, 1500, 3):
        if px[x, y] and (x, y) not in seen:
            st = [(x, y)]; pts = []
            while st:
                a, b = st.pop()
                if (a, b) in seen or not (0 <= a < 1500 and 0 <= b < 1000) or not px[a, b]: continue
                seen.add((a, b)); pts.append((a, b))
                st += [(a + 3, b), (a - 3, b), (a, b + 3), (a, b - 3)]
            if len(pts) > 30:
                xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
                cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
                if max(xs) - min(xs) > 1.5 * (max(ys) - min(ys)):   # Ruqaa joins the two dots of ي into a dash → two buttons
                    blobs += [(cx - 52, cy, 2), (cx + 52, cy, 2)]
                else: blobs.append((cx, cy, 1))
print("logo dots:", [(round(x), round(y)) for x, y, n in blobs])
ink = Image.new("RGBA", (1500, 1000), (0, 0, 0, 0))
body = dotless.filter(ImageFilter.MaxFilter(3))
outline = body.filter(ImageFilter.MaxFilter(29))
ink.paste((255, 250, 236, 255), (0, 0), outline)                        # paper-white outline
ink.paste((28, 64, 170, 255), (0, 0), body)                             # blue ink
gl = Image.new("RGBA", ink.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).text((742, 508), "صعٮر", font=LF, fill=(80, 130, 240, 255), anchor="mm", direction="rtl", language="ar")
gl.putalpha(ImageChops.multiply(gl.split()[3], body.filter(ImageFilter.MinFilter(9))))
ink = Image.alpha_composite(ink, gl)                                    # wet-ink sheen
d = ImageDraw.Draw(ink)
cols = [((217, 38, 43), (170, 20, 30)), ((43, 179, 166), (20, 120, 115)), ((255, 196, 40), (200, 140, 10))]
for i, (x, y, n) in enumerate(sorted(blobs)):
    r = 40 if n == 2 else 46; c, e = cols[i % 3]
    circle(d, (x, y), r + 12, fill=(255, 250, 236, 255)); circle(d, (x, y), r, fill=e + (255,)); circle(d, (x, y), r - 8, fill=c + (255,))
    holes(d, (x, y), r * 0.38, (40, 20, 25, 255))
# damma over the ص, in red pencil
wb = body.getbbox(); right = body.crop((wb[2] - (wb[2] - wb[0]) // 4, 0, wb[2], 1000)).getbbox()
mx, my = wb[2] - (wb[2] - wb[0]) * 0.16, right[1] - 70           # just above the bowl of the ص
d.arc([mx - 32, my - 32, mx + 32, my + 32], 160, 470, fill=(217, 38, 43, 255), width=20)
d.line([mx + 22, my + 20, mx - 10, my + 80], fill=(217, 38, 43, 255), width=20)
bb = ink.getbbox(); ink = ink.crop((bb[0] - 20, bb[1] - 20, bb[2] + 20, bb[3] + 20))
ink = shadow(ink, off=(0, 14), blur=14, alpha=120)
ink.save(os.path.join(OUT, "logo.png")); print("LOGO OK", ink.size)
