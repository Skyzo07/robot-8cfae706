"""Tiny earnest robot proudly hoisting a hilariously lopsided sourdough loaf.
Stdlib-only renderer: supersampled vector shapes -> 1024x1024 PNG.
Writes /output/entry.png (falls back to ./output/entry.png).
"""
import math, os, random, struct, zlib

SS = 2
W = H = 1024
CW = CH = W * SS
buf = bytearray(CW * CH * 3)
rng = random.Random(8)


def C(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x0, x1, col, alpha=1.0):
    yy = int(round(y * SS))
    if yy < 0 or yy >= CH:
        return
    a = max(0, int(round(x0 * SS))); b = min(CW - 1, int(round(x1 * SS)))
    if b < a:
        return
    if alpha >= 0.999:
        i = (yy * CW + a) * 3
        buf[i:i + (b - a + 1) * 3] = bytes(col) * (b - a + 1)
    else:
        for x in range(a, b + 1):
            i = (yy * CW + x) * 3
            buf[i] = int(buf[i] * (1 - alpha) + col[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1 - alpha) + col[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1 - alpha) + col[2] * alpha)


def rect(x0, y0, x1, y1, col, alpha=1.0):
    y = y0
    while y < y1:
        span(y, x0, x1, col, alpha)
        y += 1 / SS


def vgrad(x0, y0, x1, y1, top, bot):
    steps = int((y1 - y0) * SS)
    for s in range(steps):
        span(y0 + s / SS, x0, x1, mix(top, bot, s / max(1, steps - 1)))


def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    y = cy - ry
    while y <= cy + ry:
        t = (y - cy) / ry
        if abs(t) <= 1:
            dx = rx * math.sqrt(1 - t * t)
            span(y, cx - dx, cx + dx, col, alpha)
        y += 1 / SS


def circle(cx, cy, r, col, alpha=1.0):
    ellipse(cx, cy, r, r, col, alpha)


def rrect(x0, y0, x1, y1, r, col, alpha=1.0):
    y = y0
    while y <= y1:
        if y < y0 + r:
            dy = y0 + r - y; inset = r - math.sqrt(max(0, r * r - dy * dy))
        elif y > y1 - r:
            dy = y - (y1 - r); inset = r - math.sqrt(max(0, r * r - dy * dy))
        else:
            inset = 0
        span(y, x0 + inset, x1 - inset, col, alpha)
        y += 1 / SS


def poly(pts, col, alpha=1.0):
    ys = [p[1] for p in pts]
    y = min(ys)
    n = len(pts)
    while y <= max(ys):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col, alpha)
        y += 1 / SS


def line(x1, y1, x2, y2, w, col, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, alpha)


def curve(p0, p1, p2, w, col, alpha=1.0):
    steps = 90
    prev = p0
    for s in range(1, steps + 1):
        t = s / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, w, col, alpha)
        prev = (x, y)


def outline_rrect(x0, y0, x1, y1, r, w, col):
    rrect(x0 - w, y0 - w, x1 + w, y1 + w, r + w, col)
    # caller draws fill inside afterwards


def sparkle(cx, cy, r, col, alpha=0.95):
    poly([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy),
          (cx + r * .22, cy + r * .22), (cx, cy + r), (cx - r * .22, cy + r * .22),
          (cx - r, cy), (cx - r * .22, cy - r * .22)], col, alpha)


def heart(cx, cy, s, col, alpha=1.0):
    circle(cx - s * .42, cy - s * .18, s * .46, col, alpha)
    circle(cx + s * .42, cy - s * .18, s * .46, col, alpha)
    poly([(cx - s * .82, cy), (cx + s * .82, cy), (cx, cy + s * 1.05)], col, alpha)


INK = C('#4a2c20')
CREAM = C('#fff6e3')


