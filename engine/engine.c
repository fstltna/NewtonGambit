/* NewtonGambit's computer player.  (C) 2026 Marisa Giancarla, GPL v3.

   Compiled for the StrongARM of the MessagePad 2000/2100 and put in the
   package as a function that NewtonScript calls (see build.py).  It thinks for
   as many positions as it is told, answers 0 for "not ready" or 1 for "done",
   and goes on from there at the next call.  So it can't use recursion: what a
   recursive search keeps on the stack is in frames.  All of its memory is one
   binary object from NewtonScript, whose first bytes are for talking to it.

   Code in a package has no variables of its own, no library, and should not
   read or write half words.  The board is the one the game has: 10 squares
   wide, a1 = 21, h8 = 98, pieces 1 to 6 and 7 to 12. */
#include "tables.h"
typedef unsigned char byte;
typedef unsigned int word;
enum { PLIES = 40, MOVES = 1000, INF = 30000, MATE = 29000, FOUND = 28000 };
enum { ENTER, NEXT, CHILD, NULLED };
enum { PAWN = 1, KNIGHT, BISHOP, ROOK, QUEEN, KING };

/* what NewtonScript writes and reads, a byte at a time */
typedef struct {
    byte start;             /*  0: 1 for a new search */
    byte side, castle, passant, half;
    byte depth;             /*  5: how far to look at most */
    byte whim;              /*  6: how far chance may lead it, in hundredths of a pawn */
    byte played;            /*  7: how many moves follow */
    byte seed[4];           /*  8 */
    byte board[120];        /* 12: before those moves */
    byte moves[200];        /* 132: from, to */
    byte from, to, promo;   /* 332: the best so far */
    byte reached;           /* 335: how deep it has looked */
    byte score[2];          /* 336: + 32768, high byte first */
    byte nodes[4];          /* 338 */
    byte bits;              /* 342: room for 2 to this power remembered positions */
    byte spare;
} Talk;

typedef struct {
    int state, depth, alpha, beta, low, best, move, legal, check, top, less, whim;
    int first;              /* the best move according to the table */
    int m, took, pc;        /* the move being tried, and what is needed to undo it */
    int castle, passant, half, score, heavy; word key;
} Frame;
typedef struct { word key; int move; word what; } Entry;    /* what: score + 32768, depth, kind */

typedef struct {
    Talk t;
    int side, castle, passant, half, score, heavy, kings[2]; word key;
    int ply, depth, ret, nodes, past, done, rootmove, mask;
    byte b[120];
    word keys[240];
    int killer[PLIES][2];
    int quiet[13 * 80];
    Frame f[PLIES];
    int mv[MOVES], ms[MOVES];
    Entry table[1];
} Work;

#define KIND(p) ((p) > 6 ? (p) - 6 : (p))
#define OWN(p, me) ((p) > (me) * 6 && (p) <= (me) * 6 + 6)
#define FROM(m) ((m) & 127)
#define TO(m) ((m) >> 7 & 127)
#define PROMO(m) ((m) >> 14 & 7)

static int attacked(const byte *b, int sq, int foe)
{
    int add = foe ? 6 : 0, p = foe ? sq + 10 : sq - 10, i, s, d, x;
    if (b[p - 1] == PAWN + add || b[p + 1] == PAWN + add) return 1;
    for (i = 0; i < 8; i++) if (b[sq + KNIGHTDIR[i]] == KNIGHT + add) return 1;
    for (i = 0; i < 8; i++) {
        d = KINGDIR[i]; s = sq + d; x = b[s];
        if (x == KING + add) return 1;
        while (!x) { s += d; x = b[s]; }
        if (x == QUEEN + add || x == (i < 4 ? ROOK : BISHOP) + add) return 1;
    }
    return 0;
}

static void set(Work *w, int sq, int pc) { w->b[sq] = pc; w->key ^= KEY[pc * 80 + sq - 20]; w->score += WORTH[pc * 80 + sq - 20]; w->heavy += HEAVY[pc]; }
static void clear(Work *w, int sq) { int pc = w->b[sq]; w->b[sq] = 0; w->key ^= KEY[pc * 80 + sq - 20]; w->score -= WORTH[pc * 80 + sq - 20]; w->heavy -= HEAVY[pc]; }

