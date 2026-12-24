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
- `dist5.weights` — a `dual` network from [botreevo/turbostack-gen](https://github.com/botreevo/turbostack-gen)
  (`weights/dist5.weights` at `cf579dd`): `self-taught-dual.weights` (v10) refined by five rounds of labelling positions
  with deeper search and fitting to the labels, still with no human games. With one piece of lookahead, as the game
  judges, it scores 29,650 ± 122 on games 1–1,000 (v10: 28,039 ± 147 on the same games); searching two pieces ahead
  (`deep=4` there), 30,355 ± 94 on games 1–1,600, at about 35 s a game. The game judged with it before `nes-value`.
- `nes-value.weights` — the game's one network, for judging moves, scoring races and luck (`src/ahead.wac`), from [botreevo/turbostack](https://github.com/botreevo/turbostack)
  (`training/app` on its `training` branch, whose README says how it was made and measured): the `dual` network's shape
  with one output, told the pieces left rather than the lines. `SpatialNet.pieces` runs it (`src/spatial.wac`). As the
  game judges, one piece ahead from the three best, it scores 798 ± 75 more than dist5 on the same 4,000 games
  (100,001–104,000: 30,300 against 29,503), and tops out in 8.5% of them against 14.4%.