def background():
    vgrad(0, 0, 1024, 1024, C('#ffe9c4'), C('#f7c98b'))
    # warm glow behind hero
    for r in range(470, 80, -26):
        ellipse(512, 470, r, r * .92, C('#fff3d0'), 0.10)
    # wall tiles
    for x in range(0, 1025, 128):
        rect(x, 0, x + 3, 800, C('#eebd8d'), 0.55)
    for y in range(64, 801, 128):
        rect(0, y, 1024, y + 3, C('#eebd8d'), 0.45)
    # floor / counter base
    vgrad(0, 812, 1024, 1024, C('#b96f45'), C('#8a4b2e'))
    for x in range(-200, 1200, 170):
        line(x, 1024, x + 90, 812, 4, C('#7c3f26'), 0.5)
    rect(0, 806, 1024, 820, C('#7c3f26'))
    # arched window left, morning
    rrect(38, 92, 238, 452, 96, INK)
    rrect(52, 106, 224, 438, 84, C('#bfe6ef'))
    vgrad(52, 106, 224, 438, C('#cdeef5'), C('#ffe3a8'))
    circle(168, 188, 42, C('#ffd166'))
    circle(168, 188, 58, C('#ffd166'), 0.25)
    ellipse(105, 250, 62, 24, C('#ffffff'), 0.9)
    ellipse(150, 238, 48, 22, C('#ffffff'), 0.9)
    poly([(52, 438), (52, 372), (128, 322), (224, 392), (224, 438)], C('#8fbf7a'))
    rect(132, 106, 142, 438, INK)
    rect(52, 268, 224, 278, INK)
    # tiny plant on sill
    rrect(78, 438, 138, 478, 8, C('#c65d3d'))
    for dx, dy in [(-24, -34), (0, -48), (26, -32), (-12, -22), (14, -20)]:
        ellipse(108 + dx, 438 + dy, 13, 24, C('#4e9a51'))
    # shelf right with jars
    rect(782, 238, 992, 254, C('#8a4b2e'))
    rect(782, 398, 992, 414, C('#8a4b2e'))
    jars = [(812, 238, '#e76f51'), (878, 238, '#f4c95d'), (942, 238, '#7fb069'),
            (818, 398, '#f7e3b0'), (892, 398, '#e5989b'), (958, 398, '#a8dadc')]
    for cx, base, col in jars:
        rrect(cx - 26, base - 78, cx + 26, base, 10, INK)
        rrect(cx - 21, base - 73, cx + 21, base - 4, 8, C(col))
        rrect(cx - 18, base - 88, cx + 18, base - 72, 6, C('#8a4b2e'))
        ellipse(cx - 7, base - 48, 7, 18, C('#ffffff'), 0.45)
    # bunting across top
    cols = ['#e76f51', '#f4c95d', '#7fb069', '#5aa9c9', '#e5989b']
    curve((-10, 26), (512, 118), (1034, 18), 5, INK, 0.8)
    for i in range(11):
        t = i / 10
        x = (1 - t) ** 2 * -10 + 2 * (1 - t) * t * 512 + t * t * 1034
        y = (1 - t) ** 2 * 26 + 2 * (1 - t) * t * 118 + t * t * 18
        poly([(x - 30, y), (x + 30, y - 4), (x, y + 58)], C(cols[i % 5]))
    # oven right, glowing, door ajar feel
    rrect(796, 566, 1004, 812, 22, INK)
    rrect(806, 576, 994, 802, 16, C('#5d6d7e'))
    rrect(830, 626, 970, 756, 18, C('#2e211c'))
    for r in range(86, 18, -14):
        ellipse(900, 692, r, r * .58, C('#ff9f43'), 0.22)
    ellipse(900, 716, 58, 26, C('#ffb35c'))
    for yy in (672, 696, 720):
        line(842, yy, 958, yy, 5, C('#5d3a22'), 0.8)
    rect(830, 592, 970, 604, C('#39424e'))
    for cx in (852, 900, 948):
        circle(cx, 598, 9, C('#d9e2ec'))
    # hanging utensils left
    line(292, 150, 292, 238, 9, C('#8a4b2e'))
    ellipse(292, 272, 30, 40, C('#d9e2ec'))
    ellipse(292, 272, 20, 30, C('#b8c6d4'))
    line(356, 146, 356, 226, 9, C('#8a4b2e'))
    rrect(332, 226, 380, 300, 14, C('#e76f51'))
    for yy in (244, 264, 284):
        line(342, yy, 370, yy, 6, C('#fff1d6'))


