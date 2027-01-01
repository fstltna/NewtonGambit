# NewtonGambit

Version 0.4.0, work in progress. See [CHANGELOG.md](CHANGELOG.md).

Chess with animated duels for the MessagePad 2000/2100 (Newton OS 2.1): the Newton version of [HollyGambit](https://github.com/fstltna/HollyGambit).

![The board and a duel, in newton-re](screenshots.png)

## What's in it so far

- Chess against the Newton (Easy, Medium, Hard or Expert) or a friend, with castling, en passant, promotion, checkmate and all the usual draws
- A duel for every capture: 60 pairings, with an attack of its own for each kind of piece
- Hints, undo, turning the board, and a game that is kept when you close it

## Playing

Tap a fighter, then a marked square. Tap a duel to skip it. **New** starts a game or shows any duel without playing for it. The **i** button has Help, About and Prefs (duels and sound on or off).

## Please try on a real Newton

- After a duel, **About** says how many milliseconds each picture took to draw. The duel is planned for about 90 ms a picture.
- After a move of the Newton's, About also says how many positions it looked at in a second, and how much memory is free. Something like 20,000 a second is expected on a 2100.
- How long it takes after a move until you can tap again.
- Whether the two armies are easy to tell apart on the real screen, and whether the gray smears in the leap.

The package is about 1 MB, a good part of the 4 MB of a 2100. A memory card helps.

## Files

`NewtonGambit.pkg` is the package. `NewtonGambit.ns` and `NewtonGambit.f` (Mac line ends, for NTK) are joined from `src/` by `python3 pkg/join.py`: change things in `src/`. `tools/` makes the pictures, the duels, the sounds and the icon.

## The computer player

`engine/engine.c` is compiled for the 2100's StrongARM by `python3 engine/build.py`, which writes `src/engine.ns`. It needs Debian's `gcc-arm-none-eabi`; the result is included, so this is only for changing it. It looks ahead with an alpha-beta search and works in slices of about a fifth of a second, so that the pen still answers. Its 41 KB of memory (20 KB if there is no room) are on the heap while the game is open.

| Level | Looks ahead | Thinks for at most |
|---|---|---|
| Easy | 1 move, with some whims | 3 seconds |
| Medium | 2 moves, with a few whims | 3 seconds |
| Hard | as far as it gets | 3 seconds |
| Expert | as far as it gets | 10 seconds |

## Adding a duel

`tools/make_tiles.py` draws the fighters with HollyGambit's own code and works out each duel step by step; the Newton only shows the steps. `python3 tools/make_tiles.py ../HollyGambit preview-folder` also writes animated previews (`-all` for every pairing).

- Each kind of piece has one attack, a function like `rook_attacks`, that works on any victim. The victims' poses are in a table, and the Newton puts the two together.
- Duels between pawns and knights are made for the two fighters, like `knight_takes_pawn`. To do the same for a special pair, add its function to `duels` and choose it in `DuelFor` in `src/base1.ns` and `StartDuel` in `src/base2.ns`.

The pictures take about 815 KB. They stay in the package; a duel uses about 28 KB of heap while it is on.

## Building with NTK 1.6.4

1. **File > New Project**, then **Project > Settings**: Application Name `NewtonGambit`, Application Symbol `NewtonGambit:fstltna`, Platform `Newton 2.1`.
2. Add `NewtonGambit.f` to the project.
3. **File > New Layout**, draw one plain **clView**, save it as `NewtonGambit.lyt`, add it and mark it as the main layout. Keep `NewtonGambit.f` above it.
4. Give the clView an **afterScript** slot:

   ```
   foreach slot, val in kGbBase do thisView.(slot) := val;
   ```

5. For the icon, copy `icon/NewtonGambit Icons` with its `.rsrc` and `.finf` entries into the BasiliskII shared folder and add it to the project.
6. **Project > Build Package**.

## Building without NTK

Build [tntk](https://github.com/ekoeppen/tntk) with `pkg/newt0-fixes.patch` applied, as in NewtonGo's README, then:

    python3 pkg/build.py ../tntk/build/tntk ../tntk/examples/native

## What's been tested

`python3 tests/test_game.py` runs in a simulated Newton. It compares the legal moves with python-chess in thousands of positions, plays whole games with the pen, and tries duels that are skipped, interrupted or short of memory. It also plays the computer player at every level, with hints, undo and little memory. With `-p` it tests the compiled package. `tests/engine.py` runs the ARM code itself on an emulated processor (unicorn) or the same code compiled for the PC; the two agree exactly.

On [newton-re](https://github.com/dparnell/newton-re) the package has been installed and duels and the computer player tried upright (`tests/run.ns`). Version 0.1.0 has been seen running in Einstein, at 8 ms a picture.

In Einstein, version 0.3.0 works, the computer player included: 27,500 positions a second on a PC.

**Not tested yet:** the duels of 0.4.0 in Einstein, a real Newton, and building in NTK.

## License

GPL v3, see `LICENSE`. (C) 2026 Marisa Giancarla
