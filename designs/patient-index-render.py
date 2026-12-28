import json, os, math, hashlib, sys
from PIL import Image, ImageDraw, ImageFont

REPO = sys.argv[1]
OUT = sys.argv[2]
FONTS = f"{REPO}/.agents/skills/canvas-design/canvas-fonts"
S = 2                                   # supersample factor
W, H = 2480, 3508                       # A4 @ 300 dpi
M = 210                                 # outer margin

PAPER = (230, 232, 228)
INK = (27, 36, 48)
COBALT = (39, 71, 184)
GRAPHITE = (118, 124, 130)
RULE = (196, 199, 196)
SOURCE_COLOR = {"emilkowalski/skill": INK, "anthropics/skills": GRAPHITE,
                "vercel-labs/agent-skills": COBALT, "vercel-labs/skills": COBALT}

def font(name, px):
    return ImageFont.truetype(f"{FONTS}/{name}", int(px * S))

lock = json.load(open(f"{REPO}/skills-lock.json"))["skills"]
skills = sorted(lock)
assert len(skills) == 31

def file_count(name):
    return sum(len(f) for _, _, f in os.walk(f"{REPO}/.agents/skills/{name}"))

img = Image.new("RGB", (W * S, H * S), PAPER)
d = ImageDraw.Draw(img)
s = lambda v: v * S

# grid: 6 x 6 = 36 cells, 5 deliberate rests
COLS, ROWS = 6, 6
top, grid_bottom = 300, 2780
cw = (W - 2 * M) / COLS
ch = (grid_bottom - top) / ROWS
rests = {(4, 1), (1, 2), (5, 3), (2, 4), (0, 5)}
cells = [(c, r) for r in range(ROWS) for c in range(COLS) if (c, r) not in rests]
assert len(cells) == len(skills)
CY = (ch - (2 * 112 + 80)) / 2 + 112   # centre specimen + labels in the cell

label_font = font("DMMono-Regular.ttf", 15)
index_font = font("DMMono-Regular.ttf", 15)
longest = max(skills, key=len)
assert d.textlength(longest, font=label_font) <= s(cw - 24), "label too wide"

R = 112  # specimen radius
for i, (name, (c, r)) in enumerate(zip(skills, cells), 1):
    cx = M + cw * (c + 0.5)
    cy = top + ch * r + CY
    col = SOURCE_COLOR[lock[name]["source"]]
    h = int(hashlib.sha256(name.encode()).hexdigest(), 16)
    rot = (h % 3600) / 3600 * 2 * math.pi
    rings = min(1 + file_count(name) // 4, 5)
    for k in range(rings):                       # concentric rings, inner first
        rr = R * (0.22 + 0.085 * k)
        d.ellipse([s(cx - rr), s(cy - rr), s(cx + rr), s(cy + rr)], outline=col, width=s(1))
    ticks = len(name) * 3
    inner = R * (0.22 + 0.085 * (rings - 1))
    for t in range(ticks):                       # radial strokes, length from the letters
        a = rot + 2 * math.pi * t / ticks
        ch_ = name[t % len(name)]
        L = 0.35 + 0.65 * ((ord(ch_) * 37 + t * 11) % 97) / 96
        r0, r1 = inner + 6, inner + 6 + (R - inner - 6) * L
        w = 2 if ch_ == "-" else 1
        d.line([s(cx + r0 * math.cos(a)), s(cy + r0 * math.sin(a)),
                s(cx + r1 * math.cos(a)), s(cy + r1 * math.sin(a))], fill=col, width=s(w))
    d.ellipse([s(cx - 3), s(cy - 3), s(cx + 3), s(cy + 3)], fill=col)
    # label: index above name, centred under the specimen
    idx = f"{i:02d}"
    ly = cy + R + 26
    d.text((s(cx), s(ly)), idx, font=index_font, fill=col, anchor="mt")
    d.text((s(cx), s(ly + 26)), name, font=label_font, fill=GRAPHITE, anchor="mt")

# rests: a single hairline cross marks each empty cell
for c, r in rests:
    cx, cy = M + cw * (c + 0.5), top + ch * r + CY
    for dx, dy in ((10, 0), (0, 10)):
        d.line([s(cx - dx), s(cy - dy), s(cx + dx), s(cy + dy)], fill=RULE, width=s(1))

# header rule and plate marks
small = font("DMMono-Regular.ttf", 17)
d.line([s(M), s(215), s(W - M), s(215)], fill=RULE, width=s(1))
d.text((s(M), s(190)), "Plate I", font=small, fill=INK, anchor="ls")
d.text((s(W - M), s(190)), "Catalogue of acquired skills, 2026", font=small, fill=GRAPHITE, anchor="rs")

# title, fitted to the measure
title = "Thirty-one ways of paying attention"
size = 150
while True:
    tf = font("InstrumentSerif-Italic.ttf", size)
    if d.textlength(title, font=tf) <= s(W - 2 * M) or size < 60:
        break
    size -= 2
d.line([s(M), s(2905), s(W - M), s(2905)], fill=RULE, width=s(1))
d.text((s(M), s(3150)), title, font=tf, fill=INK, anchor="ls")

# legend
count = lambda *srcs: sum(v["source"] in srcs for v in lock.values())
leg = [("emilkowalski/skill", INK, count("emilkowalski/skill")),
       ("anthropics/skills", GRAPHITE, count("anthropics/skills")),
       ("vercel-labs", COBALT, count("vercel-labs/agent-skills", "vercel-labs/skills"))]
assert sum(n for *_, n in leg) == len(skills)
x = M
for label, col, n in leg:
    d.ellipse([s(x), s(3268), s(x + 14), s(3282)], fill=col)
    txt = f"{label}  {n}"
    d.text((s(x + 28), s(3282)), txt, font=small, fill=GRAPHITE, anchor="ls")
    x += 28 + d.textlength(txt, font=small) / S + 70
assert x < W - M, "legend overflows"

final = img.resize((W, H), Image.LANCZOS)
final.save(OUT + ".png", dpi=(300, 300))
final.save(OUT + ".pdf", resolution=300)
print("title size", size, "ok")