/* makes a move; what it changes is kept in the frame */
static void make(Work *w, Frame *f, int m)
{
    int from = FROM(m), to = TO(m), pc = w->b[from], took = w->b[to], k = KIND(pc), up = w->side ? -10 : 10;
    f->m = m; f->pc = pc; f->took = took; f->castle = w->castle; f->passant = w->passant; f->half = w->half; f->score = w->score; f->heavy = w->heavy; f->key = w->key;
    w->keys[w->past++] = w->key;
    w->half++; if (took || k == PAWN) w->half = 0;
    if (took) clear(w, to);
    clear(w, from); set(w, to, PROMO(m) ? PROMO(m) + w->side * 6 : pc);
    if (w->passant) w->key ^= KEY[w->passant - 20];
    w->passant = 0;
    if (k == PAWN) {
        if (to == f->passant) clear(w, to - up);
        else if (to - from == up + up) { w->passant = from + up; w->key ^= KEY[w->passant - 20]; }
    } else if (k == KING) {
        w->kings[w->side] = to;
        if (to == from + 2) { int r = w->b[to + 1]; clear(w, to + 1); set(w, to - 1, r); }
        if (to == from - 2) { int r = w->b[to - 2]; clear(w, to - 2); set(w, to + 1, r); }
    }
    w->castle &= KEEP[from - 20] & KEEP[to - 20];
    w->key ^= CASTLEKEY[f->castle] ^ CASTLEKEY[w->castle] ^ SIDEKEY;
    w->side ^= 1;
}
static void unmake(Work *w, Frame *f)
{
    int from = FROM(f->m), to = TO(f->m), k = KIND(f->pc); byte *b = w->b;
    w->side ^= 1; w->past--;
    b[from] = f->pc; b[to] = f->took;
    if (k == PAWN && to == f->passant) b[to + (w->side ? 10 : -10)] = w->side ? PAWN : PAWN + 6;
    if (k == KING) {
        w->kings[w->side] = from;
        if (to == from + 2) { b[to + 1] = b[to - 1]; b[to - 1] = 0; }
        if (to == from - 2) { b[to - 2] = b[to + 1]; b[to + 1] = 0; }
    }
    w->castle = f->castle; w->passant = f->passant; w->half = f->half; w->score = f->score; w->heavy = f->heavy; w->key = f->key;
}

/* a move on the list, with a number that says how early to try it */
static int add(Work *w, int top, int from, int to, int promo)
{
    int m = from | to << 7 | promo << 14, took = w->b[to], pc = w->b[from], s; const int *q;
    if (top >= MOVES) return top;
    if (took || promo) s = (1 << 24) + (VALUE[KIND(took)] + VALUE[promo] << 4) - KIND(pc);
    else if (KIND(pc) == PAWN && to == w->passant) s = (1 << 24) + (VALUE[PAWN] << 4);
    else {
        q = w->killer[w->ply]; s = w->quiet[pc * 80 + to - 20];
        if (m == q[0]) s = (1 << 23) + 1; else if (m == q[1]) s = 1 << 23;
    }
    if (m == w->f[w->ply].first) s = 1 << 28;
    w->mv[top] = m; w->ms[top] = s; return top + 1;
}
static int pawnmove(Work *w, int top, int from, int to)
{
    int k;
    if (to < 90 && to > 30) return add(w, top, from, to, 0);
    for (k = QUEEN; k >= KNIGHT; k--) top = add(w, top, from, to, k);
    return top;
}
/* all moves, or those that take or promote */
static int generate(Work *w, int top, int all)
{
    const byte *b = w->b; int me = w->side, up = me ? -10 : 10, r, f, t, i, n, d, k, x;
    for (r = 20; r <= 90; r += 10) for (f = r + 1; f <= r + 8; f++) {
        x = b[f]; if (!x || !OWN(x, me)) continue;
        k = KIND(x);
        if (k == PAWN) {
            t = f + up;
            if (!b[t] && (all || t > 90 || t < 30)) {
                top = pawnmove(w, top, f, t);
                if (r == (me ? 80 : 30) && !b[t + up]) top = add(w, top, f, t + up, 0);
            }
            for (i = t - 1; i <= t + 1; i += 2) if ((b[i] && b[i] < 13 && !OWN(b[i], me)) || i == w->passant) top = pawnmove(w, top, f, i);
            continue;
        }
        i = k == BISHOP ? 4 : 0; n = k == ROOK ? 4 : 8;
        for (; i < n; i++) {
            d = k == KNIGHT ? KNIGHTDIR[i] : KINGDIR[i]; t = f + d;
            if (k >= BISHOP && k <= QUEEN) while (!b[t]) { if (all) top = add(w, top, f, t, 0); t += d; }
            x = b[t];
            if (x ? x < 13 && !OWN(x, me) : all) top = add(w, top, f, t, 0);
        }
        if (k == KING && all && w->castle) {
            n = me ? 4 : 1;
            if (w->castle & n && !b[f + 1] && !b[f + 2] && !attacked(b, f, !me) && !attacked(b, f + 1, !me)) top = add(w, top, f, f + 2, 0);
            if (w->castle & n + n && !b[f - 1] && !b[f - 2] && !b[f - 3] && !attacked(b, f, !me) && !attacked(b, f - 1, !me)) top = add(w, top, f, f - 2, 0);
        }
    }
    return top;
}