def props():
    # tipped flour sack left
    ellipse(150, 884, 150, 34, C('#6b3a24'), 0.35)
    poly([(58, 812), (196, 776), (252, 852), (210, 930), (72, 934), (34, 866)], INK)
    poly([(66, 818), (192, 786), (240, 850), (204, 920), (80, 924), (46, 864)], C('#f3e2bd'))
    poly([(196, 776), (252, 852), (214, 866), (176, 806)], C('#e2c99a'))
    ellipse(138, 856, 48, 34, C('#fffaf0'))
    # wheat mark on sack
    line(138, 884, 138, 828, 7, C('#c98a2d'))
    for dy in (0, 18, 36):
        ellipse(122, 838 + dy, 14, 8, C('#e0a83e'))
        ellipse(154, 838 + dy, 14, 8, C('#e0a83e'))
    # sack mouth spilling flour toward the books
    poly([(228, 892), (330, 922), (300, 950), (210, 920)], C('#fffaf0'), 0.95)
    line(66, 818, 196, 786, 7, C('#c9a86a'))
    # flour spill + footprints
    ellipse(300, 934, 150, 36, C('#fffaf0'), 0.95)
    ellipse(238, 912, 92, 28, C('#ffffff'), 0.95)
    for cx, cy, a in [(330, 902, 0), (382, 928, 0), (318, 956, 0)]:
        ellipse(cx, cy, 20, 11, C('#e8d9bd'))
    # bowl of escaping dough right
    ellipse(700, 896, 118, 28, C('#6b3a24'), 0.35)
    ellipse(700, 842, 96, 58, C('#fff3d6'))
    ellipse(664, 812, 52, 40, C('#fff8e6'))
    ellipse(738, 820, 46, 34, C('#ffedc4'))
    circle(640, 788, 20, C('#fff8e6')); circle(772, 796, 16, C('#fff8e6'))
    poly([(596, 848), (804, 848), (764, 932), (636, 932)], INK)
    poly([(606, 854), (794, 854), (758, 922), (642, 922)], C('#5aa9c9'))
    rect(606, 854, 794, 872, C('#8fd0e8'))
    heart(700, 896, 22, C('#ffffff'), 0.9)
    # eggs + rolling pin
    for cx, cy in [(838, 922), (884, 936), (862, 902)]:
        ellipse(cx, cy, 24, 30, INK)
        ellipse(cx, cy, 19, 25, C('#fff6e3'))
    line(96, 972, 330, 944, 30, C('#d9a05b'))
    line(66, 976, 112, 970, 16, C('#8a4b2e'))
    line(318, 946, 366, 940, 16, C('#8a4b2e'))
    # cookbook stack robot stands on
    ellipse(512, 976, 230, 34, C('#5d2f1c'), 0.4)
    books = [(330, 918, 694, 972, '#c94f4f'), (356, 872, 668, 922, '#3d7ea6'),
             (384, 830, 640, 876, '#7fb069')]
    for x0, y0, x1, y1, col in books:
        rrect(x0, y0, x1, y1, 10, INK)
        rrect(x0 + 8, y0 + 6, x1 - 8, y1 - 6, 8, C(col))
        rect(x0 + 24, y0 + 10, x1 - 24, y1 - 10, C('#fff6e3'), 0.22)
        rect(x0 + 38, y0, x0 + 52, y1, C('#ffffff'), 0.35)
    # bookmark ribbon
    poly([(606, 876), (632, 876), (632, 934), (619, 920), (606, 934)], C('#e76f51'))


