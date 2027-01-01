#!/usr/bin/env python3
"""Draws the board pieces and the duels in 16 grays, from HollyGambit's fighters.

    python3 tools/make_tiles.py ../HollyGambit [folder for previews]   (needs cairocffi, Pillow, numpy)

Writes src/tiles.ns.  Sunforge is pale and Moonwood dark, with a pale rim.

A duel is a list of steps, worked out here so that the Newton only has to
show them.  To add a duel: write a function like knight_takes_pawn."""
import sys, os, math, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, sys.argv[1] + '/tools'); import make_art as art
g = lambda v: '%02X' % v * 3
SUN = dict(main=g(238), dark=g(150), light=g(255), acc=g(120), accd=g(80), glow=g(255), hot=g(185), metal=g(246), metald=g(165),
           line=g(0), eye=g(255), cloth=g(195), clothl=g(240))
MOON = dict(main=g(88), dark=g(34), light=g(150), acc=g(120), accd=g(50), glow=g(245), hot=g(215), metal=g(100), metald=g(52),
            line=g(0), eye=g(255), cloth=g(64), clothl=g(120))
MOON['5FBF62'] = g(125); MOON['C99A5B'] = g(70); SUN['C99A5B'] = g(185)
art.PAL[:] = [SUN, MOON]; PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING = range(6); Q = 4

def draw(m, k, row, col, scale, W, H, fx, fy, d=1, ground=False, rim=True):
    """a fighter: its darkness and coverage, 0..1"""
    s = art.surface(W * Q, H * Q); c = art.c; c.scale(Q, Q); c.translate(fx, fy); c.scale(d * scale, scale)
    def shadow(*z):
        if ground: c.save(); c.scale(1, .2); c.arc(0, 0, 27, 0, 2 * math.pi); c.set_source_rgb(.52, .52, .52); c.fill(); c.restore()
    art.shadow = shadow; art.sprite(m, k, row, col)
    q = np.frombuffer(bytes(s.get_data()), np.uint8).reshape(H * Q, W * Q, 4).astype(float) / 255
    sh = lambda z: z.reshape(H, Q, W, Q).mean((1, 3)); A = sh(q[..., 3]); Y = sh(q[..., 0])
    if m and rim:                                       # a pale rim, so that it stands out
        B = draw(m, k, row, col, scale, W, H, fx, fy, d, False, False)[1] if ground else A      # (none around the shadow)
        R = np.maximum(A, np.asarray(Image.fromarray((B * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))).astype(float) / 255)
        Y = Y + (R - A).clip(0); A = R
    return A - Y, A
def over(bg, D, A): return np.round(bg * (1 - A) + D * 15).clip(0, 15).astype(int)

# --- the board: every fighter on both shades of square, in two sizes
LIGHT, DARK = 1, 6
def tile(m, k, S, shade): return over(shade, *draw(m, k, 0, 0, S / 119, S, S, round(S * (.44 if k == KNIGHT else .5)), S - 3))
def mini(m, k): return over(0, *draw(m, k, 0, 0, 20 / 119, 20, 20, 9, 19))

# --- the duels
W, H, GROUND = 216, 150, 138
pics, known = [], {}                                    # (darkness, mask), by what they show
def cut(key, D, A, fx, fy):
    M = A > .5; ys, xs = np.where(M); t, b, l, r = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    L = np.where(M, over(2, D, A), 0)[t:b, l:r]
    known[key] = (len(pics), l - fx, t - fy); pics.append((L, M[t:b, l:r])); return known[key]
def fighter(m, k, row, col, d=1, ground=True):
    key = (m, k, row, col, d, ground)
    return known.get(key) or cut(key, *draw(m, k, row, col, .72, 220, 220, 110, 180, d, ground), 110, 180)
