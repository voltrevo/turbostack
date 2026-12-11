# Can a learned shortlist beat the greedy top three?

The existing shortlist already includes a best move under exhaustive one-piece lookahead in 99.3% of the
held-out positions. Training a policy head recovered little. The useful lever here is skipping search when
the leading placement is far enough ahead. The default player and coach are unchanged.

## What was trained

Play a whole game by comparing **every** legal placement with one-piece lookahead. For each placement, the
teacher averages the best reply across all seven possible pieces, using v10 head 1 at the leaves. Record that
score, the greedy final score and the frozen network's last 64 hidden activations. Zero the activations on
terminal placements so they keep their actual score.

Within each position, turn the teacher scores into probabilities with a 30-point softmax temperature. Fit a
linear correction to the greedy scores by cross-entropy against that distribution at the same temperature.
The correction folds into head 0 of a copy of the network, with no extra inference pass. The feature extractor,
biases and head 1 stay fixed. Treat head 0 as a ranking score when using this checkpoint.

Training used 8,140 positions from seeds 12001–12024. Seeds 12025–12032 were for development, including
comparing temperatures. On seeds 12033–12040, count a miss only if **all** optimal placements are excluded.
Loss is the teacher score of the best placement minus that of the best retained, averaged over all positions.

| Root score | Top-three misses / 2,756 | Mean loss (points) |
|---|---:|---:|
| Original | 19 | 0.295 |
| Policy | 17 | 0.287 |

The screen adds the learned correction to stored scores before rounding. Whole games use the folded float32
weights. Teacher agreement measures imitation of this search, which can itself misjudge a position.

## Whole games

A margin keeps up to three root placements within that many points of the leader. A sole survivor wins
immediately and counts as zero placements searched. This shortcut is only for picking a move.

| Root score | Margin | Searched per move | Mean score | Paired change ± SE |
|---|---:|---:|---:|---:|
| Original | none | 3.00 | 28,590 | reference |
| Policy | none | 3.00 | 28,411 | −179 ± 124 |
| Policy | 150 | 1.79 | 28,074 | −516 ± 277 |
| Original | 150 | 1.61 | 28,044 | −546 ± 301 |
| Policy | 250 | 2.29 | 28,452 | −138 ± 223 |
| Original | 280 | 2.27 | 28,520 | −70 ± 201 |

[Scores and counts](runs/root-policy.tsv) for the same 200 piece sequences as the [baseline](runs/one-piece-1-200.txt).
Positions include the final board. Divide total placements searched by total positions minus the game count.
The 280-point control was chosen to approximate the work at 250 with the policy. At that budget the policy's
paired difference against the control was −68 ± 135. These comparisons are exploratory. The 24% reduction in
placements for the control measures work, not wall time, and the uncertainty leaves room for a real score loss.

For throughput a temporary native CPU implementation generated the games and training features. It reproduced
all 200 published baseline scores and position counts. Cross-checks included a byte comparison of training data
for the first 12 positions of seed 12002 and a WAC replay of policy margin 250 on seeds 1–3. The WAC fit and
an independent NumPy fit produced identical checkpoint bytes.

## Reproduce in WAC

Run from the repository root in Bash. The first two commands compare the two similar search budgets.
Omit the final argument for fixed top three. Exhaustive data generation is the expensive step. A fourth
argument to policygen limits the number of positions for a smoke test.

```bash
base=models/self-taught-dual.weights
wac run --allow-read tools/evaluate.wac dual "$base" 1 200 3 280
wac run --allow-read tools/evaluate.wac dual models/root-policy.weights 1 200 3 250

mkdir -p runs/policy
for seed in {12001..12024} {12033..12040}; do
  wac run --allow-read --allow-write tools/policygen.wac "$base" "$seed" "runs/policy/$seed.bin"
done
wac run --allow-read --allow-write tools/policyfit.wac "$base" runs/policy/model.weights \
  runs/policy/{12001..12024}.bin --screen runs/policy/{12033..12040}.bin
cmp runs/policy/model.weights models/root-policy.weights
```
