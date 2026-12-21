"""Draw the single 2026 HTPM 4.6 ranking sheet from the released data.

Run python -B -m analysis.render_ranking_4_6 [--check] on Windows with Pillow.
The illustration and typography are drawn locally. No source pictures, web
requests or changes to the prediction files are needed.
"""
import argparse
import csv
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin


OUTPUT = Path(__file__).resolve().parents[1] / "output"
SNAP = OUTPUT / "forecast_4_6/formal/fe90af4ab4824d5c"
PREV = OUTPUT / "forecast_4_5/formal/08b48174be1a9859"
PNG = OUTPUT / "model_cards/HTPM-4.6-ranking.png"
FONTS = Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts"
W, M = 1240, 52
R = W - M
OV, CH, RH, GATE = 1430, 106, 306, 163
TAIL, ROWS, TR, FOOT = 158, 82, 54, 570
H = OV + CH * 3 + RH * 30 + GATE + TAIL + ROWS * TR + FOOT
BG, INK, COPY = "#081d2a", "#0b2736", "#1a3543"
MUTED, PAPER = "#415e6e", "#fdfefd"
TEAL, AC, GOLD = "#006e68", "#61e6ce", "#ffcc69"
DIM, RULE = "#abc3cc", "#cee0e3"
METRICS = (("荣誉", "A"), ("整站", "E"), ("强敌", "O"), ("关键阶段", "K"),
           ("高峰", "P"), ("稳定", "C"), ("覆盖", "N"))
RATINGS = (("主赛", "year"), ("对前十", "top10"), ("淘汰赛", "playoff"), ("双 Major", "majors"))