def star(r, points, turn):
    key = ('star', r, points)
    if key in known: return known[key]
    S = 64 * 4; im = Image.new('L', (S, S), 0); al = Image.new('L', (S, S), 0)
    def p(q): return [(S / 2 + 4 * q * (1 if i % 2 else .45) * math.cos(turn + i * math.pi / points), S / 2 + 4 * q * (1 if i % 2 else .45) * math.sin(turn + i * math.pi / points)) for i in range(points * 2)]
    for i, f in ((im, 255), (al, 255)): ImageDraw.Draw(i).polygon(p(r), fill=f)
    ImageDraw.Draw(im).polygon(p(r - 5), fill=0)
    f = lambda i: np.asarray(i.resize((64, 64), Image.BOX)).astype(float) / 255
    return cut(key, f(im), f(al), 32, 32)
def puff(r):
    key = ('puff', r)
    if key in known: return known[key]
    im = Image.new('L', (256, 256), 0); al = Image.new('L', (256, 256), 0)
    for i, f, e in ((im, 190, 0), (al, 255, 0), (im, 15, 1.6)):
        for a in range(7): x, y = 128 + 4 * r * math.cos(a * .9), 128 + 2.4 * r * math.sin(a * .9); q = 4 * (r * .55 - e); ImageDraw.Draw(i).ellipse((x - q, y - q, x + q, y + q), fill=f)
        ImageDraw.Draw(i).ellipse((128 - 4 * r, 128 - 2.4 * r, 128 + 4 * r, 128 + 2.4 * r), fill=f if e or i is al else 15)
    f = lambda i: np.asarray(i.resize((64, 64), Image.BOX)).astype(float) / 255
    return cut(key, f(im), f(al), 32, 32)

class Duel:
    """a and v hold the pictures and places of attacker and victim; step() notes them down"""
    def __init__(s): s.steps = []; s.a = s.v = None
    def at(s, p, x, y): return [-1, 0, 0] if p is None else [p[0], int(round(x + p[1])), int(round(y + p[2]))]
    def step(s, ms=90, fx=None, snd=0):
        s.steps.append(s.at(*s.a) + s.at(*s.v) + (s.at(*fx) if fx else [-1, 0, 0]) + [snd, ms])
STEP, LEAP, CLASH, JAB, GEARS, LEAVES = range(1, 7)
VX = 118                                                # where the victim stands
class Scene(Duel):
    """attacker a of army m against victim v; the poses are HollyGambit's: row 0 idle 0, guard 6,
    hit 7, cheer 8 and 9; row 1 walking; row 2 a blow, back at 3 and out at 5 and 6; row 3 falling apart"""
    def __init__(s, m, a, v): super().__init__(); s.m, s.n, s.ak, s.vk = m, 1 - m, a, v
    def A(s, r, c, x, y=GROUND, f=1, g=True): s.a = (fighter(s.m, s.ak, r, c, f, g), x, y)
    def V(s, r, c, x=VX, y=GROUND, f=-1, g=True): s.v = (fighter(s.n, s.vk, r, c, f, g), x, y)
    def walk_in(s, x):
        s.V(0, 0)
        for i in range(6): s.A(1, (i * 2) % 8, x - 86 + 86 * (i + 1) / 6.); s.V(0, 0 if i < 3 else 6); s.step(90, snd=STEP if i % 3 == 0 else 0)
        s.A(0, 0, x); s.step(260)
    def fall(s, attacker, f):
        """the victim falls apart; attacker(i) poses the other one"""
        sound = GEARS if s.n == 0 else LEAVES
        for i in range(1, 8): s.V(3, i, VX - 2, f=f, g=i < 3 and s.vk == PAWN); attacker(i); s.step(100, snd=sound if i == 1 else 0)
        s.v = (None, 0, 0); attacker(8); s.step(160, (puff(16), VX - 10 * f, GROUND - 6)); s.step(160, (puff(9), VX - 10 * f, GROUND - 12))
    def cheer(s, x, f):
        for i in range(4): s.A(0, 8 + i % 2, x, f=f); s.step(170)
        s.A(0, 0, x, f=f); s.step(420); return s.steps
    def leap_and_strike(s, x, high):
        """over the victim, and a blow from behind"""
        s.A(2, 2, x); s.step(140)
        for i in range(1, 9):
            t = i / 9; s.A(2, 3, x + (166 - x) * t, GROUND - math.sin(math.pi * t) * high, 1 if i < 5 else -1, False)
            s.V(0, 6) if i < 7 else s.V(0, 7 if s.vk == PAWN else 6, f=1); s.step(80, snd=LEAP if i == 1 else 0)
        s.A(2, 3, 166, f=-1); s.V(0, 6, f=1); s.step(200, (puff(12), 166, GROUND), STEP)
        s.A(2, 5, 160, f=-1); s.V(0, 7, f=1); s.step(70, (star(18, 6, .3), VX + 6, GROUND - 40), CLASH)
        s.A(2, 6, 158, f=-1); s.step(170, (star(27, 9, .1), VX + 6, GROUND - 40))
        s.fall(lambda i: s.A(*((2, 6) if i < 3 else (2, 8) if i < 8 else (0, 0)), 158, f=-1), 1); return s.cheer(158, -1)
    def pokes(s, x, y):
        """three quick ones, as in HollyGambit"""
        for n in range(3):
            s.A(2, 3, x - 4); s.V(0, 6); s.step(100)
            s.A(2, 5, x + 4); s.V(0, 7, VX + 2 * n); s.step(110, (star(13 if n < 2 else 18, 6, .3), VX - 6, GROUND - y), JAB if n < 2 else CLASH)
        s.fall(lambda i: s.A(*((2, 5) if i < 3 else (0, 0)), x + (4 if i < 3 else 0)), -1); return s.cheer(x, 1)

