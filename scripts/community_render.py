"""
Kay9ad posts dyal community (1080x1350) men content/bank.json -> community/<id>/ (01.jpg.. + post.json).

Formats:
  list         cover + 5 items + ending (relatable lists, humor)
  single       title + lines + footer (this-or-that, fill-in-the-blank, rate your pet)
  poll         question + 2-4 numbered options ("comment 1, 2 or 3")
  quiz         question, options A/B/C, "swipe for the answer", answer + fun fact
  gift_pick    "pick a box 1-2-3" + one reveal slide per box
  name_game    "your pet's ___ name": first letter -> word, birth month -> word
  odd_one_out  grid of paws with one different icon + answer slide

Usage:
  python scripts/community_render.py --ensure 3     # kay9ad posts men bank 7ta ykounou 3 jahzin f community/
  python scripts/community_render.py --only quiz-cat-sleep   # kay9ad wa7ed (test)
Bank items li deja tposṭaw (f .history.json / community_done/) ma kayt3awdouch.
"""
import json
import math
import random
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "content" / "bank.json"
COMMUNITY, DONE = ROOT / "community", ROOT / "community_done"
HISTORY = ROOT / ".history.json"
FONTS = ROOT / "assets" / "fonts"
W, H = 1080, 1350
INK, SOFT, GOLD, WHITE = (43, 36, 25), (110, 98, 80), (214, 152, 30), (255, 255, 255)
BG = {"cream": (248, 241, 229), "pink": (249, 222, 226), "sage": (221, 232, 216), "sky": (220, 233, 244),
      "butter": (252, 238, 200)}
PALETTES = [["cream", "pink", "sage"], ["sky", "cream", "pink"], ["sage", "cream", "butter"],
            ["pink", "cream", "butter"], ["butter", "cream", "sky"]]


def serif(s):
    return ImageFont.truetype(str(FONTS / "DMSerifDisplay-Regular.ttf"), s)


def sans(s, w=500):
    f = ImageFont.truetype(str(FONTS / "Fredoka.ttf"), s)
    try:
        f.set_variation_by_axes([w, 100])
    except Exception:
        pass
    return f


def paw(d, cx, cy, s, fill, angle=0):
    a = math.radians(angle)

    def rot(dx, dy):
        return cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)

    px, py = rot(0, 0.12 * s)
    d.ellipse([px - s * 0.46, py - s * 0.36, px + s * 0.46, py + s * 0.36], fill=fill)
    for dx, dy, r in ((-0.50, -0.42, 0.17), (-0.18, -0.66, 0.18), (0.18, -0.66, 0.18), (0.50, -0.42, 0.17)):
        x, y = rot(dx * s, dy * s)
        d.ellipse([x - r * s, y - r * s * 1.2, x + r * s, y + r * s * 1.2], fill=fill)


def heart(d, cx, cy, s, fill):
    pts = []
    for t in range(0, 360, 4):
        tt = math.radians(t)
        x = 16 * math.sin(tt) ** 3
        y = -(13 * math.cos(tt) - 5 * math.cos(2 * tt) - 2 * math.cos(3 * tt) - math.cos(4 * tt))
        pts.append((cx + x * s / 32, cy + y * s / 32))
    d.polygon(pts, fill=fill)


def wrap(d, text, font, width):
    out = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=font) <= width:
                cur = t
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


def block(d, text, font, y, color, width=880, gap=1.18):
    for ln in wrap(d, text, font, width):
        d.text(((W - d.textlength(ln, font=font)) / 2, y), ln, font=font, fill=color)
        y += font.size * gap
    return y


def measure(d, text, font, width, gap=1.18):
    return len(wrap(d, text, font, width)) * font.size * gap


def frame(bg, idx=None, total=None):
    im = Image.new("RGB", (W, H), BG[bg])
    d = ImageDraw.Draw(im)
    tone = tuple(max(0, c - 18) for c in BG[bg])
    for x, y, a in ((90, 1180, -20), (190, 1100, -10), (930, 170, 160), (1010, 90, 170)):
        paw(d, x, y, 46, tone, a)
    h = "@lidpetstore"
    d.text((W / 2 - d.textlength(h, font=sans(30, 600)) / 2, H - 80), h, font=sans(30, 600), fill=SOFT)
    if idx and total:
        t = f"{idx}/{total}"
        d.text((W - 80 - d.textlength(t, font=sans(30, 600)), 60), t, font=sans(30, 600), fill=SOFT)
    return im, d


