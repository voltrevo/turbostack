# A residual CNN for the winning replies

The CNN reduced centered error against deeper search on both test sets. Its game-score advantage
over 300 games was smaller than one standard error. Keep v10 as the default.

The experiment asks whether reading the board again gives better estimates than fitting another head
on v10's existing hidden features. The default player and coach still use v10.

## What the CNN sees

Keep v10's three root candidates. For each candidate and each possible next piece, v10 selects a reply
using its usual leaf head. The CNN sees just those 21 resulting boards. It adds a correction in points
to each selected reply before the seven-way average. It cannot change the reply selected inside a
branch. The ordinary stable argmax over the three corrected averages picks the move.

The input is the bottom 15 × 10 occupancy grid plus two constant planes for the fraction of the game
remaining and the fraction of the last ten lines remaining (clamped to one). The other five rows are
empty on every live board. A 3 × 3 convolution and four residual blocks, each with two more 3 × 3
convolutions, all have 16 channels. The flattened features feed a 32-unit hidden layer and a scalar
output in hundreds of points. Terminal outcomes always receive zero correction.

## Training

Play v10 on each training seed. Per candidate and possible next piece, record v10's selected reply
and estimated final score. The target is the best score available **with another level of search**,
considering the top two placements by head 0 for this piece and averaging over all seven subsequent
pieces. The teacher may prefer a different reply. The CNN predicts the difference in branch scores
from the selected board alone. This is a limitation when different positions lead to the same board.

The primary loss is smooth L1 on the three root errors after subtracting their common mean. A second
smooth L1 term on the individual branches has weight 0.1. Selection uses validation mean absolute
centered error. Training used 5,485 positions (115,185 branch records) from seeds 14001–14016,
validation 14017–14024, and test 14025–14032. The follow-up screen on seeds 16001–16008 used
the same frozen checkpoint. Whole games use the original piece sequences for both players.

## Measurements

Epoch 10 had the lowest validation mean absolute centered error of the first ten epochs. The
centering subtracts each position's mean error across the three candidates. This removes any shift
that affects all three scores equally. All errors and regret below are in points.

| Seeds | Model | Root RMSE | Centered RMSE | Centered MAE | Misses | Regret |
|---|---|---:|---:|---:|---:|---:|
| 14025–14032 | v10 | 54.89 | 31.82 | 16.13 | 153/2528 | 1.175 |
| 14025–14032 | CNN | 44.92 | 31.17 | 15.38 | 144/2528 | 1.120 |
| 16001–16008 | v10 | 55.26 | 32.14 | 17.19 | 155/2641 | 1.254 |
| 16001–16008 | CNN | 46.43 | 31.47 | 16.73 | 154/2641 | 1.162 |

A miss counts a choice scoring strictly below the teacher's best of the three. Regret is the teacher's
point gap averaged over all positions, including hits. The screen ranks candidates in greedy order and
averages in double precision. Whole games use the game's original tie order and float32 final scores.

| Seeds | v10 | CNN | Paired change ± SE | CNN wins |
|---|---:|---:|---:|---:|
| 1–200 | 28,590 | 28,349 | −241 ± 356 | 97/200 |
| 16001–16100 | 27,292 | 28,335 | +1,043 ± 552 | 60/100 |
| Combined | 28,157 | 28,344 | +187 ± 302 | 157/300 |

The uncertainty is one standard error of the paired score differences. [Per-game data](runs/spatial.tsv)
include scores, lines and tetrises. The fresh comparison was added after the initial 200 games.

On the Node WAC host, the median of three benchmark runs was **76.8 ms per move for v10 and
103.9 ms for the CNN** (35% slower). Each run measured the same 30 positions of seed 1 after
five warm-up moves. This includes the experimental tool's smaller v10 batches as well as the CNN.
The three timing pairs in milliseconds were 76.81/107.82, 79.53/101.58 and 76.67/103.89.

A temporary native CPU evaluator handled bulk data generation and paired play. The WAC generator
matched its first three positions of seed 14001 byte for byte. On the same 63 reply boards,
the WAC, native and PyTorch corrections agreed within 0.00003 points. WAC play matched the native
score, position count, lines and tetrises for the full game on seed 1.

## Reproduce

Use the repository's WAC command. Playing the exported checkpoint needs no Python packages.
The benchmark follows v10, times both players on the same boards, and discards five warm-up moves.

```bash
base=models/self-taught-dual.weights
wac run --allow-read tools/spatial.wac play "$base" 1 models/spatial.weights
wac run --allow-read tools/spatial.wac bench "$base" 1 models/spatial.weights 35
```

Training uses Python 3.12, NumPy 2.3.5 and PyTorch 2.15.0 (CPU). Full teacher generation is expensive.
Append a move limit after the output filename for a generator smoke test. Each game file stores
three groups of seven records per position. Each record is 92 bytes, little endian, as described
in [the generator](../tools/spatial.wac).

```bash
mkdir -p runs/spatial
for seed in {14001..14032} {16001..16008}; do
  wac run --allow-read --allow-write tools/spatial.wac gen "$base" "$seed" "runs/spatial/$seed"
done
python tools/spatial.py runs/spatial --threads 6
python tools/spatial.py runs/spatial --init runs/spatial/best.pt --screen 16001 16008
```

I also tried 12 more epochs starting from the saved model with a fresh optimizer, four threads and
a learning rate of 0.0005. None improved validation centered MAE. All reported game results use
the original epoch 10 checkpoint.

The trainer saves the best validation improvement as a PyTorch state dictionary and a WAC tensor
checkpoint. CPU kernels and thread counts can affect rounding during training.