def loaf():
    # hilariously lopsided: giant left dome, droopy right tail, wobbly base
    pts = []
    # top profile left->right via control points, smooth-ish polyline
    top = [(196, 356), (188, 292), (232, 222), (322, 158), (438, 122),
           (548, 132), (632, 176), (700, 238), (792, 262), (852, 316),
           (846, 378), (792, 420), (724, 402)]
    base = [(724, 402), (650, 438), (548, 452), (438, 448), (330, 430),
            (248, 404), (196, 356)]
    pts = top + base[1:]
    # shadow / outline by offset copies
    for dx, dy, col in [(0, 14, C('#8a4b1f')), (0, 0, INK)]:
        poly([(x + dx, y + dy) for x, y in pts], col)
    inner = [(512 + (x - 512) * .955, 292 + (y - 292) * .93) for x, y in pts]
    poly(inner, C('#d98a3d'))
    # crust shading bands
    poly([(230, 340), (250, 250), (340, 180), (470, 150), (560, 168),
          (500, 214), (380, 224), (300, 292), (282, 366)], C('#eda855'), 0.85)
    ellipse(392, 222, 150, 62, C('#f6c177'), 0.75)
    ellipse(700, 330, 118, 54, C('#b96a28'), 0.55)
    ellipse(512, 420, 250, 34, C('#a85a20'), 0.45)
    # integrated bubble bumps (no separate outlines: they are part of crust)
    circle(330, 190, 52, C('#eda855'))
    ellipse(306, 168, 26, 15, C('#ffd9a0'))
    circle(618, 190, 36, C('#e69a45'))
    ellipse(602, 176, 18, 10, C('#ffd9a0'), 0.8)
    # droopy right tail shading: the loaf sags under its own ambition
    poly([(700, 300), (812, 330), (800, 396), (724, 402), (682, 352)], C('#b96a28'), 0.65)
    curve((706, 318), (762, 352), (796, 392), 10, C('#8a4b1f'), 0.7)
    # diagonal scoring slashes, short and bread-like
    for x0, y0, x1, y1 in [(300, 302, 378, 258), (428, 284, 506, 240),
                           (558, 308, 630, 266), (364, 366, 432, 334)]:
        # tapered slash: fat middle, pointed ends, soft shadow first
        for s in range(21):
            t = s / 20
            wdt = 5 + 15 * math.sin(math.pi * t)
            circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 5, wdt / 2, C('#b96a28'), 0.6)
        for s in range(21):
            t = s / 20
            wdt = 4 + 14 * math.sin(math.pi * t)
            circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, wdt / 2, C('#ffe9bd'))
    # bottom crust shadow gives loaf volume
    curve((252, 386), (470, 452), (716, 398), 20, C('#8a4b1f'), 0.55)
    # flour dusting on crust
    for _ in range(90):
        x = rng.uniform(240, 820); y = rng.uniform(160, 410)
        if ((x - 512) / 330) ** 2 + ((y - 292) / 165) ** 2 < 0.92:
            circle(x, y, rng.uniform(3, 10), C('#fffaf0'), rng.uniform(.25, .8))
    # steam curls + two small pink hearts clear of the bunting
    curve((420, 118), (396, 88), (428, 60), 10, C('#ffffff'), 0.8)
    curve((612, 124), (640, 94), (610, 66), 10, C('#ffffff'), 0.8)
    heart(238, 150, 20, C('#ff8fa3'), 0.95)
    heart(758, 146, 18, C('#ff8fa3'), 0.95)