def swipe(d, y):
    s = "swipe"
    sw = d.textlength(s, font=sans(40, 600))
    x0 = W / 2 - (sw + 70) / 2
    d.text((x0, y), s, font=sans(40, 600), fill=SOFT)
    ax, ay = x0 + sw + 20, y + 26
    d.line([(ax, ay), (ax + 45, ay)], fill=SOFT, width=6)
    d.polygon([(ax + 50, ay), (ax + 32, ay - 13), (ax + 32, ay + 13)], fill=SOFT)


def cover(title, kicker, bg, show_swipe=True):
    im, d = frame(bg)
    th = measure(d, title, serif(104), 900, 1.12)
    y0 = max(260, (H - (th + 400)) / 2)
    d.text((W / 2 - d.textlength(kicker.upper(), font=sans(40, 600)) / 2, y0), kicker.upper(), font=sans(40, 600), fill=GOLD)
    y = block(d, title, serif(104), y0 + 90, INK, width=900, gap=1.12)
    paw(d, W / 2, y + 110, 90, GOLD)
    if show_swipe:
        swipe(d, y + 220)
    return im


def numbered(n, total, badge, text, sub, bg):
    im, d = frame(bg, n, total)
    d.ellipse([W / 2 - 70, 400, W / 2 + 70, 540], fill=GOLD)
    d.text((W / 2 - d.textlength(badge, font=sans(90, 700)) / 2, 412), badge, font=sans(90, 700), fill=WHITE)
    y = block(d, text, serif(84), 620, INK, width=880, gap=1.15)
    if sub:
        block(d, sub, sans(46), y + 40, SOFT, width=820, gap=1.3)
    return im


def ending(text, sub, bg, n=None, total=None):
    im, d = frame(bg, n, total)
    paw(d, W / 2, 460, 110, GOLD)
    y = block(d, text, serif(92), 600, INK, width=900, gap=1.12)
    block(d, sub, sans(44, 600), y + 50, SOFT, width=860, gap=1.3)
    return im


def single_card(title, lines, bg, footer=None):
    im, d = frame(bg)
    total_h = measure(d, title, serif(104), 920, 1.1) + 70 + sum(measure(d, ln or " ", sans(56), 900, 1.3) + 40 for ln in lines)
    y = max(220, (H - total_h - 160) / 2)
    y = block(d, title, serif(104), y, INK, width=920, gap=1.1) + 70
    for ln in lines:
        y = block(d, ln, sans(56, 500), y, INK, width=900, gap=1.3) + 40
    if footer:
        block(d, footer, sans(48, 600), y + 40, GOLD, width=880)
    return im


def option_rows(d, opts, y, labels):
    for lab, text in zip(labels, opts):
        d.rounded_rectangle([140, y, W - 140, y + 130], radius=36, fill=WHITE)
        d.ellipse([170, y + 25, 250, y + 105], fill=GOLD)
        d.text((210 - d.textlength(lab, font=sans(52, 700)) / 2, y + 30), lab, font=sans(52, 700), fill=WHITE)
        f = sans(50, 500)
        lines = wrap(d, text, f, W - 140 - 290)
        ty = y + 65 - len(lines) * 30
        for ln in lines:
            d.text((280, ty), ln, font=f, fill=INK)
            ty += 60
        y += 160
    return y


# ---------------- formats ----------------

def r_list(it, pal):
    items = it["items"]
    total = len(items) + 2
    imgs = [cover(it["title"], it.get("kicker", "pet parents"), pal[0])]
    for i, (t, s) in enumerate(items, 1):
        imgs.append(numbered(i + 1, total, str(i), t, s, pal[i % len(pal)]))
    imgs.append(ending(it["end_title"], it["end_sub"], pal[0], total, total))
    return imgs


def r_single(it, pal):
    return [single_card(it["title"], it["lines"], pal[0], it.get("footer"))]


def r_poll(it, pal):
    im, d = frame(pal[0])
    d.text((W / 2 - d.textlength("POLL", font=sans(40, 600)) / 2, 170), "POLL", font=sans(40, 600), fill=GOLD)
    y = block(d, it["question"], serif(84), 240, INK, width=900, gap=1.1) + 40
    y = option_rows(d, it["options"], y, [str(i) for i in range(1, len(it["options"]) + 1)])
    block(d, it.get("footer", "Vote in the comments"), sans(46, 600), y + 30, GOLD)
    return [im]


