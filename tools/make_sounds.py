"""Writes the sounds as NewtonScript constants (unsigned 8-bit samples).   python3 tools/make_sounds.py > src/sounds.ns"""
import math, random
RATE = 11013.215; w = 2 * math.pi / RATE; rng = random.Random(4)
def const(name, v):
    v = bytes(max(0, min(255, int(128 + x))) for x in v); v += b'\x80' * (-len(v) % 4); h = v.hex().upper()
    return ("DefConst('%s, {\n    sndFrameType: 'simpleSound,\n    samples: MakeBinaryFromHex(\n%s, 'samples),\n"
            "    samplingRate: 11013.215,\n    dataType: 1,\n    compressionType: 0\n});\n\n") % (name, '\n'.join('    "%s"' % h[i:i + 96] for i in range(0, len(h), 96)))
def tone(notes, n, amp=90):
    return [amp * min(1, i / 40) * (1 - i / n) ** 1.5 * (math.sin(i * w * f) + .3 * math.sin(i * w * f * 3) * (1 - i / n) ** 4) / 1.2 for f in notes for i in range(n)]
def thud(n, f, amp): return [amp * (1 - i / n) ** 2 * math.sin(i * w * f * (1 - .3 * i / n)) for i in range(n)]
def noise(n, amp, soft):
    x = 0; out = []
    for i in range(n): x += (rng.uniform(-1, 1) - x) * soft; out.append(amp * x * (1 - i / n) ** 2)
    return out
def mix(a, b): return [(a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) for i in range(max(len(a), len(b)))]
ring = [70 * (1 - i / 2600) ** 3 * (math.sin(i * w * 1870) + math.sin(i * w * 2710) * .7 + math.sin(i * w * 3390) * .4) / 1.6 for i in range(2600)]
print('// Sounds, made by tools/make_sounds.py\n')
print(const('kGbStepSnd', thud(700, 240, 70)), end='')
print(const('kGbLeapSnd', [75 * math.sin(math.pi * i / 2400) * math.sin(w * (260 * i + .11 * i * i)) for i in range(2400)]), end='')
print(const('kGbClashSnd', mix(ring, noise(700, 110, .8))), end='')
print(const('kGbJabSnd', mix(thud(500, 420, 60), noise(260, 90, .9))), end='')
print(const('kGbGearsSnd', [x for f in (520, 430, 610, 350, 290, 220) for x in mix(thud(620, f, 75), noise(300, 80, .9))]), end='')
print(const('kGbLeavesSnd', [x for a in (100, 130, 90, 70, 50) for x in noise(800, a, .45)]), end='')
print(const('kGbBeamSnd', [60 * (1 - i / 3800) * math.sin(i * w * 620 + 5 * math.sin(i * w * 23)) for i in range(3800)]), end='')
print(const('kGbSlamSnd', mix(thud(2400, 95, 120), noise(1500, 120, .3))), end='')
print(const('kGbStormSnd', mix(noise(2600, 130, .6), [50 * (1 - i / 2600) * (1 if math.sin(i * w * 70) > 0 else -1) for i in range(2600)])), end='')
print(const('kGbWhackSnd', mix(thud(1300, 190, 120), noise(500, 120, .9)) + [55 * (1 - i / 2200) * math.sin(w * (500 * i + .16 * i * i)) for i in range(2200)]), end='')
print(const('kGbTwinkleSnd', tone((1568, 2093, 2637), 700, 60)), end='')
print(const('kGbWinSnd', tone((523.25, 659.26, 783.99, 1046.5), 1500)), end='')
print(const('kGbDrawSnd', tone((440, 392), 1900)), end='')