def knight_takes_pawn(m):
    d = Scene(m, KNIGHT, PAWN); d.walk_in(62)
    d.V(2, 3); d.A(0, 0, 62); d.step(130)                # the pawn jabs, and the knight holds it off
    d.V(2, 5, VX - 14); d.A(0, 6, 59); d.step(70, (star(13, 6, .3), 88, GROUND - 32), CLASH); d.step(150, (star(18, 6, .3), 88, GROUND - 32))
    d.V(0, 6); d.A(0, 0, 60); d.step(240); return d.leap_and_strike(62, 64)

def pawn_takes_pawn(m):
    d = Scene(m, PAWN, PAWN); d.walk_in(70)
    for who in 0, 1:                                    # one jab each, and both are held off
        if who: d.A(2, 3, 68); d.V(0, 6)
        else: d.V(2, 3); d.A(0, 6, 70)
        d.step(130)
        if who: d.A(2, 5, 78); d.V(0, 6, VX + 3)
        else: d.V(2, 5, VX - 10); d.A(0, 6, 67)
        d.step(70, (star(13, 6, .3), 95, GROUND - 26), CLASH); d.step(130, (star(18, 6, .3), 95, GROUND - 26))
        d.A(0, 0, 70); d.V(0, 0); d.step(180)
    return d.pokes(76, 34)

def pawn_takes_knight(m):
    d = Scene(m, PAWN, KNIGHT); d.walk_in(64)
    d.V(2, 2); d.step(200); d.V(2, 3); d.step(160)       # a great swing, low...
    for i, h in enumerate((16, 30, 30, 16)):             # ...and the pawn hops over it
        d.V(2, 5 if i < 2 else 6, VX - 8); d.A(0, 0, 64, GROUND - h, g=False); d.step(85, snd=LEAP if i == 0 else 0)
    d.A(0, 0, 64); d.step(80, (puff(9), 64, GROUND), STEP); d.V(0, 0); d.step(240)
    return d.pokes(76, 30)

