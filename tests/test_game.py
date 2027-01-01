"""Plays NewtonGambit in the simulated Newton.       (needs python-chess and Pillow,
and engine/host.so, made by python3 engine/build.py -host)

    python3 tests/test_game.py [-p] [folder for pictures]

-p tests NewtonGambit.pkg instead of the source."""
import re, sys, random, textwrap
import chess, newton
from newton import *
if '-p' in sys.argv: sys.argv.remove('-p'); newton.PKG = os.path.join(HERE, '..', 'NewtonGambit.pkg')
VERSION = re.search(r'kGbVersion, "(.*?)"', open(os.path.join(HERE, '..', 'src', 'views.ns')).read()).group(1)
PICS = sys.argv[1] if len(sys.argv) > 1 else None; rng = random.Random(3)
def ok(n): e = [x for x in getattr(n.ip, 'errors', []) if x not in getattr(n, 'expected', ())]; assert not e, e
def send(n, m, *a): return n.ip.send(n.base, m, list(a))
def G(n, k): return n.v('g').get(sym(k))
def phase(n): return str(n.v('gPhase'))
def text(n, k): return n.v('views')[sym(k)][sym('text')]
def shot(n, f):
    if PICS: n.shot('%s/%s.png' % (PICS, f))
SQ = lambda q: 21 + q % 8 + q // 8 * 10                 # python-chess's square to ours
def code(m, board):
    what = 1 if board.piece_type_at(m.from_square) == 1 and abs(m.from_square - m.to_square) == 16 else 2 if board.is_en_passant(m) else \
        3 if board.is_kingside_castling(m) else 4 if board.is_queenside_castling(m) else 0
    return SQ(m.from_square) + SQ(m.to_square) * 128 + (m.promotion or 0) * 16384 + what * 131072
def same(n, board):
    """the Newton's game and python-chess's agree"""
    b = G(n, 'b'); pm = board.piece_map()
    for q in range(64): p = pm.get(q); assert b[SQ(q)] == (p.piece_type + (0 if p.color else 6) if p else 0)
    assert all(b[i] == -1 for i in range(120) if not (20 < i < 99 and 1 <= i % 10 <= 8))
    assert G(n, 'side') == (0 if board.turn else 1); assert list(G(n, 'kings')) == [SQ(board.king(True)), SQ(board.king(False))]
    L = list(n.v('gLegal')); assert len(set(L)) == len(L) and set(L) == {code(m, board) for m in board.legal_moves}, board.fen()
    assert bool(n.v('gCheck')) == board.is_check()
def over(board):
    o = board.outcome(claim_draw=False)
    minor = [p for p in board.piece_map().values() if p.piece_type != 6]
    few = len(minor) < 2 and all(p.piece_type in (2, 3) for p in minor)
    if board.is_checkmate(): return 1 if board.turn else 0
    if board.is_stalemate() or few or board.halfmove_clock >= 100 or board.is_repetition(3): return 2
    return None
def setup(n, fen):
    board = chess.Board(fen); g = n.v('g'); b = g[sym('b')]
    for q in range(64): p = board.piece_at(q); b[SQ(q)] = p.piece_type + (0 if p.color else 6) if p else 0
    g[sym('side')] = 0 if board.turn else 1; g[sym('kings')][:] = [SQ(board.king(True)), SQ(board.king(False))]
    g[sym('castle')] = sum(v for v, f in ((1, board.has_kingside_castling_rights(True)), (2, board.has_queenside_castling_rights(True)), (4, board.has_kingside_castling_rights(False)), (8, board.has_queenside_castling_rights(False))) if f)
    g[sym('passant')] = SQ(board.ep_square) if board.ep_square is not None else 0; g[sym('half')] = 0; del g[sym('hist')][:]
    send(n, 'Resume'); ok(n); return board

# --- the rules, against python-chess: known hard positions, all moves to a depth, each undone again
n = Newton(seed=1); ok(n); n.click('New'); n.pick('Two')
def walk(n, board, depth):
    send(n, 'Judge'); same(n, board)
    if not depth: return 1
    total = 0
    for m in list(board.legal_moves):
        send(n, 'Make', code(m, board)); board.push(m); total += walk(n, board, depth - 1); board.pop(); send(n, 'Unmake')
    send(n, 'Judge'); same(n, board); return total
