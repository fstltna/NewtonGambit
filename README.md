# NewtonGambit

Version 0.1.0, a prototype. See [CHANGELOG.md](CHANGELOG.md).

Chess with animated duels for the MessagePad 2000/2100 (Newton OS 2.1): the Newton version of [HollyGambit](https://github.com/fstltna/HollyGambit).

![The board and a duel, in newton-re](screenshots.png)

## What's in it so far

- Chess for two players on one Newton, with castling, en passant, promotion, checkmate and all the usual draws
- One duel, a knight taking a pawn, for both armies: Spurgear against an Acorn Scout, and Briarmane against a Tinder
- Undo, turning the board, and a game that is kept when you close it

There is no computer player yet, and the other captures have no duels.

## Playing

Tap a fighter, then a marked square. Tap a duel to skip it. **New** starts a game or shows either duel without playing for it. The **i** button has Help, About and Prefs (duels and sound on or off).

## Please try on a real Newton

- After a duel, **About** says how many milliseconds each picture took to draw. The duel is planned for about 90 ms a picture.
- How long it takes after a move until you can tap again. That time goes into finding all legal moves, and shows how strong a computer player could be.
- Whether the two armies are easy to tell apart on the real screen, and whether the gray smears in the leap.

## Files

`NewtonGambit.pkg` is the package. `NewtonGambit.ns` and `NewtonGambit.f` (Mac line ends, for NTK) are joined from `src/` by `python3 pkg/join.py`: change things in `src/`. `tools/` makes the pictures, the duels, the sounds and the icon.

## Adding a duel

`tools/make_tiles.py` draws the fighters with HollyGambit's own code and works out each duel step by step; the Newton only shows the steps. Write a function like `knight_takes_pawn` there, then run `python3 tools/make_tiles.py ../HollyGambit preview-folder`, which also writes animated previews.

The two duels take about 150 KB of pictures. Poses are shared, so later duels with the same fighters cost less.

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

`python3 tests/test_game.py` runs in a simulated Newton. It compares the legal moves with python-chess in thousands of positions, plays whole games with the pen, and tries duels that are skipped, interrupted or short of memory. With `-p` it tests the compiled package.

On [newton-re](https://github.com/dparnell/newton-re) the package has been installed and both duels played upright (`tests/run.ns`).

**Not tested yet:** Einstein, a real Newton, and building in NTK.

## License

GPL v3, see `LICENSE`. (C) 2026 Marisa Giancarla
