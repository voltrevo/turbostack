# wac-turbostack

[turbostack](https://github.com/voltrevo/turbostack) — a stacking AI for NES-style Tetris — rewritten in wac, and a
model that learned to play it from nothing.

**Watch it play:** the pages site's `duel.html` puts the self-taught model and turbostack's original side by side on the
same pieces (`web/play.wac`, `sh tools/site.sh`).

**Play it yourself:** the game (`web/game.wac`, the site's front page) judges every move you make with the
`nes-value` model (`models/README.md`) looking one piece ahead — where it ranks, the points it expects it to cost, and the
move it would have made — and keeps your moves in the browser for exporting. Served by its own server
(`server/server.wac`), a player can make an anonymous account: no email or password, just a random key in the browser,
with a nickname if they like, link codes to carry the account and the game in progress to another device, a history of
finished games, and their moves shared to help train the AI. It also runs rooms: a match among up to eight
players by invitation link, on the same pieces but for anyone given luck, refereed by the server, with a page for watching one on a
television (`web/watch.wac`). Off by default, and they can download or delete it all. `deploy/README.md` says how it is hosted.

## The game

Play, training and evaluation use the same 20×10 board and seven pieces. From above the stack, pieces can
descend one row, slide one column or turn a quarter turn in place, including while supported. Only resting
positions are offered. Clearing one to four lines scores 40/100/300/1,200. A standard game ends at 130 lines
or when the stack exceeds 15 rows.

Room messages and replays use choice numbers. The original drops and single-step tucks come first in the
original order, followed by additional reachable placements. `tools/checkchoices.wac` verifies this prefix.
Published scores below predate the expanded move set. Rerun baselines under the same rules for comparisons.

## The number to beat

turbostack's published score model, playing greedily in the original code on 1,000 seeded games: **22,055 ± 192**
(median 23,460; a third of games end before 130 lines). Its port here (`src/legacy.wac`) predicts what TensorFlow.js
does to within one float rounding, and plays the same games, game for game.

## Learning from nothing

`src/value.wac` is a network that values a board as the points still to come, from the board and the lines remaining
alone; `src/selfplay.wac` and `tools/train.sh` train it by self-play — no human games, no hand-made features. What it took
is in the commit history: λ-returns, starting boards with rubble and wells (where a clear or a tetris is a move away), a
survival reward that fades to nothing, and TD(λ) targets cheap enough to see five times the boards. It learned to clear
lines, then to survive, then — once only points counted — to build for tetrises. Fine-tuned on exact one-piece
expectations, it now beats the number above: **23,667 ± 168** on the same 1,000 games, 1,612 ± 233 ahead game by game
(`docs/results.md`).
A second output, the value of play with one piece of lookahead, trained on that same search a level up, beats turbostack's
model when both look ahead: **28,590 ± 265** over games 1–200, 1,259 ± 294 ahead game by game
(`models/self-taught-dual.weights`).

A [smaller value network](docs/small-value.md) learned from empty boards with greedy TD(λ). The notes cover late
breakthroughs, score calibration and how much extra search bought at different CPU budgets.

## Running things

    wac test test                                                  the rules and the piece sequence
    wac run --allow-read tools/checkchoices.wac <choices.txt>      the rules against the original's (turbostack-compare)
    wac run --allow-read tools/evaluate.wac standard models/self-taught.weights 1 1000
    wac run --allow-read tools/evaluate.wac legacy models/turbostack.weights 1 1000
    sh tools/train.sh <run> standard <iterations> ...              learn (see the script for its arguments)
    METAL=1 sh tools/train.sh <run> standard <iterations> ...      the same on a Mac's GPU, about 10× faster (docs/metal.md)
    wac run ... tools/learn.wac --metal <run> [key=value ...]      from nothing to close to v10 (−440 ± 383, one run) in 27 minutes (docs/fast-training.md)
    wac run --allow-read tools/show.wac standard models/self-taught.weights <seed>
    sh tools/site.sh                                               the pages site in dist/site