static int far(int a, int b)
{
    int x = FILEOF[a] - FILEOF[b], y = RANKOF[a] - RANKOF[b]; if (x < 0) x = -x; if (y < 0) y = -y; return x + y;
}
/* how good it looks for the army to move */
static int judge(Work *w)
{
    const byte *b = w->b; int s = w->score, f, r, x, i, n;
    byte most[2][10], least[2][10], count[2][10], bishops[2];      /* ranks of the pawns on each file */
    for (i = 0; i < 2; i++) { bishops[i] = 0; for (f = 0; f < 10; f++) { most[i][f] = 0; least[i][f] = 9; count[i][f] = 0; } }
    for (r = 0; r < 8; r++) for (f = 1; f <= 8; f++) {
        x = b[20 + r * 10 + f];
        if (x == PAWN || x == PAWN + 6) { i = x > 6; if (!count[i][f]) least[i][f] = r; most[i][f] = r; count[i][f]++; }
        else if (x == BISHOP || x == BISHOP + 6) bishops[x > 6]++;
    }
    if (bishops[0] > 1) s += 30;
    if (bishops[1] > 1) s -= 30;
    for (f = 1; f <= 8; f++) {
        if (count[0][f]) {
            if (count[0][f] > 1) s -= 12;
            if (!count[0][f - 1] && !count[0][f + 1]) s -= 12;
            r = most[0][f]; if (most[1][f - 1] <= r && most[1][f] <= r && most[1][f + 1] <= r) s += w->heavy > 2400 ? PASSED[r] : PASSED[r] * 2;
        }
        if (count[1][f]) {
            if (count[1][f] > 1) s += 12;
            if (!count[1][f - 1] && !count[1][f + 1]) s += 12;
            r = least[1][f]; if (least[0][f - 1] >= r && least[0][f] >= r && least[0][f + 1] >= r) s -= w->heavy > 2400 ? PASSED[7 - r] : PASSED[7 - r] * 2;
        }
    }
    for (r = 20; r <= 90; r += 10) for (f = 1; f <= 8; f++) {
        x = b[r + f];
        if (x == ROOK) { if (!count[0][f]) s += count[1][f] ? 10 : 18; }
        else if (x == ROOK + 6 && !count[1][f]) s -= count[0][f] ? 10 : 18;
    }
    x = w->kings[0]; n = w->kings[1];
    if (w->heavy > 2400) {                      /* pawns in front of the kings */
        for (i = 9; i <= 11; i++) { if (b[x + i] == PAWN) s += 8; if (b[n - i] == PAWN + 6) s -= 8; }
    } else {                                    /* few are left: kings belong in the middle */
        s += LATEKING[x - 20] - LATEKING2[n - 20];
        if (s > 350) s -= far(x, n) * 5; else if (s < -350) s += far(x, n) * 5;
    }
    return (w->side ? -s : s) + 8;
}

static int repeated(Work *w)
{
    int i, n = w->past - w->half; if (n < 0) n = 0;
    for (i = w->past - 2; i >= n; i -= 2) if (w->keys[i] == w->key) return 1;
    return 0;
}