def r_quiz(it, pal):
    labels = ["A", "B", "C", "D"][:len(it["options"])]
    im1, d = frame(pal[0], 1, 3)
    d.text((W / 2 - d.textlength("PET QUIZ", font=sans(44, 600)) / 2, 170), "PET QUIZ", font=sans(44, 600), fill=GOLD)
    y = block(d, it["question"], serif(84), 240, INK, width=900, gap=1.12) + 40
    y = option_rows(d, it["options"], y, labels)
    block(d, "Comment your answer, then swipe", sans(44, 600), y + 30, SOFT)
    im2, d2 = frame(pal[1], 2, 3)
    paw(d2, W / 2, 480, 120, GOLD)
    y2 = block(d2, "Locked in your answer?", serif(92), 620, INK)
    y2 = block(d2, "The answer is on the next slide", sans(48), y2 + 30, SOFT)
    swipe(d2, y2 + 50)
    im3, d3 = frame(pal[2], 3, 3)
    ans = labels[it["answer"]] + ": " + it["options"][it["answer"]]
    d3.text((W / 2 - d3.textlength("ANSWER", font=sans(44, 600)) / 2, 300), "ANSWER", font=sans(44, 600), fill=GOLD)
    y = block(d3, ans, serif(96), 380, INK, width=900, gap=1.12) + 50
    block(d3, it["fact"], sans(48), y, SOFT, width=860, gap=1.35)
    return [im1, im2, im3]


def r_gift_pick(it, pal):
    total = 1 + len(it["reveals"])
    im, d = frame(pal[0], 1, total)
    y = block(d, it["title"], serif(96), 230, INK, width=900, gap=1.1) + 60
    n = len(it["reveals"])
    bw = 250
    gap = (W - n * bw) / (n + 1)
    for i in range(n):
        x = gap + i * (bw + gap)
        d.rounded_rectangle([x, y + 60, x + bw, y + 60 + bw], radius=24, fill=GOLD)
        d.rectangle([x + bw / 2 - 16, y + 60, x + bw / 2 + 16, y + 60 + bw], fill=WHITE)
        d.rectangle([x, y + 60 + bw / 2 - 16, x + bw, y + 60 + bw / 2 + 16], fill=WHITE)
        heart(d, x + bw / 2, y + 40, 90, (210, 80, 90))
        lab = str(i + 1)
        d.text((x + bw / 2 - d.textlength(lab, font=sans(80, 700)) / 2, y + 340), lab, font=sans(80, 700), fill=INK)
    block(d, it.get("footer", "Pick 1, 2 or 3 in the comments, then swipe"), sans(46, 600), y + 480, SOFT)
    imgs = [im]
    for i, rv in enumerate(it["reveals"], 1):
        imgs.append(numbered(i + 1, total, str(i), rv, "", pal[i % len(pal)]))
    return imgs


def r_name_game(it, pal):
    """Slide 1: rules. Slide 2: letters A-Z. Slide 3: months."""
    total = 3
    im1, d1 = frame(pal[0], 1, total)
    y = block(d1, it["title"], serif(100), 330, INK, width=900, gap=1.1) + 60
    for ln in ("1  First letter of your pet's name", "2  Month your pet was born (or adopted)"):
        y = block(d1, ln, sans(52, 500), y, INK) + 30
    block(d1, it.get("footer", "Comment your pet's new name!"), sans(48, 600), y + 50, GOLD)
    swipe(d1, y + 160)

    def table(rows, bg, n, head):
        im, d = frame(bg, n, total)
        d.text((W / 2 - d.textlength(head, font=sans(44, 600)) / 2, 120), head, font=sans(44, 600), fill=GOLD)
        cols = 2
        per = math.ceil(len(rows) / cols)
        f = sans(40, 500) if len(rows) > 14 else sans(44, 500)
        lh = 66 if len(rows) > 14 else 110
        for i, (k, v) in enumerate(rows):
            c, r = i // per, i % per
            x, yy = 100 + c * 470, 200 + r * lh
            d.text((x, yy), k, font=sans(f.size, 700), fill=GOLD)
            d.text((x + (70 if len(k) <= 2 else 120), yy), v, font=f, fill=INK)
        return im

    letters = list(zip([chr(65 + i) for i in range(26)], it["letters"]))
    im2 = table(letters, pal[1], 2, "FIRST LETTER OF THEIR NAME")
    months = list(zip(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], it["months"]))
    im3 = table(months, pal[2], 3, "MONTH THEY WERE BORN")
    return [im1, im2, im3]


