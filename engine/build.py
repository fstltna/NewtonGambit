#!/usr/bin/env python3
"""Compiles the computer player for the Newton and writes src/engine.ns.

    python3 engine/build.py          (needs arm-none-eabi-gcc: Debian's gcc-arm-none-eabi)

Also makes engine/host.so, the same for this computer, which the tests use.
The piece values and squares are HollyGambit's."""
import os, random, re, subprocess, sys, struct
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here); out = os.environ.get('TMPDIR', '/tmp') + '/gambit-engine'
L = lambda s: [int(x) for x in s.replace('\n', ' ').split()]
VALUE = [0, 100, 320, 330, 500, 900, 0]
PAWN = L('0 0 0 0 0 0 0 0  50 50 50 50 50 50 50 50  12 14 20 30 30 20 14 12  6 6 12 26 26 12 6 6  0 2 8 24 24 2 2 0  5 -3 -6 2 2 -8 -3 5  5 10 10 -22 -22 12 12 5  0 0 0 0 0 0 0 0')
KNIGHT = L('-50 -40 -30 -30 -30 -30 -40 -50  -40 -20 0 0 0 0 -20 -40  -30 0 12 15 15 12 0 -30  -30 5 15 20 20 15 5 -30  -30 0 15 20 20 15 0 -30  -30 5 12 14 14 12 5 -30  -40 -20 0 5 5 0 -20 -40  -50 -36 -30 -30 -30 -30 -36 -50')
BISHOP = L('-20 -10 -10 -10 -10 -10 -10 -20  -10 0 0 0 0 0 0 -10  -10 0 5 10 10 5 0 -10  -10 5 5 10 10 5 5 -10  -10 2 12 10 10 12 2 -10  -10 10 8 8 8 8 10 -10  -10 8 0 4 4 0 8 -10  -20 -10 -12 -10 -10 -12 -10 -20')
ROOK = L('0 0 0 0 0 0 0 0  10 15 15 15 15 15 15 10  -4 0 0 0 0 0 0 -4  -4 0 0 0 0 0 0 -4  -4 0 0 0 0 0 0 -4  -4 0 0 0 0 0 0 -4  -4 0 0 2 2 0 0 -4  -2 0 4 8 8 5 0 -2')
QUEEN = L('-20 -10 -10 -5 -5 -10 -10 -20  -10 0 0 0 0 0 0 -10  -10 0 5 5 5 5 0 -10  -5 0 5 5 5 5 0 -5  -5 0 5 5 5 5 0 -5  -10 2 4 4 4 4 0 -10  -10 0 2 3 2 0 0 -10  -20 -10 -10 0 -5 -10 -10 -20')
KING = L('-30 -40 -40 -50 -50 -40 -40 -30  -30 -40 -40 -50 -50 -40 -40 -30  -30 -40 -40 -50 -50 -40 -40 -30  -30 -40 -40 -50 -50 -40 -40 -30  -20 -30 -30 -40 -40 -30 -30 -20  -12 -20 -24 -26 -26 -24 -20 -12  14 14 -6 -12 -12 -6 14 14  18 30 12 -4 0 8 32 20')
MIDDLE = [round(34 - 14 * max(abs(f - 3.5), abs(r - 3.5)) - 4 * min(abs(f - 3.5), abs(r - 3.5))) for r in range(8) for f in range(8)]
squares = [PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING]; rng = random.Random(1859); key = lambda: rng.getrandbits(32)
worth, keys, late = [0] * (13 * 80), [0] * (13 * 80), [0] * 80; filed, ranked, keep = [0] * 120, [0] * 120, [15] * 80
for r in range(8):
    for f in range(8):
        i = r * 10 + f + 1; filed[i + 20] = f; ranked[i + 20] = r
        for k in range(1, 7):
            worth[k * 80 + i] = VALUE[k] + squares[k - 1][(7 - r) * 8 + f]; worth[(k + 6) * 80 + i] = -VALUE[k] - squares[k - 1][r * 8 + f]
            keys[k * 80 + i] = key(); keys[(k + 6) * 80 + i] = key()
        keys[i] = key()                                                                             # (a pawn that can be taken in passing)
        late[i] = MIDDLE[r * 8 + f] - KING[(7 - r) * 8 + f]                                         # instead of the worth above