def knight_takes_knight(m):
    d = Scene(m, KNIGHT, KNIGHT); d.walk_in(52)
    for who in 0, 1:                                    # swords cross twice
        if who: d.V(2, 3); d.A(0, 6, 52)
        else: d.A(2, 3, 50); d.V(0, 6)
        d.step(130)
        if who: d.V(2, 5, VX - 8); d.A(0, 6, 49)
        else: d.A(2, 5, 60); d.V(0, 6, VX + 3)
        d.step(70, (star(13, 6, .3), 86, GROUND - 38), CLASH); d.step(150, (star(18, 6, .3), 86, GROUND - 38))
        d.A(0, 0, 52); d.V(0, 0); d.step(180)
    return d.leap_and_strike(54, 70)
# by army, then attacker, then victim
duels = [f(m) for m in (0, 1) for f in (pawn_takes_pawn, pawn_takes_knight, knight_takes_pawn, knight_takes_knight)]

# --- every other capture: what an attacker does, whoever the victim is.  The victim is
# noted down as the number of a pose and where its feet are; the Newton looks up the picture
IDLE, GUARD, HIT, FALL, AIR = 0, 1, 2, 3, 8             # (FALL to FALL + 4)
FALLS = {PAWN: (1, 2, 4, 5, 7), KNIGHT: (1, 2, 4, 5, 7), BISHOP: (1, 2, 3, 5, 7), ROOK: (1, 2, 4, 5, 7), QUEEN: (1, 2, 3, 4, 5)}
def poses(m, k):
    l = [fighter(m, k, 0, c, -1) for c in (0, 6, 7)] + [fighter(m, k, 3, c, -1, c < 3 and k in (PAWN, KNIGHT) if k < BISHOP else True) for c in FALLS[k]]
    return [x for p in l + [fighter(m, k, 0, 7, -1, False)] for x in p]