def robot():
    # legs + shoes on cookbook
    line(472, 778, 462, 832, 34, INK); line(472, 778, 462, 832, 24, C('#8fa6b8'))
    line(556, 778, 570, 832, 34, INK); line(556, 778, 570, 832, 24, C('#8fa6b8'))
    ellipse(448, 840, 52, 22, INK); ellipse(448, 834, 46, 18, C('#e76f51'))
    ellipse(584, 840, 52, 22, INK); ellipse(584, 834, 46, 18, C('#e76f51'))
    rect(410, 826, 486, 836, C('#ffffff'), 0.8); rect(546, 826, 622, 836, C('#ffffff'), 0.8)
    # arms raised (behind loaf hands, drawn before loaf in main order via flag)
    # body
    rrect(402, 612, 626, 800, 58, INK)
    rrect(414, 622, 614, 790, 50, C('#3fa7a0'))
    rrect(414, 622, 614, 700, 50, C('#5fc4ba'), 0.8)
    # apron
    poly([(448, 648), (580, 648), (602, 788), (426, 788)], C('#fff6e3'))
    poly([(448, 648), (580, 648), (588, 706), (440, 706)], C('#ffe9bd'))
    line(448, 648, 514, 612, 12, C('#e76f51')); line(580, 648, 514, 612, 12, C('#e76f51'))
    heart(514, 736, 30, C('#e76f51'))
    # flour handprints on apron
    for cx, cy in [(462, 742), (568, 700)]:
        ellipse(cx, cy, 20, 24, C('#ffffff'), 0.95)
        for dx in (-18, -6, 6, 18):
            line(cx + dx, cy - 16, cx + dx * 1.25, cy - 38, 9, C('#ffffff'), 0.95)
    # neck + head
    rect(486, 590, 542, 626, C('#8fa6b8'))
    # ear knobs
    circle(398, 528, 34, INK); circle(398, 528, 25, C('#f4c95d'))
    circle(630, 528, 34, INK); circle(630, 528, 25, C('#f4c95d'))
    circle(398, 528, 10, C('#e76f51')); circle(630, 528, 10, C('#e76f51'))
    rrect(396, 420, 632, 620, 72, INK)
    rrect(408, 432, 620, 608, 64, C('#eef6f2'))
    rrect(408, 432, 620, 512, 64, C('#ffffff'), 0.75)
    # face screen
    rrect(436, 466, 592, 580, 52, C('#263238'))
    rrect(436, 466, 592, 516, 52, C('#37474f'), 0.8)
    # eyes looking UP at loaf, starry proud
    for cx in (482, 546):
        ellipse(cx, 512, 27, 34, C('#ffffff'))
        ellipse(cx, 500, 15, 20, C('#263238'))
        circle(cx + 5, 492, 6, C('#ffffff'))
        sparkle(cx - 8, 522, 9, C('#ffd166'))
    # open proud grin: wide white smile with tongue
    curve((476, 534), (514, 580), (552, 534), 14, C('#ffffff'))
    ellipse(514, 562, 15, 9, C('#ff8fa3'))
    # rosy cheeks (on screen edge)
    ellipse(452, 548, 18, 12, C('#ff9e9e'), 0.9)
    ellipse(576, 548, 18, 12, C('#ff9e9e'), 0.9)
    # flour splodge on forehead + nose
    ellipse(452, 448, 42, 20, C('#ffffff'), 0.95)
    circle(596, 452, 18, C('#ffffff'), 0.9)
    circle(514, 532, 7, C('#ffffff'), 0.9)
    # chef hat askew, squashed by the loaf: ink silhouette, then white inside
    for cx, cy, r in [(486, 404, 38), (544, 394, 46), (598, 416, 34)]:
        circle(cx, cy, r, INK)
    rrect(452, 414, 606, 456, 14, INK)
    for cx, cy, r in [(486, 404, 31), (544, 394, 39), (598, 416, 27)]:
        circle(cx, cy, r, C('#ffffff'))
    rrect(460, 420, 598, 450, 10, C('#ffffff'))
    rect(460, 438, 598, 450, C('#dfe9ee'))
    ellipse(520, 392, 34, 16, C('#fff3d6'), 0.9)
    # antenna wheat peeking left of hat
    line(430, 436, 402, 384, 8, C('#8fa6b8'))
    circle(400, 378, 13, C('#e76f51'))
    sparkle(400, 378, 20, C('#ffd166'), 0.9)