for sq, k in ((25, 12), (28, 14), (21, 13), (95, 3), (98, 11), (91, 7)): keep[sq - 20] = k
# the late king's square of Moonwood is seen from the other side
late2 = [MIDDLE[r * 8 + f] - KING[r * 8 + f] if 0 < f + 1 < 9 else 0 for r in range(8) for f in range(-1, 9)]
def arr(t, n, l): return 'static const %s %s[%d] = {%s};\n' % (t, n, len(l), ', '.join(str(x) + ('u' if t == 'unsigned int' else '') for x in l))
h = '/* made by build.py */\n' + arr('int', 'KNIGHTDIR', [21, 19, 12, 8, -21, -19, -12, -8]) + arr('int', 'KINGDIR', [1, -1, 10, -10, 11, 9, -11, -9]) + arr('int', 'VALUE', VALUE) \
    + arr('int', 'HEAVY', [0, 0, 320, 330, 500, 900, 0, 0, 320, 330, 500, 900, 0]) + arr('int', 'WORTH', worth) + arr('unsigned int', 'KEY', keys) + arr('unsigned int', 'CASTLEKEY', [key() for _ in range(16)]) \
    + '#define SIDEKEY %du\n' % key() + arr('unsigned char', 'KEEP', keep) + arr('unsigned char', 'FILEOF', filed) + arr('unsigned char', 'RANKOF', ranked) + arr('int', 'PASSED', [0, 4, 8, 16, 30, 50, 80, 0]) \
    + arr('int', 'LATEKING', late) + arr('int', 'LATEKING2', late2)
os.makedirs(out, exist_ok=True); open(out + '/tables.h', 'w').write(h)
subprocess.run(['gcc', '-O2', '-shared', '-fPIC', '-Wall', '-Wno-parentheses', '-I', out, here + '/engine.c', '-o', here + '/host.so'], check=True)
if '-host' in sys.argv: sys.exit()
open(out + '/link.ld', 'w').write('SECTIONS { . = 0; .text : { *(.first*) *(.text*) *(.rodata*) } .rest : { *(.data*) *(.bss*) *(.got*) } /DISCARD/ : { *(.ARM*) *(.comment*) } }\n')
g = 'arm-none-eabi-'
subprocess.run([g + 'gcc', '-O2', '-march=armv4', '-marm', '-mbig-endian', '-mfloat-abi=soft', '-fPIC', '-ffreestanding', '-fvisibility=hidden', '-fno-tree-loop-distribute-patterns', '-fno-tree-vectorize',
    '-fno-jump-tables', '-fno-store-merging', '-fno-exceptions', '-nostdlib', '-Wl,-EB,--no-warn-rwx-segments,-T,' + out + '/link.ld', '-Wall', '-Wno-parentheses', '-Wno-unused', '-I', out, here + '/engine.c', '-o', out + '/engine.elf'], check=True)
head = subprocess.run([g + 'objdump', '-h', out + '/engine.elf'], capture_output=True, text=True).stdout
assert not re.search(r'\.rest\s+0*[1-9a-f]', head), 'it must not have variables\n' + head
code = subprocess.run([g + 'objdump', '-d', out + '/engine.elf'], capture_output=True, text=True).stdout
bad = [l for l in code.split('\n') if re.search(r'\t(ldrs?h|strh|ldrsb|bx|blx|clz|ldrd|strd|movw|movt)\w*\t', l)]; assert not bad, bad[:5]
subprocess.run([g + 'objcopy', '-O', 'binary', '-j', '.text', out + '/engine.elf', here + '/engine.bin'], check=True)
b = open(here + '/engine.bin', 'rb').read(); b += bytes(-len(b) % 4); open(here + '/engine.bin', 'wb').write(b)
x = b.hex().upper()
open(root + '/src/engine.ns', 'w').write("// The computer player: engine/engine.c, compiled for the Newton by engine/build.py\n\n"
    "DefConst('kGbEngine, {\n    class: 'BinCFunction,\n    numArgs: 2,\n    offset: 0,\n    code: MakeBinaryFromHex(\n%s, 'nativeModule)\n});\n" % '\n'.join('        "%s"' % x[i:i + 96] for i in range(0, len(x), 96)))
print('engine', len(b), 'bytes')