def effect(key, w, h, shape):
    """shape(draw, size, fill, thinner) draws it, black first and then smaller in white"""
    if key in known: return known[key]
    im = Image.new('L', (w * 4, h * 4), 0); al = Image.new('L', (w * 4, h * 4), 0)
    shape(ImageDraw.Draw(al), 255, 0); shape(ImageDraw.Draw(im), 255, 0); shape(ImageDraw.Draw(im), 0, 1)
    f = lambda i: np.asarray(i.resize((w, h), Image.BOX)).astype(float) / 255
    return cut(key, f(im), f(al), w // 2, h // 2)
def beam(length, phase):
    """from its middle left end to the right, in waves"""
    def s(d, fill, thin):
        q = [(4 * x, 48 + 14 * math.sin(x * .33 + phase) + x * .9) for x in range(4, length, 2)]
        d.line(q, fill=fill, width=26 - 14 * thin, joint='curve')
        for x, y in q[3::9]: r = 15 - 7 * thin; d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    n, x, y = effect(('beam', length, phase), length + 4, 48, s); return n, x + length // 2 + 2, y + 24 - 12
def storm(m, turn):
    """lightning for Sunforge, moonlight for Moonwood"""
    def bolt(d, fill, thin):
        q = [(30, -2), (18, 26), (29, 32), (14, 60), (27, 66), (20, 96)]; q = [(4 * (x if turn else 46 - x), 4 * y) for x, y in q]; d.line(q, fill=fill, width=30 - 16 * thin, joint='curve')
        for a in (-1, 1): d.line([(q[3][0], q[3][1]), (q[3][0] + a * 46, q[3][1] + 50)], fill=fill, width=16 - 10 * thin)
    def orbs(d, fill, thin):
        for i in range(7):
            x, y = 4 * (8 + (i * 17 + turn * 11) % 32), 4 * (8 + i * 13 + turn * 4); r = 4 * (6.5 - .5 * (i % 3)) - 9 * thin; d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    n, x, y = effect(('storm', m, turn), 48, 104, orbs if m else bolt); return n, x, y - 48
def quake(w):
    """a wave along the ground"""
    def s(d, fill, thin):
        d.ellipse((4 + 9 * thin, 4 + 9 * thin, w * 4 - 4 - 9 * thin, 76 - 9 * thin), fill=fill)
        if thin: d.ellipse((38, 22, w * 4 - 38, 58), fill=255); d.ellipse((46, 30, w * 4 - 46, 50), fill=170)
    return effect(('quake', w), w, 20, s)

class Attack(Scene):
    def __init__(s, m, a): super().__init__(m, a, None)
    def V(s, pose, _=None, x=VX, y=GROUND): s.v = None if pose is None else (pose, int(round(x)), int(round(y)))
    def at(s, *p): return [p[0], p[1], p[2]] if p and isinstance(p[0], int) else super().at(*p)
    def step(s, ms=90, fx=None, snd=0):
        s.steps.append(s.at(*s.a) + (list(s.v) if s.v else [-1, 0, 0]) + (s.at(*fx) if fx else [-1, 0, 0]) + [snd, ms])
    def walk(s, x):
        s.V(IDLE)
        for i in range(6): s.A(1, (i * 2) % 8 if s.ak < BISHOP else i % 4 * 2, x - 86 + 86 * (i + 1) / 6.); s.V(IDLE if i < 3 else GUARD); s.step(90, snd=STEP if i % 3 == 0 else 0)
        s.A(0, 0, x); s.step(260)
    def finish(s, attacker, f=-1):
        sound = GEARS if s.n == 0 else LEAVES
        for i in range(5): s.V(FALL + i, x=VX - 2); attacker(i); s.step(125, snd=sound if i == 0 else 0)
        s.V(None); attacker(8); s.step(160, (puff(16), VX - 10 * f, GROUND - 6)); s.step(160, (puff(9), VX - 10 * f, GROUND - 12))

def pawn_attacks(m):                                    # the first poke is held off
    d = Attack(m, PAWN); d.walk(72)
    for n in range(4):
        d.A(2, 3, 72); d.V(GUARD); d.step(110); d.A(2, 5, 80); d.V(HIT if n else GUARD, x=VX + 2 * n)
        d.step(120, (star(13 if n < 3 else 18, 6, .3), VX - 6, GROUND - 32), JAB if n else CLASH)
        if not n: d.A(0, 0, 72); d.step(260)
    d.finish(lambda i: d.A(*((2, 5) if i < 2 else (0, 0)), 80 if i < 2 else 76)); return d.cheer(76, 1)
def knight_attacks(m):                                  # over the victim, and from behind
    d = Attack(m, KNIGHT); d.walk(54); d.A(2, 3, 50); d.step(130); d.A(2, 5, 60); d.step(190, (star(13, 6, .3), 88, GROUND - 38), CLASH); d.A(0, 0, 54); d.step(200)
    d.A(2, 2, 54); d.step(140)
    for i in range(1, 9): t = i / 9; d.A(2, 3, 54 + 114 * t, GROUND - math.sin(math.pi * t) * 72, 1 if i < 5 else -1, False); d.step(80, snd=LEAP if i == 1 else 0)
    d.A(2, 3, 168, f=-1); d.step(200, (puff(12), 166, GROUND), STEP); d.A(2, 5, 162, f=-1); d.V(HIT); d.step(70, (star(18, 6, .3), VX + 6, GROUND - 40), CLASH)
    d.A(2, 6, 160, f=-1); d.step(170, (star(27, 9, .1), VX + 6, GROUND - 40)); d.finish(lambda i: d.A(*((2, 6) if i < 2 else (2, 8) if i < 8 else (0, 0)), 160, f=-1), 1); return d.cheer(160, -1)
def bishop_attacks(m):                                  # a beam from the staff lifts the victim off its feet
    d = Attack(m, BISHOP); d.walk(36); d.A(2, 2, 36); d.step(180); d.A(2, 3, 36); d.step(260); d.A(2, 5, 36)
    x, y = 62, GROUND - 52
    d.step(90, (beam(24, 0), x, y), BEAM); d.step(90, (beam(40, 2), x, y))
    for i in range(9): d.V(AIR, x=VX + i % 2 * 2 - 1, y=GROUND - min(i, 6) * 2.4); d.step(90, (beam(50, i % 3 * 2), x, y), BEAM if i == 4 else 0)
    d.A(2, 6, 36); d.V(HIT); d.step(110, (star(22, 8, .2), VX, GROUND - 40), CLASH); d.finish(lambda i: d.A(0, 0, 36)); return d.cheer(36, 1)
def rook_attacks(m):                                    # up in the air, and down with a crash
    d = Attack(m, ROOK); d.walk(56); d.A(2, 2, 56); d.step(220)
    for i in range(1, 9): t = i / 9; d.A(2, 3 if i < 7 else 5, 56 + 10 * t, GROUND - math.sin(math.pi * t) * 66, g=False); d.step(80, snd=LEAP if i == 1 else 0)
    d.A(2, 6, 66); w = [quake(60), quake(110), quake(160)]
    for i, h in enumerate((10, 22, 27, 22, 10)): d.V(AIR, y=GROUND - h); d.step(85, (w[min(i, 2)], 88, GROUND - 3) if i < 4 else None, SLAM if i == 0 else 0)
    d.V(HIT); d.step(90, (puff(12), VX, GROUND), STEP); d.finish(lambda i: d.A(*((2, 6) if i < 2 else (0, 0)), 66)); return d.cheer(66, 1)
def queen_attacks(m):                                   # a storm from above
    d = Attack(m, QUEEN); d.walk(38); d.A(2, 2, 38); d.step(180); d.A(2, 3, 38); d.step(260); d.A(2, 5, 38); d.step(150, snd=STORM)
    for i in range(6):
        d.A(2, 5 if i % 2 else 6, 38); d.V(HIT if i else GUARD, x=VX + (i % 2 * 4 - 2 if i else 0))
        d.step(100, (storm(m, i % 2), VX, GROUND), STORM if i in (2, 4) else 0); d.step(60)
    d.step(130, (star(27, 9, .1), VX, GROUND - 40), CLASH); d.finish(lambda i: d.A(0, 0, 38)); return d.cheer(38, 1)
def king_attacks(m):                                    # one slow swing, and the victim leaves by air
    d = Attack(m, KING); d.walk(64); d.A(2, 2, 64); d.step(300); d.A(2, 3, 62); d.step(480); d.A(2, 4, 66); d.step(70, snd=LEAP)
    d.A(2, 6, 70); d.V(HIT); d.step(110, (star(27, 9, .1), VX - 4, GROUND - 38), WHACK)
    for i in range(1, 8): d.V(AIR, x=VX + 13 * i, y=GROUND - 20 * i); d.step(70, (star(13, 6, .3), VX + 13 * i - 22, GROUND - 20 * i - 14) if i in (1, 2, 3) else None)
    d.V(None); d.step(260); d.step(130, (star(13, 6, .3), 204, 12), TWINKLE); d.step(130, (star(18, 6, .3), 204, 12)); d.step(130, (star(13, 6, .3), 204, 12)); d.A(0, 0, 70); d.step(200); return d.cheer(70, 1)
BEAM, SLAM, STORM, WHACK, TWINKLE = range(7, 12)
attacks = [f(m) for m in (0, 1) for f in (pawn_attacks, knight_attacks, bishop_attacks, rook_attacks, queen_attacks, king_attacks)]
victims = [poses(m, k) for m in (0, 1) for k in range(5)]

def backdrop():
    S = 4; im = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(im); hz = 104
    v = lambda q: int(q * 17); R = lambda a, b, c, e, f: d.rectangle([a * S, b * S, c * S - 1, e * S - 1], fill=v(f)); P = lambda p, f: d.polygon([(x * S, y * S) for x, y in p], fill=v(f))
    for y in range(hz * S): d.line((0, y, W * S, y), fill=int(17 * (2.6 - 2.3 * y / hz / S)))
    d.ellipse([150 * S, 14 * S, 176 * S, 40 * S], fill=0, outline=v(4), width=3)
    for x, w, h in ((4, 20, 40), (26, 12, 58), (40, 24, 34), (66, 10, 48)):                     # the city of the Sunforge
        R(x, hz - h, x + w, hz, 3.4)
        for i in range(0, w, 6): R(x + i, hz - h - 4, x + i + 3, hz - h, 3.4)
        R(x + w // 2 - 1, hz - h + 10, x + w // 2 + 2, hz - h + 16, 1)
    for x, h in ((96, 26), (112, 40), (128, 30), (146, 46), (164, 34), (182, 52), (202, 40)):   # the trees of the Moonwood
        for i in range(3): q = h * (1 - i * .27); P([(x, hz - h - 2), (x - 4 - 3 * (2 - i) - 2, hz - q + h * .45), (x + 6 + 3 * (2 - i), hz - q + h * .45)], 3.8)
        R(x - 1, hz - 6, x + 2, hz, 3.8)
    R(0, hz, W, H, .7); vx = W / 2                      # a chess board floor
    rows = [hz, hz + 7, hz + 17, hz + 30, H]
    for r in range(4):
        for c in range(-7, 8):
            if (r + c) % 2: continue
            f = lambda q, y: vx + q * (20 + (y - hz) * .75)
            P([(f(c, rows[r]), rows[r]), (f(c + 1, rows[r]), rows[r]), (f(c + 1, rows[r + 1]), rows[r + 1]), (f(c, rows[r + 1]), rows[r + 1])], 3.5)
    d.line((0, hz * S, W * S, hz * S), fill=v(6), width=S)
    a = np.asarray(im.resize((W, H), Image.BOX)).astype(float) / 17; a = np.round(a).astype(int); a[:2] = a[-2:] = 15; a[:, :2] = a[:, -2:] = 15; return a

# --- writing it all down
def head(h, w, rb): return struct.pack('>IHHhhhh', 0, rb, 0, 0, 0, h, w)
def grays(l):
    h, w = l.shape; rb = (w + 7) // 8 * 4; l = np.pad(l, ((0, 0), (0, rb * 2 - w)))
    return head(h, w, rb) + bytes((l[:, ::2] << 4 | l[:, 1::2]).astype(np.uint8).ravel())
def ones(m):
    h, w = m.shape; rb = (w + 31) // 32 * 4; return head(h, w, rb) + np.packbits(np.pad(m, ((0, 0), (0, rb * 8 - w))), axis=1).tobytes()
def hexs(b): h = b.hex().upper(); return '\n'.join('        "%s"' % h[i:i + 96] for i in range(0, len(h), 96))
total = 0; out = ["// Pictures and duels, made by tools/make_tiles.py from HollyGambit's fighters\n"]; number = 0
def pic(l, mask=False):
    global total, number
    b = (ones if mask else grays)(l); total += len(b); n = 'kGbPic%d' % number; number += 1; h, w = l.shape
    box = 'bounds: {left: 0, top: 0, right: %d, bottom: %d}' % (w, h)
    out.append("DefConst('%s, {\n    %s,\n    %s\n%s, '%s)}%s);\n" % (n, box, 'bits: MakeBinaryFromHex(' if mask else 'colorData: {bitdepth: 4, cbits: MakeBinaryFromHex(', hexs(b), 'bits' if mask else 'cbits', '' if mask else '}'))
    return n
def arr(name, l, note): out.append('// ' + note); out.append("DefConst('%s, [%s]);\n" % (name, ', '.join(('\n    ' if i % 8 == 0 else '') + x for i, x in enumerate(l))))
SIZES = (38, 32)
tiles = [tile(m, k, S, s) for S in SIZES for s in (LIGHT, DARK) for m in (0, 1) for k in range(6)]
minis = [mini(m, k) for m in (0, 1) for k in range(6)]; back = backdrop()
T = [pic(l) for l in tiles]; M = [pic(l) for l in minis]; B = pic(back); F = [pic(l) for l, m in pics]; K = [pic(m, True) for l, m in pics]
arr('kGbTiles', T, 'pawn to king of Sunforge, then Moonwood: on a light square, on a dark one; then both again, smaller')
arr('kGbMinis', M, 'the same twelve for the row of taken pieces')
arr('kGbFighters', F, 'what moves in a duel'); arr('kGbMasks', K, 'and what of it covers the background')
out.append("DefConst('kGbBackdrop, %s);\n" % B)
out.append("""// The duels: for Sunforge, then Moonwood, pawn takes pawn, pawn takes knight,
// knight takes pawn, knight takes knight.  Each step:
// attacker (picture, left, top), victim (the same), flash or puff (the same),
// sound, milliseconds.  Picture -1: nothing there""")
out.append("DefConst('kGbDuels, [\n%s]);\n" % ',\n'.join('    [' + ',\n     '.join('[%s]' % ', '.join(map(str, s)) for s in d) + ']' for d in duels))
table = lambda l: ',\n'.join('    [' + ',\n     '.join('[%s]' % ', '.join(map(str, s)) for s in d) + ']' for d in l)
out.append("// For all other captures: what each of the twelve does when it takes somebody.  The\n// victim is the number of a pose here, with the place of its feet")
out.append("DefConst('kGbAttacks, [\n%s]);\n" % table(attacks))
out.append("// The poses of Sunforge's pawn to queen as victims, then Moonwood's: picture, left and\n// top from the feet, for standing, on guard, hit, falling apart (5), and hit in the air")
out.append("DefConst('kGbVictims, [\n%s]);\n" % ',\n'.join('    [%s]' % ', '.join(map(str, v)) for v in victims))
open(HERE + '/src/tiles.ns', 'w').write('\n'.join(out))
print(number, 'pictures,', total, 'bytes;', len(pics), 'for the duels:', sum(len(grays(l)) + len(ones(m)) for l, m in pics), 'bytes; steps', [len(d) for d in duels], 'seconds', [sum(s[10] for s in d) / 1000 for d in duels + attacks])
if len(sys.argv) > 2:
    P = sys.argv[2]; I = lambda l: Image.fromarray((255 - l * 17).astype(np.uint8))
    im = Image.new('L', (12 * 38, 2 * 38 + 24), 255)
    for i in range(24): im.paste(I(tiles[i]), (i % 12 * 38, i // 12 * 38))
    for i in range(12): im.paste(I(minis[i]), (i * 22, 78))
    im.resize((im.width * 2, im.height * 2), 0).save(P + '/tiles.png')
    show = [(n, d) for n, d in enumerate(duels)]
    for a, d in enumerate(attacks):                     # the others with a victim each
        for k in (range(5) if '-all' in sys.argv else [(a % 6 * 2 + 3 + a // 6) % 5]):
            z = victims[(1 - a // 6) * 5 + k]; show.append(('%s-%s-%d' % (art.NAMES[a % 6], art.NAMES[k], a // 6), [s[:3] + ([z[s[3] * 3], s[4] + z[s[3] * 3 + 1], s[5] + z[s[3] * 3 + 2]] if s[3] >= 0 else s[3:6]) + s[6:] for s in d]))
    for n, d in show:
        fr = []
        for s in d:
            a = back.copy()
            for p, x, y in (s[3:6], s[:3], s[6:9]):
                if p < 0: continue
                L, M2 = pics[p]; h, w = L.shape; x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
                if x0 < x1 and y0 < y1: q = a[y0:y1, x0:x1]; z = slice(y0 - y, y1 - y), slice(x0 - x, x1 - x); q[M2[z]] = L[z][M2[z]]
            fr.append(I(a).resize((W * 2, H * 2), 0))
        fr[0].save(P + '/duel%s.gif' % n, save_all=True, append_images=fr[1:], duration=[s[10] for s in d], loop=0)
        pick = [5 + (len(d) - 9) * i // 15 for i in range(16)]; sheet = Image.new('L', (4 * W, 4 * H), 255)
        for i, j in enumerate(pick): sheet.paste(fr[min(j, len(fr) - 1)].resize((W, H), 0), (i % 4 * W, i // 4 * H))
        sheet.save(P + '/duel%s.png' % n)