COUNTS = ((chess.STARTING_FEN, 2, 400), ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1', 2, 2039),
        ('8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1', 3, 2812), ('r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1', 2, 264),
        ('rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8', 2, 1486))
for fen, depth, count in COUNTS:
    board = setup(n, fen); assert walk(n, board, depth) == count
print('rules agree with python-chess')

# --- whole games with the pen
def tap(n, sq):
    c, r = sq % 10 - 1, sq // 10 - 2
    if n.v('gTurned'): c = 7 - c
    else: r = 7 - r
    s = send(n, 'Layout')[sym('cell')]; n.touch('board', c * s + s // 2, r * s + s // 2); ok(n)
def finish(n):
    while phase(n) == 'duel': n.run(50); ok(n)
def play(n, board, m, skip=False):
    f, t = SQ(m.from_square), SQ(m.to_square); k = board.piece_type_at(m.from_square); v = board.piece_type_at(m.to_square); who = 0 if board.turn else 1
    tap(n, f); assert n.v('gSel') == f and {x // 128 % 128 for x in n.v('gMarks')} == {SQ(x.to_square) for x in board.legal_moves if x.from_square == m.from_square}
    tap(n, t)
    if m.promotion: assert n.popup[0] == ['Queen', 'Rook', 'Bishop', 'Knight']; n.pick(['', '', 'Knight', 'Bishop', 'Rook', 'Queen'][m.promotion])
    if board.is_en_passant(m): v = 1
    board.push(m); duel = v is not None and not n.v('gDuelsOff'); assert (phase(n) == 'duel') == duel
    if duel:
        assert text(n, 'status') == 'A duel!' and 'takes' in text(n, 'message')
        C = lambda x: n.v(x) if newton.PKG else n.ip.g[x.lower()]; d = n.v('gDuel')
        if k < 3 and v < 3: assert d[sym('steps')] is C('kGbDuels')[who * 4 + (k - 1) * 2 + v - 1] and d[sym('poses')] is None
        else: assert d[sym('steps')] is C('kGbAttacks')[who * 6 + k - 1] and d[sym('poses')] is C('kGbVictims')[(1 - who) * 5 + v - 1]
        if skip: n.run(rng.randrange(3000)); tap(n, 55) if phase(n) == 'duel' else None; assert phase(n) != 'duel'
        else: finish(n)
    ok(n); same(n, board); w = over(board); assert G(n, 'winner') == w and phase(n) == ('play' if w is None else 'over'), (board.fen(), w, G(n, 'winner'))
ends = {}; duels = 0
n = Newton(seed=2); n.rate = 10 ** 9
for q in range(12):
    n.click('New'); n.pick('Two'); board = chess.Board()
    if q % 3 == 2: n.click('Turn')
    while over(board) is None and len(board.move_stack) < 400:
        L = list(board.legal_moves); d = [m for m in L if board.is_capture(m) and not (board.piece_type_at(m.from_square) in (1, 2) and board.piece_type_at(m.to_square) in (1, 2))]; x = [m for m in L if board.is_capture(m)]
        m = rng.choice(d if d and rng.random() < .7 else (x if x and rng.random() < .5 else L)); duels += m in x; play(n, board, m, skip=rng.random() < .7)
        if rng.random() < .05: n.click('Undo'); board.pop(); same(n, board); assert G(n, 'winner') is None
    e = text(n, 'message').split('. ', 1)[1] if G(n, 'winner') is not None else 'stopped'; ends[G(n, 'why')] = ends.get(G(n, 'why'), 0) + 1
    if q == 0:
        shot(n, 'over')
        while board.move_stack: n.click('Undo'); board.pop(); same(n, board)                  # all the way back
        n.click('Undo'); assert 'nothing to take back' in text(n, 'message')
print('games played;', duels, 'duels; ends:', ends)

# --- the endings and the special moves
def moves(fen, *l):
    board = setup(n, fen)
    for u in l: play(n, board, chess.Move.from_uci(u))
    return text(n, 'message')
n.click('New'); n.pick('Two')
t = moves(chess.STARTING_FEN, 'f2f3', 'e7e5', 'g2g4', 'd8h4'); assert 'Checkmate!' in t and text(n, 'status') == 'Moonwood wins!'; shot(n, 'mate')
assert 'Stalemate' in moves('7k/8/5KQ1/8/8/8/8/8 w - - 0 1', 'g6f7') and text(n, 'status') == 'A draw'
assert 'enough' in moves('7k/6p1/8/5N2/8/8/8/K7 w - - 0 1', 'f5g7')
assert 'third time' in moves(chess.STARTING_FEN, *['g1f3', 'g8f6', 'f3g1', 'f6g8'] * 2)
board = setup(n, '7k/8/5K2/8/8/8/8/R7 w - - 0 1'); n.v('g')[sym('half')] = 99; board.halfmove_clock = 99; play(n, board, chess.Move.from_uci('a1b1')); assert 'Fifty' in text(n, 'message')
assert "castles on the king's side" in moves('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1', 'e1g1') and "queen's" in moves('r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1', 'e8c8')
assert 'in passing' in moves('4k3/8/8/8/4p3/8/3P4/4K3 w - - 0 1', 'd2d4', 'e4d3')
for p in 'qrbn': assert 'becomes a' in moves('1n2k3/P7/8/8/8/8/8/4K3 w - - 0 1', 'a7b8' + p)
n.click('Undo'); tap(n, 81); tap(n, 91); n.ip.send(n.popup[1], 'pickCancelledScript', []); n.popup = None; assert phase(n) == 'play' and G(n, 'b')[81] == 1    # not promoting after all

# --- a duel: its steps, what a slow Newton does, skipping, closing in the middle, no memory
def start(n): n.click('New'); n.pick('Two'); board = setup(n, 'rnbqkbnr/ppp1pppp/8/3p4/8/2N5/PPPPPPPP/R1BQKBNR w KQkq - 0 1'); tap(n, 43); tap(n, 64); assert phase(n) == 'duel'; return board
steps = n.v('kGbDuels')[2] if newton.PKG else n.ip.g['kgbduels'][2]
for rate in (10 ** 9, 20000):
    n = Newton(seed=3); n.rate = rate; start(n); n.tiles.clear(); t = n.ms(); finish(n); assert len(n.tiles) == len(steps)
    print('a duel at %d codes a second: %.1f s, planned %.1f' % (rate, (n.ms() - t) / 1000, sum(s[10] for s in steps) / 1000))
assert G(n, 'b')[64] == 2 and G(n, 'b')[43] == 0 and G(n, 'hist')[0][2] == 7
send(n, 'ShowPages', 'x', Arr([send(n, 'AboutText')])); assert 'ms to draw' in n.v('gPageView')[sym('text')] and VERSION in n.v('gPageView')[sym('text')]; n.click('OK', n.v('gTextSlip'))
start(n); n.run(900); shot(n, 'duel'); tk = n.v('gToken'); tap(n, 55); assert phase(n) == 'play' and n.v('gToken') != tk; c = len(n.tiles); n.run(5000); assert len(n.tiles) == c
start(n); n.run(500); n.click('Undo'); assert phase(n) == 'play' and G(n, 'b')[43] == 2
start(n); n.run(500); p = n.prefs; n.close(n.base); n.run(5000); ok(n); n = Newton(seed=3, prefs=p); assert phase(n) == 'play' and G(n, 'b')[64] == 2 and G(n, 'side') == 1
n.click('New'); n.pick('Two'); setup(n, 'rnbqkbnr/ppp1pppp/8/3p4/8/2N5/PPPPPPPP/R1BQKBNR w KQkq - 0 1'); tap(n, 43); n.nomemory = True
send(n, 'Tap', 64); assert n.ip.errors == ['no memory'] and phase(n) == 'play' and G(n, 'side') == 1; n.ip.errors.clear(); n.nomemory = False
seen = set()
for a in range(12):                                     # every duel there is; only watching changes nothing
    for v in range(5):
        b = list(G(n, 'b')); n.click('New'); n.pick('Watch'); assert len(n.popup[0]) == 12; A = n.popup[0][a]; n.pick(A); assert len(n.popup[0]) == 5; V = n.popup[0][v]; n.pick(V)
        assert phase(n) == 'duel' and text(n, 'message') == '%s takes %s.' % (A, V) and a // 6 != ['Tinder', 'Spurgear', 'Lamplighter', 'Old Boiler', 'Dynamo Queen', 'Acorn Scout'].index(V if V in ('Tinder', 'Spurgear', 'Lamplighter', 'Old Boiler', 'Dynamo Queen') else 'Acorn Scout') // 5
        n.tiles.clear(); k = len(n.v('gDuel')[sym('steps')]); finish(n); assert list(G(n, 'b')) == b and phase(n) == 'play' and len(n.tiles) == k, (A, V, k, len(n.tiles))
        for T in n.tiles: seen |= {id(q[1]) for q in T}; assert all(-200 < q[2] < 230 and -220 < q[3] < 160 for q in T), T
L = n.v('kGbFighters') if newton.PKG else n.ip.g['kgbfighters']; print('pictures never seen:', [i for i, p in enumerate(L) if id(p) not in seen], 'of', len(L))

# --- against the Newton: whole games at every level, hints, undo, leaving while it thinks, little memory
def wait(n, limit=14000):
    a = n.ms()
    while phase(n) in ('think', 'duel'): n.run(10); assert n.ms() - a < limit + 6000
    ok(n); return n.ms() - a
def board_of(n):
    b = chess.Board()
    for q in G(n, 'hist'): m = q[0]; u = chess.Move((m % 128 % 10 - 1) + (m % 128 // 10 - 2) * 8, (m // 128 % 128 % 10 - 1) + (m // 128 % 128 // 10 - 2) * 8, m // 16384 % 8 or None); assert u in b.legal_moves; b.push(u)
    return b
n = Newton(seed=12); n.rate = 10 ** 9; results = {}; assert phase(n) == 'play' and G(n, 'level') == 0 and G(n, 'human') == 0
for q, level in enumerate(('Easy', 'Medium', 'Hard', 'Expert')):
    n.power = (3000, 20000, 20000, 50000)[q]; n.click('New'); assert len(n.popup[0]) == 6; n.pick(level); me = G(n, 'human'); assert me == 1 - q % 2 and bool(n.v('gTurned')) == (me == 1) and n.v('gShown') is None; longest = 0
    if me == 1: assert phase(n) == 'think' and text(n, 'status') == level + ': thinking...'
    for turn in range(60):
        longest = max(longest, wait(n)); b = board_of(n); same(n, b)
        if G(n, 'winner') is not None: break
        assert (0 if b.turn else 1) == me and text(n, 'status').startswith('Your move')
        if turn == 5:
            k = len(G(n, 'hist')); n.click('Undo'); wait(n); assert len(G(n, 'hist')) == k - 2 and G(n, 'side') == me; b = board_of(n)
        if turn == 7:
            n.click('Hint'); assert 'hint' in text(n, 'status'); tap(n, 44); assert phase(n) == 'think'; wait(n); m = n.v('gMarks')[0]; assert m in n.v('gLegal') and n.v('gSel') == m % 128 and text(n, 'message').startswith('Hint: '); shot(n, 'hint'); tap(n, m // 128 % 128); assert len(G(n, 'hist')) % 2 != len(b.move_stack) % 2 or phase(n) == 'think'; continue
        m = rng.choice(list(b.legal_moves)); tap(n, SQ(m.from_square)); tap(n, SQ(m.to_square))
        if m.promotion: n.pick(['', '', 'Knight', 'Bishop', 'Rook', 'Queen'][m.promotion])
        if turn == 3: n.run(30); n.click('Undo'); wait(n); assert G(n, 'side') == me
    results[level] = (G(n, 'winner') == 1 - me, turn, '%.1f s' % (longest / 1000)); shot(n, 'level%d' % q)
print('against random moves (won, turns, longest wait with duels):', results); assert all(r[0] for r in results.values())
n.click('New'); n.pick('Expert'); me = G(n, 'human')
if me == 0: tap(n, 35); tap(n, 55)
n.run(500); assert phase(n) == 'think'; p = n.prefs; n.close(n.base); c = len(n.slices); n.run(20000); assert len(n.slices) == c; n = Newton(seed=13, prefs=p); n.rate = 10 ** 9; assert phase(n) == 'think'; wait(n); assert phase(n) == 'play'
n.click('New'); n.pick('Watch'); n.pick('Antler'); n.pick('Dynamo'); wait(n); assert phase(n) == 'play'
assert 'positions a second' in send(n, 'AboutText') and 'Free memory: 283K.' in send(n, 'AboutText')
for room in (30000, 0):                                 # a smaller table, and no engine at all
    n = Newton(seed=14); n.rate = 10 ** 9; n.room = room; n.expected = ['no memory']; n.click('New'); n.pick('Hard')
    if G(n, 'human') == 0: tap(n, 35); tap(n, 55)
    wait(n); assert len(G(n, 'hist')) >= 1 and phase(n) == 'play'; same(n, board_of(n)); n.click('Hint'); wait(n) if room else None; assert ('No hint' in text(n, 'message')) == (room == 0)
n = Newton(seed=15); n.broken = True; n.expected = ["it can't run here"]; tap(n, 35); tap(n, 55); n.run(100); assert phase(n) == 'play' and len(G(n, 'hist')) == 2
print('computer player tested')

# --- prefs, help, two sizes of screen, nothing overlapping
info = next(k for k in n.base[sym('kids')] if n.ip.lookup(k, sym('DoInfoHelp'), False)[1])
n.ip.send(info, 'DoInfoPrefs', []); n.v('gSoundBox')[sym('viewValue')] = None; n.v('gDuelBox')[sym('viewValue')] = None; n.click('OK', n.v('gPrefsSlip')); assert n.v('gSoundOff') and n.v('gDuelsOff')
c = n.sounds; n.click('New'); n.pick('Two'); board = setup(n, 'rnbqkbnr/ppp1pppp/8/3p4/8/2N5/PPPPPPPP/R1BQKBNR w KQkq - 0 1'); play(n, board, chess.Move.from_uci('c3d5')); assert n.sounds == c and 'takes Acorn Scout (pawn) on d5' in text(n, 'message')
n.ip.send(info, 'DoInfoHelp', []); pages = 0
while n.v('gTextSlip'):
    t = n.v('gPageView')[sym('text')].replace('\r', '\n'); pages += 1; lines = sum(max(1, len(textwrap.wrap(l, 50))) for l in t.split('\n')); assert lines <= 15, (lines, t)
    n.click('Next' if pages < 2 else 'OK', n.v('gTextSlip'))
n.ip.send(info, 'DoInfoAbout', []); n.click('OK', n.v('gTextSlip'))
for w, h in ((320, 434), (320, 480), (290, 480), (480, 274), (434, 320), (480, 290)):
    n = Newton(w, h, seed=5); L = send(n, 'Layout'); q = [[b[sym(k)] for k in ('left', 'top', 'right', 'bottom')] for b in list(L[sym('btns')]) + [L[sym(k)] for k in ('status', 'board', 'tray', 'message')]]
    q += [[L[sym('infoLeft')], L[sym('bottomTop')], L[sym('infoLeft')] + 18, L[sym('bottomTop')] + 16], [w - 22, h - 24, w - 6, h - 6]]
    for i, a in enumerate(q):
        assert 0 <= a[0] < a[2] <= w and 0 <= a[1] < a[3] <= h, (w, h, i, a)
        for j, b in enumerate(q[:i]): assert a[0] >= b[2] or b[0] >= a[2] or a[1] >= b[3] or b[1] >= a[3], (w, h, i, j, a, b)
    tap(n, 32); shot(n, 'board%d' % w); tap(n, 52)
ok(n); print('all done')