static void begin(Work *w)
{
    Talk *t = &w->t; int i, sq, r; byte *p = (byte *) w->keys, *e = (byte *) &w->table[1 << t->bits];
    while (p < e) *p++ = 0;
    w->mask = (1 << t->bits) - 1; w->side = t->side; w->castle = t->castle; w->passant = t->passant; w->half = t->half;
    w->score = w->heavy = w->past = w->nodes = w->done = w->rootmove = 0; w->key = CASTLEKEY[w->castle] ^ (w->side ? SIDEKEY : 0);
    if (w->passant) w->key ^= KEY[w->passant - 20];
    for (i = 0; i < 120; i++) w->b[i] = 255;
    for (r = 20; r <= 90; r += 10) for (sq = r + 1; sq <= r + 8; sq++) {
        w->b[sq] = 0; i = t->board[sq];
        if (i) { set(w, sq, i); if (i == KING) w->kings[0] = sq; if (i == KING + 6) w->kings[1] = sq; }
    }
    for (i = 0; i < t->played; i++) make(w, &w->f[0], t->moves[i + i] | t->moves[i + i + 1] << 7);
    w->depth = 1; w->ply = 0; t->from = t->to = t->promo = t->reached = 0; t->start = 0;
    w->f[0].state = ENTER; w->f[0].depth = 1; w->f[0].alpha = -INF; w->f[0].beta = INF; w->f[0].top = 0; w->f[0].first = 0;
}

static int whim(Work *w, int m)
{
    byte *s = w->t.seed; word h = (word) m * 2654435761u ^ (s[0] << 24 | s[1] << 16 | s[2] << 8 | s[3]); h ^= h >> 15; h *= 2246822519u; h ^= h >> 13;
    return (int) ((h >> 8 & 255) * w->t.whim >> 8);
}
static void answer(Work *w, int score)
{
    Talk *t = &w->t; int n = w->nodes; score += 32768;
    t->from = FROM(w->rootmove); t->to = TO(w->rootmove); t->promo = PROMO(w->rootmove); t->score[0] = score >> 8; t->score[1] = score;
    t->nodes[0] = n >> 24; t->nodes[1] = n >> 16; t->nodes[2] = n >> 8; t->nodes[3] = n;
}
/* a frame for the next ply */
static void deeper(Work *w, Frame *f, int depth, int alpha, int beta)
{
    Frame *g = f + 1; w->ply++; g->state = ENTER; g->depth = depth; g->alpha = alpha; g->beta = beta; g->top = f->low; g->first = 0;
}

