"""The computer player outside the Newton: as compiled for this computer (Host) and the
Newton's own ARM code on an emulated processor (Arm, needs unicorn)."""
import ctypes, os, chess
HERE = os.path.dirname(os.path.abspath(__file__)); lib = ctypes.CDLL(os.path.join(HERE, '..', 'engine', 'host.so'))
SQ = lambda q: 21 + q % 8 + q // 8 * 10; BACK = lambda s: s % 10 - 1 + (s // 10 - 2) * 8
def talk(work, board, depth, whim=0, seed=0, bits=11):
    """what NewtonScript writes; board's reversible moves are passed on as moves"""
    b = board.copy(); moves = []
    while b.move_stack and len(moves) < 100 and b.halfmove_clock > 0: m = b.pop(); moves.insert(0, m)
    c = sum(v for v, f in ((1, b.has_kingside_castling_rights(True)), (2, b.has_queenside_castling_rights(True)), (4, b.has_kingside_castling_rights(False)), (8, b.has_queenside_castling_rights(False))) if f)
    work[0:12] = bytes([1, 0 if b.turn else 1, c, SQ(b.ep_square) if b.ep_square is not None else 0, b.halfmove_clock, depth, whim, len(moves)]) + seed.to_bytes(4, 'big')
    l = [255] * 120
    for q in range(64): p = b.piece_at(q); l[SQ(q)] = p.piece_type + (0 if p.color else 6) if p else 0
    work[12:132] = bytes(l); work[132:332] = bytes(x for m in moves for x in (SQ(m.from_square), SQ(m.to_square))).ljust(200, b'\0'); work[342] = bits
def heard(work):
    f, t, p, d = work[332:336]; return (chess.Move(BACK(f), BACK(t), p or None) if f else None), (work[336] << 8 | work[337]) - 32768, d, int.from_bytes(bytes(work[338:342]), 'big')
class Host:
    def __init__(s, bits=11): s.size = lib.size(bits); s.work = (ctypes.c_ubyte * s.size)(); s.bits = bits
    def start(s, *a, **k): w = bytearray(s.work); talk(w, *a, bits=s.bits, **k); s.work[:] = w
    def go(s, nodes): return lib.think(s.work, nodes)
    def think(s, board, depth, nodes=10 ** 9, **k): s.start(board, depth, **k); s.go(nodes); return heard(s.work)
class Arm:
    """as Newton OS 2.1 calls it: what it is given by reference, big-endian"""
    def __init__(s, bits=11):
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
        from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP, UC_ARM_REG_LR
        s.r = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP, UC_ARM_REG_LR); s.size = lib.size(bits); s.bits = bits; s.work = bytearray(s.size)
        u = s.u = Uc(UC_ARCH_ARM, UC_MODE_ARM | UC_MODE_BIG_ENDIAN); code = open(os.path.join(HERE, '..', 'engine', 'engine.bin'), 'rb').read()
        s.at = 0x20000008 + 12; u.mem_map(0x20000000, 0x10000); u.mem_write(s.at, code); u.mem_map(0x01800000, 0x1000)
        s.data = 0x50000008 + 12; u.mem_map(0x50000000, (s.size + 0x2000) & ~0xfff); u.mem_map(0x60000000, 0x10000)
        w = lambda a, v: u.mem_write(a, v.to_bytes(4, 'big')); s.w = w
        u.mem_write(0x01800828, bytes.fromhex('E1A0F00E'))                          # BinaryData: back with what the hook puts in r0
        u.hook_add(UC_HOOK_CODE, lambda u, a, n, x: u.reg_write(UC_ARM_REG_R0, s.data) if u.reg_read(UC_ARM_REG_R0) == 0x50000009 else 1 / 0, begin=0x01800828, end=0x01800828)
        def wrote(u, kind, a, n, v, x): s.low = min(s.low, a) if a >= 0x60000000 else s.low; assert a >= 0x60000000 or s.data <= a <= s.data + s.size - n, hex(a)
        s.low = 1 << 32; u.hook_add(UC_HOOK_MEM_WRITE, wrote); s.steps = 0
    def start(s, *a, **k): talk(s.work, *a, bits=s.bits, **k); s.u.mem_write(s.data, bytes(s.work))
    def go(s, nodes):
        b = 0x60000000
        for i, v in enumerate((2, 0x50000009, nodes << 2)): s.w(b + 16 * i, b + 16 * i + 8); s.w(b + 16 * i + 8, v & 0xffffffff)
        for reg, v in zip(s.r, (b, b + 16, b + 32, 0x6000f000, 0x20000000)): s.u.reg_write(reg, v)
        s.u.emu_start(s.at, 0x20000000); s.work[:] = s.u.mem_read(s.data, s.size); return s.u.reg_read(s.r[0]) >> 2
    def think(s, board, depth, nodes=10 ** 7, **k): s.start(board, depth, **k); s.go(nodes); return heard(s.work)