# Both lines for each player have been independently typeset for this release.
# The stat strip underneath uses the measured Rating 3.0 and map count.
NOTES = {
    "ZywOo": ("全年六座 MVP，两届 Major 和决赛的 Rating 都是 1.44。",
              "他比 donk 多出 7.789 分，其中光荣誉就多了 4.92 分。"),
    "donk": ("打前五的 60 张图交出 1.27，略高于 ZywOo 的 1.26。",
             "EWC 是他的最高峰，决赛 21 图的 1.25 没能追上榜首。"),
    "m0NESY": ("拿下科隆 Major MVP，15 站的 Rating 全都达到 1.00。",
               "靠整站表现和对强队的发挥，弥补了与 KSCERATO 的高峰分差。"),
    "KSCERATO": ("香港升入精英档，本站 MVP 在模型里分量更重。",
                 "和 molodoy 同打 225 图，他在对前十和淘汰赛都更强。"),
    "molodoy": ("新加坡 Major MVP，双 Major 的 1.34 领先队友。",
                "但对前五 54 图只有 1.03，决赛 24 图也只有 1.06。"),
    "flameZ": ("五次 EVP 有三次排第一，鹿特丹的表现也接近 MVP。",
               "荣誉和高峰两项合计比 ropz 多 1.28 分，升至第六。"),
    "ropz": ("拿下鹿特丹 MVP，对前五和决赛都略强于 flameZ。",
             "但对强队多拿的 0.26 分，没能弥补荣誉和高峰的差距。"),
    "w0nderful": ("亚特兰大 MVP，新加坡第二 EVP，北京和 EPL 23 都是第一 EVP。",
                  "精英及以上赛事只有 1.07，淘汰赛却在 51 图打出 1.20。"),
    "sh1ro": ("波尔图第一 EVP。对前十的 1.14 略高于 w0nderful。",
              "决赛 21 图回落至 1.02，荣誉分也落后对手 1.48 分。"),
    "NiKo": ("科隆第二 EVP，加上 Bounty S1 MVP，升到第十。",
             "荣誉和高峰合计比 kyousuke 多 1.99 分，最终险胜。"),
    "kyousuke": ("科隆和 CAC 都是第一 EVP，决赛 10 图打出 1.32。",
                 "整站、强敌和关键阶段三项都领先 NiKo，仍差 0.282 分。"),
    "HeavyGod": ("两届 Major 都拿到 EVP，合计 33 图打出 1.25。",
                 "高峰分是他领先 b1t 的关键，淘汰赛则回落到 1.06。"),
    "b1t": ("新加坡第五 EVP。15 站中有 14 站的 Rating 达到 1.00。",
            "对前十打了 114 图，靠更广的赛事覆盖险胜 latto。"),
    "latto": ("两座 MVP 都来自中型赛，淘汰赛 27 图交出 1.30。",
              "决赛高达 1.61，但只有 7 图，模型降低了这项的影响。"),
    "makazze": ("拿到 EPL 23 MVP，15 站中有 14 站达到 1.00。",
                "对前五 62 图只有 0.99，精英及以上淘汰赛也只有 1.01。"),
    "Spinx": ("拿到 Bounty S2 MVP，全年出战 200 图。",
              "对前五仅 1.02。停用年度校正、更新统计后下滑五名。"),
    "Wicadia": ("两届 Major 合计 25 图打出 1.22，全年四次获评 EVP。",
                "淘汰赛碰到前十，31 图只有 1.01，高峰优势也缩小了。"),
    "xertioN": ("北京 MVP，17 站中有 16 站的 Rating 达到 1.00。",
                "精英及以上赛事的淘汰赛打了 30 图，只有 0.97。"),
    "YEKINDAR": ("布加勒斯特大师赛 MVP，科隆 Major 第六 EVP。",
                 "全年打了 225 图，对前五的 54 图只有 0.94。"),
    "xfl0ud": ("新加坡和 EWC 两次获评 EVP，对前五 35 图打出 1.15。",
               "主赛只打了 69 图，靠荣誉和对强队的表现挤进前二十。"),
    "dem0n": ("精英及以上淘汰赛，他和 xfl0ud 都打了 14 图。",
              "他以 1.19 领先对手的 1.06，但荣誉分和强敌分都落后。"),
    "try": ("EWC 第一 EVP，精英及以上淘汰赛 6 图打出 1.33。",
            "但在两届 Major 的 13 图里，Rating 只有 0.94。"),
    "tN1R": ("三次 EVP 中，里约的第二 EVP 顺位最高。",
             "精英及以上赛事 108 图只有 1.02，决赛 21 图是 1.00。"),
    "torzsi": ("上版第 20。三次 EVP 和 200 图的样本仍是优势。",
               "对前五 64 图仅 0.98，精英及以上淘汰赛 30 图仅 0.99。"),
    "Magnojez": ("Thunderpick 第一 EVP，广州第五 EVP，升了五名。",
                 "决赛 5 图打出 1.23，精英及以上淘汰赛只有 2 图。"),
    "dumau": ("双 Major 合计 21 图打出 1.17，但只在 CAC 拿到 EVP。",
              "精英及以上淘汰赛只有 6 图，没能延续双 Major 的表现。"),
    "910": ("克卢日和 CAC 两次获评 EVP，全年 127 图打出 1.12。",
            "对前十和淘汰赛的 Rating 都比全年低了约 0.10。"),
    "PR": ("布加勒斯特大师赛和北京两站获评 EVP。",
           "对前十 77 图交出 1.09，精英及以上淘汰赛则降至 0.96。"),
    "xelex": ("波尔图第二 EVP，另一次 EVP 来自北京。",
              "淘汰赛打了 50 图，精英及以上的 21 图只有 0.92。"),
    "phzy": ("两次 EVP 来自 EPL 23 和布加勒斯特，升至第 30。",
             "精英及以上淘汰赛只打了 3 图，领先 Staehr 0.154 分。"),
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def fmt(p):
    return f"{p['score']:.3f}"


def key(p):
    return p["rank"], p["name"], fmt(p)


def load_players():
    raw = (SNAP / "scores.json").read_bytes().replace(b"\r\n", b"\n")
    # The prose applies to this particular result, including its unrounded scores.
    check(hashlib.sha256(raw).hexdigest() ==
          "794b22b5a9b496d2e2d34e6e85132af1e2957d90abb14bd4a0d75fd187cf9a4a",
          "The reviewed 4.6 snapshot changed. Check the notes before publishing.")
    s = json.loads(raw)
    prev = json.loads((PREV / "scores.json").read_bytes())
    check((s["version"], s["state"], s["cutoff"]) == ("HTPM-4.6", "formal", "2026-12-21"),
          "Unexpected model release")
    check(prev["version"] == "HTPM-4.5" and prev["cutoff"] == "2026-12-17", "Bad baseline")
    check(len(s["scope"]) == 24 and s["audit"]["maps"]["year"] == 1643, "Unexpected sample")
    people = [p for p in s["players"] if p["eligible"]]
    old = {p["id"]: p for p in prev["players"]}
    check(len(s["players"]) == 303 and len(people) == 30 + ROWS * 2 == 194, "Bad roster")
    check(len({p["hltv_id"] for p in people}) == 194, "Duplicate ID")
    check([p["name"] for p in people[:30]] == list(NOTES), "Top 30 changed")
    with (SNAP / "comparison.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    check(len(people) == len(rows), "CSV row count")
    for i, (p, row) in enumerate(zip(people, rows), 1):
        check(key(p) == (i, row["选手"], f"{float(row['4.6得分']):.3f}")
              and int(row["4.6名次"]) == i, p["name"])
        check(i == 1 or people[i - 2]["score"] >= p["score"], "Sort order")
        total = sum(p["contributions"][code] for _, code in METRICS)
        check(abs(total - p["score"]) < 1e-8, "Unexpected scoring term")
        if i <= 30:
            before = old[p["id"]]["rank"]
            check(before == p["previous_rank"] == int(row["4.5名次"])
                  and before - i == p["rank_change"], "Rank change")
            for k in ("mvp", "evp"):
                check(p[k] == sum(a["kind"] == k.upper() for a in p["awards"]), k)
            for _, scope in RATINGS:
                stat = p["details"][scope]
                check(stat["maps"] > 0 and stat["rating"] > 0, scope)
    return people


@lru_cache(None)
def font(kind, size):
    files = {"b": "segoeuib.ttf", "bb": "seguibl.ttf", "sb": "seguisb.ttf",
             "i": "seguibli.ttf", "d": "bahnschrift.ttf", "n": "bahnschrift.ttf",
             "x": "impact.ttf"}
    f = ImageFont.truetype(str(FONTS / files.get(kind, "NotoSansSC-VF.ttf")), size)
    if kind.isdigit():
        f.set_variation_by_axes([int(kind)])
    if kind in ("d", "n"):
        f.set_variation_by_axes([690, 94] if kind == "d" else [540, 98])
    return f


def mix(a, b, t):
    t = max(0, min(t, 1))
    return tuple(round(int(a[i:i+2], 16) * (1-t) + int(b[i:i+2], 16) * t)
                 for i in (1, 3, 5))


def box(x, y, r, b, color):
    g.rectangle((round(x), round(y), round(r)-1, round(b)-1), color)


def line(x, y, r, b, color, width=1):
    g.line((round(x), round(y), round(r), round(b)), color, width)


def poly(points, color):
    g.polygon([(round(x), round(y)) for x, y in points], color)


def slash(x, y, w, h, color, sl=12):
    poly([(x+sl, y), (x+w, y), (x+w-sl, y+h), (x, y+h)], color)


def text(x, y, s, size, color=INK, kind="500", align="l", limit=None):
    f = font(kind, size)
    s = str(s)
    width = f.getlength(s)
    check(limit is None or width <= limit + 1, (s, width, limit))
    left = round(x - width * {"l": 0, "r": 1, "m": .5}[align])
    base_chars = "图中" if kind.isdigit() else "H0"
    b = f.getbbox(base_chars, anchor="ls")
    base = round(y - (b[1] + b[3]) / 2)
    rect = g.textbbox((left, base), s, font=f, anchor="ls")
    check(0 <= rect[0] and rect[2] <= W and 0 <= rect[1] and rect[3] <= H, (rect, s))
    # Exclude surrounding sidebearings when testing adjacent columns.
    while recent and recent[0][0][3] < rect[1] - 200:
        recent.pop(0)
    for r, other in recent:
        if min(rect[2], r[2]) - max(rect[0], r[0]) > 1:
            check(min(rect[3], r[3]) - max(rect[1], r[1]) <= 1, (s, rect, other, r))
    recent.append((rect, s))
    g.text((left, base), s, font=f, fill=color, anchor="ls")
    return left + width


def harbour():
    """Victoria Harbour at dusk for the newly upgraded Hong Kong event."""
    rng = random.Random(46291)
    stops = ((0, "#071b31"), (115, "#103a56"), (265, "#098c97"),
             (345, "#7fe4ca"), (359, "#ffe09f"), (360, "#0f6779"), (468, BG))
    for (lo, a), (hi, b) in zip(stops, stops[1:]):
        for y in range(lo, hi):
            line(0, y, W, y, mix(a, b, (y-lo)/(hi-lo)))
    for _ in range(125):
        x, y = rng.randrange(585, W), rng.randrange(67, 249)
        line(x, y, x+1, y, rng.choice(["#76c0bd", "#b3d8d9", "#54a3ac"]), 2)
    for r in (145, 159, 199):
        g.arc((937-r, 237-r, 937+r, 237+r), 192, 349, fill="#307686", width=1)
    for t in range(-124, 125):
        dx = round(math.sqrt(124**2 - t**2))
        if t < 21 or t % 9 > 1:
            line(937-dx, 237+t, 937+dx, 237+t, mix("#ffe399", "#ff8062", (t+124)/248))
    for _ in range(38):
        x, y = rng.randrange(605, W), rng.randrange(213, 339)
        line(x, y, x+rng.randrange(10, 94), y, rng.choice(["#99e1c9", "#ffdd8a"]))
    for offset, c in [(0, "#227781"), (34, "#105468")]:
        ridge = [(x, y+offset) for x, y in [(450, 225), (553, 191), (605, 226), (657, 212),
                 (739, 241), (778, 239), (826, 258), (892, 291), (966, 282), (1024, 245),
                 (1063, 246), (1128, 186), (1183, 211), (1239, 167)]]
        poly(ridge + [(W, 361), (450, 361)], c)
    for j, c in enumerate(("#237a82", "#174e63", "#092b43")):
        x = 495
        while x < W:
            w = rng.randrange(11, 36)
            y = 355 - rng.randrange(19, 99) + j * 11
            box(x, y, x+w, 362, c)
            if rng.random() < .55:
                box(x+3, y-7, x+w-2, y, c)
            for yy in range(y+4, 357, 6):
                if rng.random() < .59:
                    box(x+3, yy, x+w-4, yy+2, rng.choice(["#4a9da2", "#ffd182", "#25858f"]))
            x += w+2

    # Two International Finance Centre, Central Plaza and Bank of China Tower.
    for x, y, w in [(785, 106, 60), (1172, 202, 44), (681, 242, 34)]:
        for i in range(5):
            box(x+i*3, y+31-7*i, x+w-i*3, 362, "#09263b")
            line(x+i*3, y+31-7*i, x+i*3, 354, "#519299", 2)
            line(x+w-i*3, y+31-7*i, x+w-i*3, 354, "#296877", 2)
        for i in range(4):
            line(x+12+i*(w-24)/3, y-2, x+12+i*(w-24)/3, y+14, "#a9eccc", 2)
        for yy in range(y+18, 353, 6):
            for xx in range(x+7, x+w-7, 7):
                if rng.random() < .6:
                    box(xx, yy, xx+4, yy+2, rng.choice(["#56b0b1", "#ffda88", "#307488"]))
    for x, yy in ((1087, 204), (720, 241)):
        line(x+22, yy-64, x+22, yy+35, "#092b40", 3)
        poly([(x, yy+20), (x+22, yy-24), (x+44, yy+20), (x+44, 362), (x, 362)], "#08263c")
        line(x, yy+20, x+22, yy-24, "#a2eacf", 2)
        line(x, yy+20, x+44, yy+20, "#ffcd73", 3)
        for yy2 in range(yy+26, 355, 6):
            line(x+3, yy2, x+40, yy2, "#276d80", 2)
    poly([(957, 363), (957, 202), (1031, 133), (1031, 363)], "#0a273c")
    poly([(957, 202), (993, 169), (993, 363), (957, 363)], "#124960")
    for x in (1016, 1029):
        line(x, 94, x, 187, "#0a273c", 4)
        line(x-1, 97, x-1, 131, "#539699", 1)
    for y in range(202, 357, 5):
        line(960, y, 1029, y, "#175469")
    for y in (202, 276, 350):
        line(957, y, 1031, y-69, "#c7efd8", 3)
        line(957, y, 1031, y+70 if y < 350 else 362, "#79b8b2", 3)
    for x, y in [(957, 201), (993, 167), (1031, 133)]:
        line(x, y, x, 362, "#9bdfcf", 2)
    box(586, 357, W, 365, "#061e30")
    for _ in range(530):
        x, y = rng.randrange(525, W), rng.randrange(366, 461)
        c = rng.choice(["#40bcb8", "#79d0bb", "#ffdc92"] if x % 47 < 13 else
                       ["#287681", "#12546b", "#052338"])
        line(x, y, x+rng.randrange(5, 39), y, mix(c, BG, (y-366)/95), rng.choice([1, 2]))
    # A red-sailed junk in the foreground.
    for x, y, w in [(883, 289, 44), (936, 254, 64), (1005, 308, 34)]:
        line(x, y-12, x, 395, "#041e32", 4)
        for i in range(8):
            t = i/8
            y0 = y + t*(381-y)
            y1 = y + (i+.90)/8*(381-y)
            dx = (1-(t-.56)**2*1.7)*w
            poly([(x+3, y0), (x+dx, y0-13+10*t), (x+dx+1, y1-13+10*t),
                  (x+3, y1)], mix("#ff8955", "#bf3433", t))
        line(x, y, x+w*.46, y-10, "#ffcc88", 2)
    poly([(862, 385), (908, 391), (1010, 391), (1065, 379), (1039, 408),
          (891, 408)], "#041d2f")
    line(892, 397, 1035, 397, "#f4b476", 2)
    overlay = ImageDraw.Draw(img, "RGBA")
    for x in range(801):
        t = min(1, max(0, (800-x)/345))
        overlay.line((x, 0, x, 467), fill=(8, 29, 42, round(255*t*t*(3-2*t))))
    for y in range(88):
        overlay.line((0, y, W, y), fill=(8, 29, 42, round(245*(1-y/88))))


def header():
    harbour()
    for i in range(3):
        slash(54+i*17, 34, 21, 34, AC, 10)
    text(118, 51, "HTPM", 42, PAPER, "i")
    text(271, 51, "4.6", 42, AC, "d")
    line(363, 51, 948, 51, "#42616e", 2)
    text(R, 51, "2026.12.21", 36, PAPER, "d", "r")
    x = text(49, 152, "2026", 112, GOLD, "x")
    text(x+27, 152, "HLTV", 112, PAPER, "x")
    text(49, 268, "年度选手预测", 95, PAPER, "900", limit=605)
    text(M, 365, "按最新 TOP 20 评选导言更新", 40, AC, "730", limit=600)
    text(M, 427, "24 站赛事    /    1,643 张地图    /    194 人上榜", 31, "#d9ebed", "540")
    box(0, 468, W, 560, "#123b4d")
    for i, (x, left, right) in enumerate([(M, "香港站", "升入精英档"),
                                          (471, "NiKo", "升至第 10"),
                                          (838, "xfl0ud", "升至第 20")]):
        if i:
            line(x-44, 493, x-44, 535, "#477282", 2)
        end = text(x, 514, left, 39, GOLD if i == 2 else AC, "760" if not i else "bb")
        text(end+18, 514, right, 36, PAPER, "670")


def change(x, y, p, dark=False):
    n = p["rank_change"]
    if n == 0:
        line(x-25, y, x-5, y, "#89a8b2" if dark else "#708b95", 4)
        return
    fill = (AC if dark else TEAL) if n > 0 else ("#ffa284" if dark else "#af4330")
    sign = 1 if n > 0 else -1
    pos = x-16-font("d", 33).getlength(str(abs(n)))
    poly([(pos-10, y+sign*2), (pos+10, y+sign*2), (pos, y-sign*12)], fill)
    box(pos-3, y+(0 if n > 0 else -10), pos+3, y+(12 if n > 0 else 1), fill)
    text(x, y, abs(n), 33, fill, "d", "r")


def overview():
    box(0, 560, W, OV, BG)
    text(M, 630, "TOP 20", 62, AC, "x")
    text(265, 630, "排名速览", 46, PAPER, "760")
    text(R, 635, "升降对比 12 月 17 日的 4.5 正式榜", 30, DIM, "540", "r")
    line(620, 688, 620, OV-34, "#30515f", 2)
    for x in [M, 650]:
        for label, offset in (("排名", 0), ("选手", 85), ("得分", 439), ("升降", 538)):
            text(x+offset, 715, label, 28, DIM, "530", "r" if offset > 100 else "l")
    for i, p in enumerate(people[:20]):
        x, y = M+(i//10)*598, 777+(i%10)*65
        color = [GOLD, "#d6e5eb", "#ff9773"][i] if i < 3 else "#b4ccd5"
        if i in (3, 9, 19):
            color = GOLD if i == 19 else AC
            box(x-10, y-31, x+548, y+32, "#374036" if i == 19 else "#123e47")
        line(x, y+31, x+538, y+31, "#254452")
        box(x+85, y+28, x+85+round(349*p["score"]/100), y+31,
            color if i in (0, 3, 9, 19) else "#407788")
        text(x+27, y, f"{i+1:02d}", 38, color, "d", "m")
        text(x+85, y-1, p["name"], 40, PAPER, "b", limit=214)
        text(x+439, y, fmt(p), 40, color if i in (0, 3, 9, 19) else PAPER, "d", "r")
        change(x+538, y, p, True)


def gap(a, b):
    return f"{people[a-1]['score']-people[b-1]['score']:.3f}"


def chapter(y, j):
    box(0, y, W, y+CH, ["#0f4250", "#10384b", "#233551"][j])
    start = 10*j+1
    color = [AC, "#8ddff4", "#b7c7ff"][j]
    text(M, y+53, f"{start:02d} – {start+9}", 53, color, "d")
    text(264, y+53, ["前十名详解", "第十一至二十名", "第二十一至三十名"][j],
         41, PAPER, "760", limit=370)
    labels = [f"第 10、11 名仅差 {gap(10,11)} 分", f"第 12 至 15 名只差 {gap(12,15)} 分",
              "torzsi 从第 20 降至第 24"]
    text(R, y+53, labels[j], 33, "#e1f4ff", "540", "r", limit=476)
    for k in range(3):
        slash(654+13*k, y+40, 14, 26, color, 8)
    return y+CH


def details(y, i, p):
    j = i//10
    tone = [TEAL, "#10607b", "#404f89"][j]
    fill = ["#edf5f5", "#edf4f8", "#f2f4fb"][j] if i % 2 else PAPER
    if i in (3, 9, 19):
        fill = "#fff5dc"
    box(0, y, W, y+RH, fill)
    if i % 10:
        line(M, y, R, y, RULE)
    hi = i in (0, 3, 9, 19)
    slash(M-3, y+13, 91, 56, GOLD if hi else tone)
    text(95, y+41, f"{i+1:02d}", 44, INK if hi else PAPER, "d", "m")
    text(164, y+40, p["name"], 52, INK, "bb", limit=310)
    change(536, y+43, p)
    line(571, y+24, 571, y+60, RULE, 2)
    text(599, y+43, f"{p['details']['year']['maps']} 图", 32, MUTED, "570", limit=109)
    text(730, y+43, f"{p['mvp']} MVP", 32, MUTED, "570", limit=116)
    text(865, y+43, f"{p['evp']} EVP", 32, MUTED, "570", limit=116)
    text(R, y+42, fmt(p), 54, tone, "d", "r", limit=181)
    for li, s in enumerate(NOTES[p["name"]]):
        text(M, y+103+46*li, s, 38, COPY, "490", limit=R-M)
    # Four directly observed ratings, followed by seven model contributions.
    for idx, ((label, scope), off) in enumerate(zip(RATINGS, (0, 232, 538, 835))):
        d = p["details"][scope]
        x = M + off
        end = text(x, y+199, label, 29, MUTED, "550")
        end = text(end+13, y+199, f"{d['rating']:.2f}", 35, tone, "d")
        if idx:
            text(end+10, y+199, f"/ {d['maps']} 图", 26, MUTED, "500")
    top = y+225
    step = (R-M) / len(METRICS)
    box(M, top, R, top+68, mix(fill, tone, .061))
    for a, (label, code) in enumerate(METRICS):
        left = M + a*step
        center = left + step/2
        if a:
            line(left, top+9, left, top+59, mix(fill, tone, .22))
        text(center, top+17, label, 25, MUTED, "590", "m", limit=135)
        text(center, top+49, f"{p['contributions'][code]:.2f}", 32, INK, "d", "m")
    printed.append(key(p))
    return y+RH


def edge(y):
    box(0, y, W, y+GATE, "#ffcf76")
    text(M, y+46, "TOP 20 入围线", 42, INK, "850")
    text(R, y+46, f"xfl0ud  {fmt(people[19])}     /     dem0n  {fmt(people[20])}", 41, INK, "b", "r")
    line(M, y+82, R, y+82, "#daaa51", 2)
    lead = sum(people[19]["contributions"][k] - people[20]["contributions"][k] for k in "AO")
    text(M, y+121, f"xfl0ud 的荣誉和强敌两项合计多 {lead:.2f} 分，最终只领先 {gap(20,21)} 分。",
         36, INK, "580", limit=R-M)
    return y+GATE


def tail(y):
    box(0, y, W, y+TAIL, BG)
    text(M, y+53, "31 – 194", 56, AC, "d")
    text(307, y+53, "其余选手排名", 44, PAPER, "750")
    text(R, y+53, "HTPM   /   4.6", 33, DIM, "d", "r")
    for x in (M, 650):
        for label, dx in (("排名", 0), ("选手", 103), ("得分", 538)):
            text(x+dx, y+123, label, 29, "#c0d8db", "550", "r" if dx == 538 else "l")
    y += TAIL
    for row in range(ROWS):
        yy = y+row*TR
        box(0, yy, W, yy+TR, "#e8f0f2" if row % 2 else "#fbfdfd")
    for i, p in enumerate(people[30:]):
        col, row = divmod(i, ROWS)
        x, yy = M+598*col, y+row*TR
        if p["rank"] % 10 == 1 and row > 0:
            line(x, yy, x+538, yy, "#92b8bc", 2)
        text(x+67, yy+TR/2, p["rank"], 35, TEAL, "d", "r")
        text(x+103, yy+TR/2-2, p["name"], 39, INK, "sb", limit=282)
        text(x+538, yy+TR/2, fmt(p), 39, INK, "n", "r", limit=138)
        printed.append(key(p))
    line(620, y, 620, y+ROWS*TR-1, "#afc9ce", 2)
    return y+ROWS*TR


def footer(y):
    box(0, y, W, H, BG)
    text(M, y+60, "读图说明", 46, AC, "770")
    text(R, y+60, "HTPM  4.6    /    2026.12.21", 31, "#daedee", "d", "r")
    line(M, y+102, R, y+102, "#376071", 2)
    notes = [
        ("入榜", "24 站共有 303 人出场，194 人入榜。获得 MVP 或 EVP 即可入榜，",
         "其余选手须至少参加两站且合计打满 20 图。"),
        ("数据", "主赛、对前十、淘汰赛和双 Major 均列出 Rating 3.0 和图数。",
         "两届 Major 从第三阶段算起。比赛截至 12 月 13 日，奖项截至 17 日。"),
        ("得分", "按七项未舍入得分之和排名。4.6 采用 HLTV 公布的赛事分档和",
         "档内顺序，停用年度校正。计分权重和入榜门槛由 HTPM 设定。")]
    for j, (label, a, b) in enumerate(notes):
        yy = y+149+115*j
        text(M, yy, label, 34, PAPER, "770")
        for k, s in enumerate((a, b)):
            text(M+113, yy+46*k, s, 31, "#d4e5eb", "490", limit=R-M-113)
    line(M, y+470, R, y+470, "#376071", 2)
    text(M, y+518, "数据来源   HLTV、Dust2.us、Valve VRS", 30, DIM, "520")
    text(R, y+518, "HTPM 独立预测  /  非官方榜单", 30, AC, "650", "r")
    return y+FOOT


def draw(verify=False):
    global img, g, people, recent, printed
    people = load_players()
    check(H < 16384, H)
    img = Image.new("RGB", (W, H), PAPER)
    g = ImageDraw.Draw(img)
    recent, printed = [], []
    header()
    overview()
    y = OV
    for i, p in enumerate(people[:30]):
        if i == 20:
            y = edge(y)
        if i % 10 == 0:
            y = chapter(y, i//10)
        y = details(y, i, p)
    y = footer(tail(y))
    check(y == H and printed == [key(p) for p in people], "Incomplete sheet")
    if not verify:
        PNG.parent.mkdir(parents=True, exist_ok=True)
        meta = PngImagePlugin.PngInfo()
        meta.add_itxt("Title", "2026 HLTV 年度选手预测 · HTPM 4.6")
        meta.add_itxt("Description", "2026-12-21 · 24 站 194 人 · TOP 20 速览、前 30 名详解和完整排名 · 独立预测")
        img.save(PNG, compress_level=8, pnginfo=meta)
    with Image.open(PNG) as proof:
        check(proof.size == (W, H) and proof.format == "PNG", "Invalid PNG")
        proof.verify()
    with Image.open(PNG) as proof:
        check(proof.mode == "RGB" and proof.tobytes() == img.tobytes(), "Different pixels")
    print(PNG, (W, H), PNG.stat().st_size, "bytes, verified", len(printed), "players")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare to the saved PNG without writing")
    draw(parser.parse_args().check)