def r_odd_one_out(it, pal):
    rnd = random.Random(it["id"])
    rows, cols = 6, 6
    odd = (rnd.randrange(rows), rnd.randrange(cols))
    im1, d1 = frame(pal[0], 1, 2)
    ty = block(d1, it["title"], serif(80), 130, INK, width=920)
    x0, y0, cw, ch = 165, ty + 90, 150, 135
    for r in range(rows):
        for c in range(cols):
            cx, cy = x0 + c * cw, y0 + r * ch
            ang = rnd.uniform(-25, 25)
            if (r, c) == odd:
                heart(d1, cx, cy, 62, GOLD)
            else:
                paw(d1, cx, cy, 62, GOLD, ang)
    block(d1, "Comment the row and column, then swipe", sans(44, 600), 1170, SOFT)
    im2, d2 = frame(pal[1], 2, 2)
    block(d2, "Found it?", serif(96), 300, INK)
    block(d2, f"Row {odd[0] + 1}, column {odd[1] + 1}: the heart.", sans(56, 600), 450, GOLD)
    # mini grid with the answer circled
    sx, sy, sw, sh = 330, 600, 80, 70
    for r in range(rows):
        for c in range(cols):
            cx, cy = sx + c * sw, sy + r * sh
            if (r, c) == odd:
                heart(d2, cx, cy, 40, GOLD)
                d2.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], outline=INK, width=6)
            else:
                paw(d2, cx, cy, 36, (200, 185, 160))
    return [im1, im2]


RENDER = {"list": r_list, "single": r_single, "poll": r_poll, "quiz": r_quiz, "gift_pick": r_gift_pick,
          "name_game": r_name_game, "odd_one_out": r_odd_one_out}


def used_ids():
    ids = set()
    if HISTORY.exists():
        ids |= {h["id"] for h in json.loads(HISTORY.read_text(encoding="utf-8"))}
    for d in (COMMUNITY, DONE):
        if d.exists():
            ids |= {p.name for p in d.iterdir() if p.is_dir()}
    return ids


def render(it, idx):
    pal = PALETTES[idx % len(PALETTES)]
    imgs = RENDER[it["format"]](it, pal)
    out = COMMUNITY / it["id"]
    out.mkdir(parents=True, exist_ok=True)
    for i, im in enumerate(imgs, 1):
        im.save(out / f"{i:02}.jpg", quality=90)
    cfg = {"type": "community", "format": it["format"], "title": it.get("title") or it.get("question"),
           "priority": it.get("priority", 0), "caption": it["caption"], "tiktok_caption": it["tiktok_caption"],
           "from_bank": True}
    if it.get("not_before"):
        cfg["not_before"] = it["not_before"]
    (out / "post.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[render] {it['id']} ({it['format']}, {len(imgs)} slides)")


def ready_count():
    today = time.strftime("%Y-%m-%d", time.gmtime())
    n = 0
    if COMMUNITY.exists():
        for p in COMMUNITY.iterdir():
            pj = p / "post.json"
            if p.is_dir() and pj.exists() and json.loads(pj.read_text(encoding="utf-8")).get("not_before", "") <= today:
                n += 1
    return n


def main(argv):
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    if "--only" in argv:
        wanted = argv[argv.index("--only") + 1]
        for i, it in enumerate(bank):
            if it["id"] == wanted:
                render(it, i)
        return
    target = int(argv[argv.index("--ensure") + 1]) if "--ensure" in argv else 3
    used = used_ids()
    for i, it in enumerate(bank):
        if ready_count() >= target:
            break
        if it["id"] in used:
            continue
        render(it, i)
    left = len([it for it in bank if it["id"] not in used_ids()])
    print(f"ready in queue: {ready_count()} | unused in bank: {left}")


if __name__ == "__main__":
    main(sys.argv[1:])