def arms_and_mitts():
    # segmented arms from shoulders up to loaf underside
    for sx, hx in [(424, 330), (604, 694)]:
        line(sx, 650, (sx + hx) / 2 + ( -30 if sx < 512 else 30), 540, 44, INK)
        line(sx, 650, (sx + hx) / 2 + (-30 if sx < 512 else 30), 540, 32, C('#8fa6b8'))
        line((sx + hx) / 2 + (-30 if sx < 512 else 30), 540, hx, 438, 44, INK)
        line((sx + hx) / 2 + (-30 if sx < 512 else 30), 540, hx, 438, 32, C('#aebfd0'))
        circle((sx + hx) / 2 + (-30 if sx < 512 else 30), 540, 24, C('#f4c95d'))
        circle((sx + hx) / 2 + (-30 if sx < 512 else 30), 540, 11, C('#e76f51'))
    # big checkered oven mitts gripping loaf (drawn over loaf)
    for cx, cy, flip in [(322, 424, -1), (702, 424, 1)]:
        ellipse(cx, cy, 62, 52, INK)
        ellipse(cx, cy, 54, 44, C('#e76f51'))
        ellipse(cx + flip * 44, cy + 18, 28, 22, INK)
        ellipse(cx + flip * 44, cy + 18, 21, 16, C('#e76f51'))
        for dx in (-32, 0, 32):
            line(cx + dx, cy - 38, cx + dx, cy + 38, 6, C('#ffffff'), 0.45)
        for dy in (-22, 8):
            line(cx - 48, cy + dy, cx + 48, cy + dy, 6, C('#ffffff'), 0.45)
        ellipse(cx - 16, cy - 20, 20, 12, C('#ffffff'), 0.5)


def tada_sign():
    # little chalkboard the robot clearly lettered itself, floury chalk
    line(174, 520, 96, 596, 6, INK); line(174, 520, 252, 596, 6, INK)
    circle(174, 518, 9, C('#8a4b2e'))
    rrect(52, 592, 296, 700, 16, C('#8a4b2e'))
    rrect(64, 604, 284, 688, 12, C('#33544d'))
    # TA-DA! in segment letters
    seg = {'T': [(0, 0, 1, 0), (.5, 0, .5, 1)],
           'A': [(0, 1, .5, 0), (.5, 0, 1, 1), (.22, .62, .78, .62)],
           '-': [(.15, .5, .85, .5)],
           'D': [(0, 0, 0, 1), (0, 0, .62, .12), (.62, .12, .9, .5),
                 (.9, .5, .62, .88), (.62, .88, 0, 1)],
           '!': [(.5, 0, .5, .68)]}
    x = 82
    for ch in 'TA-DA!':
        for x1, y1, x2, y2 in seg[ch]:
            line(x + x1 * 26, 622 + y1 * 42, x + x2 * 26, 622 + y2 * 42, 7, C('#fffaf0'))
        if ch == '!':
            circle(x + 13, 676, 5, C('#fffaf0'))
        x += 34
    heart(262, 664, 13, C('#ff8fa3'))


def flour_dust():
    for _ in range(260):
        x = rng.uniform(60, 970); y = rng.uniform(90, 960)
        # denser near hero
        if rng.random() < 0.55:
            x = rng.gauss(512, 300); y = rng.gauss(500, 300)
        circle(x, y, rng.uniform(2, 7), C('#ffffff'), rng.uniform(.25, .85))
    for cx, cy, r in [(250, 520, 16), (790, 540, 20), (360, 640, 14), (680, 660, 16)]:
        ellipse(cx, cy, r * 1.8, r, C('#ffffff'), 0.35)
    # flour caked on the robot itself: arms, hat, shoes
    for cx, cy, r in [(352, 560, 20), (676, 560, 20), (470, 410, 16),
                      (452, 824, 18), (584, 824, 18), (514, 640, 14)]:
        ellipse(cx, cy, r, r * .55, C('#ffffff'), 0.9)
    for cx, cy, r in [(168, 520, 26), (872, 150, 22), (760, 500, 18), (250, 150, 18)]:
        sparkle(cx, cy, r, C('#ffd166'))


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    png += chunk(b'IEND', b'')
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    background()
    tada_sign()
    props()
    loaf()
    robot()
    arms_and_mitts()
    flour_dust()
    out = '/output/entry.png' if os.path.isdir('/output') else 'output/entry.png'
    size = save_png(out)
    print(f'wrote {out} {W}x{H} {size} bytes')


if __name__ == '__main__':
    main()