int think(Work *w, int budget)
{
    Frame *f; int i, j, v, m, s, quiet; Entry *e;
    if (w->t.start) begin(w);
    if (w->done) return 1;
    f = &w->f[w->ply]; budget += w->nodes;
    for (;;) switch (f->state) {
    case ENTER:
        if (w->nodes >= budget) return 0;
        w->nodes++; f->best = -INF; f->move = 0; f->legal = 0; f->whim = 0;
        f->low = f->top;                        /* this ply's moves are from f->top to f->low */
        if (w->ply) {
            if (w->half >= 100 || repeated(w)) { w->ret = 0; goto back; }
            if (w->ply >= PLIES - 2 || f->top > MOVES - 120) { w->ret = judge(w); goto back; }
        }
        f->check = attacked(w->b, w->kings[w->side], !w->side);
        if (f->check && f->depth >= 0 && w->ply + 6 < PLIES) f->depth++;
        if (f->depth <= 0) {                    /* only look at what can be taken */
            v = judge(w);
            if (v >= f->beta) { w->ret = v; goto back; }
            f->best = v; if (v > f->alpha) f->alpha = v;
            f->low = generate(w, f->top, 0); f->state = NEXT; continue;
        }
        e = &w->table[w->key & w->mask];
        if (e->key == w->key) {
            f->first = e->move; v = (int) (e->what & 65535) - 32768; i = e->what >> 24;
            if (w->ply && (int) (e->what >> 16 & 255) >= f->depth && v < FOUND && v > -FOUND)
                if (i == 1 || (i == 2 && v >= f->beta) || (i == 3 && v <= f->alpha)) { w->ret = v; goto back; }
        }
        if (!w->ply && w->rootmove) f->first = w->rootmove;
        /* if doing nothing is already too good, this needs no closer look */
        if (w->ply && !f->check && f->depth >= 3 && f->beta < FOUND && f->beta > -FOUND && f[-1].state != NULLED && w->heavy > 1300 && judge(w) >= f->beta) {
            f->passant = w->passant; f->key = w->key; w->keys[w->past++] = w->key;
            if (w->passant) w->key ^= KEY[w->passant - 20];
            w->passant = 0; w->key ^= SIDEKEY; w->side ^= 1; f->half = w->half; w->half = 0;
            f->state = NULLED; deeper(w, f, f->depth - 3, -f->beta, 1 - f->beta); f++; continue;
        }
        f->low = generate(w, f->top, 1); f->state = NEXT; continue;
    case NULLED:
        w->side ^= 1; w->past--; w->passant = f->passant; w->key = f->key; w->half = f->half;
        if (-w->ret >= f->beta) { w->ret = f->beta; goto back; }
        f->low = generate(w, f->top, 1); f->state = NEXT; continue;
    case NEXT:
        /* the most promising of those left; done ones are marked -1 */
        s = -1; j = 0;
        for (i = f->top; i < f->low; i++) if (w->ms[i] > s) { s = w->ms[i]; j = i; }
        if (s < 0) {
            if (f->depth > 0 && !f->legal) f->best = f->check ? w->ply - MATE : 0;
            goto finish;
        }
        m = w->mv[j]; w->ms[j] = -1;
        quiet = !w->b[TO(m)] && !PROMO(m);
        if (f->depth <= 0) {                    /* hopeless or losing captures */
            i = VALUE[KIND(w->b[TO(m)])]; v = VALUE[KIND(w->b[FROM(m)])];
            if (!PROMO(m) && !f->check) {
                if (f->best + i + 120 < f->alpha && i) continue;
                if (i && v > i + 50 && attacked(w->b, TO(m), !w->side)) continue;
            }
        }
        make(w, f, m);
        if (attacked(w->b, w->kings[!w->side], w->side)) { unmake(w, f); continue; }
        f->legal++; f->state = CHILD; f->whim = w->ply ? 0 : whim(w, m);
        f->less = quiet && f->legal > 3 && f->depth >= 3 && !f->check && w->ply && s < 1 << 23;
        v = f->alpha - f->whim; if (v < -INF) v = -INF;
        deeper(w, f, f->depth - 1 - f->less, -f->beta, -v); f++; continue;
    case CHILD:
        v = -w->ret;
        if (f->less && v > f->alpha) {          /* better than thought: look again, properly */
            f->less = 0; deeper(w, f, f->depth - 1, -f->beta, -f->alpha); f++; continue;
        }
        m = f->m; unmake(w, f); f->state = NEXT; v += f->whim;
        if (v > f->best) {
            f->best = v;
            if (v > f->alpha) {
                f->alpha = v; f->move = m;
                if (!w->ply) { w->rootmove = m; answer(w, v); }
                if (v >= f->beta) {
                    if (!w->b[TO(m)] && !PROMO(m) && f->depth > 0) {
                        if (w->killer[w->ply][0] != m) { w->killer[w->ply][1] = w->killer[w->ply][0]; w->killer[w->ply][0] = m; }
                        i = w->b[FROM(m)] * 80 + TO(m) - 20; w->quiet[i] += f->depth * f->depth; if (w->quiet[i] > 1 << 22) w->quiet[i] = 1 << 21;
                    }
                    goto finish;
                }
            }
        }
        continue;
    finish:
        if (f->depth > 0 && w->ply) {
            e = &w->table[w->key & w->mask];
            e->key = w->key; e->move = f->move; i = f->depth > 255 ? 255 : f->depth;
            e->what = (word) (f->best + 32768) | i << 16 | (f->best >= f->beta ? 2 : f->move ? 1 : 3) << 24;
        }
        w->ret = f->best;
    back:
        if (w->ply) { w->ply--; f--; continue; }
        w->t.reached = w->depth; answer(w, f->best);    /* one more depth is done */
        if (w->depth >= w->t.depth || w->depth >= 30 || f->best > FOUND || f->best < -FOUND || f->legal < 2) { w->done = 1; return 1; }
        w->depth++; f->state = ENTER; f->depth = w->depth; f->alpha = -INF; f->beta = INF; f->top = 0;
    }
}

#ifdef __arm__
/* what the Newton calls: everything by reference, whole numbers times four */
typedef int Ref;
typedef byte *(*BinaryData)(Ref);
#define DATA ((BinaryData) 0x01800828)          /* in the table of public functions of Newton OS 2 */
__attribute__((section(".first"))) Ref entry(Ref **receiver, Ref **work, Ref **nodes)
{
    return think((Work *) DATA(**work), **nodes >> 2) << 2;
}
#else
int size(int bits) { return (int) sizeof(Work) + ((1 << bits) - 1) * (int) sizeof(Entry); }
#endif
