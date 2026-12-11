# Models

- `turbostack.weights` — turbostack's published score model (voltrevo/turbostack-game, `public/scoreModel`), converted
  from TensorFlow.js by turbostack-compare's `src/convert.ts`. Loads into `LegacyScoreModel` (`src/legacy.wac`).
- `self-taught.weights` — the best value network learned by self-play from nothing (`tools/train.sh`), for
  `ValueNet` with `ValueConfig.standard()` (`src/value.wac`). Replaced as training finds better ones.
- `self-taught-dual.weights` — the `dual` network (`ValueConfig.dual()`): the greedy value and the value of play with
  lookahead, for `tools/evaluate.wac dual … 3`. Run v10 iteration 36, learned from v6 by self-play.
- `v5/model-<i>.weights` — checkpoints from run v5, the run that learned from nothing (`docs/bootstrapping.md`), at
  the iterations its tables cite: `standard` networks, for `tools/evaluate.wac standard models/v5/model-32.weights …`.
- `fast-dual.weights` — a `dual` network learned from nothing in 27 minutes of training on a Mac's GPU
  (`tools/learn.wac`, run s4 then its lookahead phase, `docs/fast-training.md`): 28,150 ± 313 with lookahead on games
  1–200, against `self-taught-dual.weights`' 28,590 (−440 ± 383 game by game).
- `root-policy.weights` — experimental dual checkpoint for ranking root placements. Head 0 includes the policy
  correction. Keep using the original checkpoint for coaching. See [the experiment](../docs/policy.md).
