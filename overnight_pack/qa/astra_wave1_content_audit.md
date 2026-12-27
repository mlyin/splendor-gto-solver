# VERDICT — NEEDS_FIXES

**Do not publish the four drafts unchanged.** The majority of the underlying numerical observations are accurate, but several headline conclusions misinterpret the measurements. There are also substantive discrepancies between the advertised algorithms and their implementations.

The most serious findings are:

- The reported **0.090% ε-Nash gap is not an equilibrium-quality certificate**.
- The Rust implementation differs from canonical DCFR(1.5, 0, 2).
- The browser solver has a reproducible legal-action bug during search.
- The Championship does not establish a causal 24-percentage-point search improvement.
- The round counts and derived turns-per-second figures are inflated.
- The advertised 83.3% Arena result failed reproduction twice.
- The 46.39% final-score statistic does not measure overtakes.

I reviewed all 634 lines of the four drafts, cross-checked the specified source files, recomputed the statistics, inspected the showcase records, compared the Rust and browser catalogs, and ran targeted native and JavaScript checks.

The source checkout was at `967a190`. The drafts remain unchanged.

## Citation key

| Abbreviation | File |
|---|---|
| HN | [Show_HN_Launch_Pack.md](overnight_pack/content/Show_HN_Launch_Pack.md) |
| RD | [Reddit_Deep_Dives.md](overnight_pack/content/Reddit_Deep_Dives.md) |
| X | [X_Twitter_Launch_Kit.md](overnight_pack/content/X_Twitter_Launch_Kit.md) |
| LI | [LinkedIn_Systems_Post.md](overnight_pack/content/LinkedIn_Systems_Post.md) |
| Study | [study_100k_results.json](docs/study_100k_results.json) |
| Showcase | [gto_showcase_game.json](docs/gto_showcase_game.json) |
| JS | [solver-engine.js](../matthew-yin-portfolio/public/demos/splendor-gto/solver-engine.js) |

All Rust source references below are relative to `engine/src/`.

# 1. CRITICAL ERRORS

## C01 — The implementation is incorrectly described as an equilibrium solver

**Affected:** HN 11–15, 23, 41, 48–53, 69–79; RD 10–17, 52, 110, 150–169; X 12, 49–51, 127–140, 185–190, 241–252; LI 10, 19, 22–23.

> “game-theoretic equilibrium solver”

> “40,072 real equilibrium solver turns”

> “when all four seats play near-equilibrium”

**Ground truth:** [solver/cfr.rs:147–305](engine/src/solver/cfr.rs#L147) constructs a restricted, heuristic-payoff decision tree. It considers at most eight root actions, at most three replies by the next player, and at most two replies by the following player.

The fourth player's utility is represented, but the fourth player does not generally receive a decision node in this refinement tree.

There is no demonstrated full-game equilibrium, approximate Nash guarantee, or evidence that the mirror games represent near-equilibrium play.

**Exact fix throughout:**

> I built a four-player Splendor solver combining SO-ISMCTS, a discounted regret-matching root refiner, and selective Maxⁿ endgame search.

“Hybrid GTO” can remain a product name if explicitly defined as an approximation. Replace “equilibrium turns” with “hybrid self-play main decisions.”

**Recommended HN title:**

> Show HN: A zero-dependency Rust solver for four-player Splendor, tested over 100k games

---

## C02 — The implementation is not canonical DCFR(1.5, 0, 2)

**Affected:** HN 11, 13, 41, 71, 74, 123; RD 126, 150, 166; LI 19; algorithm descriptions throughout X.

**Ground truth:** [solver/cfr.rs:80–116, 192–201](engine/src/solver/cfr.rs#L80).

The implementation performs approximately

\[
R_t(a)=\max\left(0,\frac{t^{1.5}}{t^{1.5}+1}R_{t-1}(a)+r_t(a)\right)
\]

and accumulates

\[
S_t(a)=S_{t-1}(a)+\left(\frac{t}{t+1}\right)^2\sigma_t(a).
\]

Three important discrepancies exist.

1. Canonical DCFR with \(\beta=0\) discounts negative regrets by \(1/2\). This implementation floors regrets at zero and sets `disc_neg = 0.0`.
2. Canonical \(\gamma=2\) discounts accumulated historical strategy contributions. The implementation instead applies the factor only to each newly added strategy contribution.
3. `reach_weight` is propagated recursively but never used in the regret or strategy updates. There is no conventional counterfactual reach weighting or information-set regret aggregation.

The JS implementation has substantially the same local update pattern at JS 1083–1110.

The distinction is supported by [Brown and Sandholm's original DCFR specification](https://arxiv.org/pdf/1809.04040).

**Exact fix:**

> A DCFR-inspired local RM+ refiner with positive-regret discounting, nonnegative regret clipping, and weighted strategy averaging.

Remove the canonical parameter tuple from titles and avoid invoking its theoretical convergence guarantees.

---

## C03 — Incorrect Nash and CCE convergence claims

**Affected:** HN 76–79; RD 150, 169.

> “Nash equilibria are non-unique”

> “RM+/DCFR guarantees convergence to a Coarse Correlated Equilibrium”

Both statements overreach.

Four-player games **can** possess multiple equilibria with different player payoffs. Multiplayer participation does not imply non-uniqueness.

The standard no-regret result concerns the empirical **joint distribution of play** approaching the CCE set when every player's average external regret vanishes. It does not automatically establish convergence of separately averaged marginal strategies, particularly after applying additional heuristic mixing.

See [MIT's learning-in-games treatment](https://www.mit.edu/~6.7980/learning_intro.html).

This implementation provides no demonstrated CCE guarantee for the full game or its returned root strategy.

**Exact fix:**

> Multiplayer constant-sum games may admit multiple Nash equilibria with different payoffs. Standard external-regret guarantees concern empirical joint play under appropriate assumptions. We have not established Nash or CCE convergence for this hybrid solver.

Remove the Pluribus analogy as evidence of approximate Nash quality.

---

## C04 — The 0.090% ε-Nash gap is materially misrepresented

**Affected:** HN 52, 76–79, 84; RD 169; X 241–245.

**Ground truth:** [solver/cfr.rs:203–285](engine/src/solver/cfr.rs#L203).

Rust computes

\[
g=\max_{a\in K}Q_{p_0}(a)
-\sum_{a\in K}\sigma_{\mathrm{blend}}(a)Q_{p_0}(a),
\]

where \(K\) contains at most eight retained candidates.

This measures the active player's estimated improvement from switching from the returned mixture to the best retained action against the modeled continuation policies.

It excludes:

- Deviations involving omitted root candidates.
- Alternative multi-turn strategies.
- Other players' deviation incentives.
- Errors in heuristic continuation values.
- Errors in hidden-information modeling.

An omitted action can even have a higher raw MCTS value than the best refined action. The Rust calculation excludes it from `best_ev`.

There is also a **denominator problem**.

[bin/splendor_100k.rs:992–1021](engine/src/bin/splendor_100k.rs#L992) excludes reports flagged exact from the accumulated gap and bypasses solving entirely for single-legal-action states.

Approximate Maxⁿ reports contribute their own gap calculation from [solver/hybrid.rs:265](engine/src/solver/hybrid.rs#L265).

Therefore, 0.090% is not averaged over all 40,072 decisions. At most 39,844 reports contributed, and the exact denominator is not exported.

**Exact fix:**

> Across recorded non-exact solver reports, the mean estimated root action-selection gap was 0.090 percentage points. This compares the returned mixture with the highest-valued candidate under the solver's modeled continuation values. It provides no full-game exploitability bound.

Also remove “converged opponent strategies” and “bounded bias.” Neither is established.

---

## C05 — QRE and strict dominance are incorrectly characterized

**Affected:** HN 41, 81–84, 123; RD 126, 166; LI 19, 27.

> “strictly dominated lines go to 0%”

> “Quantal Response Equilibrium”

The implementation computes a truncated logit response over estimated root action values. A formal QRE requires a mutually consistent fixed point of players' quantal responses, as defined by [McKelvey and Palfrey](https://authors.library.caltech.edu/records/amxdh-6vw23).

The code does not solve that fixed-point problem.

### Verified implementation differences

| Parameter | Rust | Browser JS |
|---|---:|---:|
| Logit temperature | 0.0055 | 0.0025 |
| Gap cutoff | 0.025 | 0.025 |
| Regret-average contribution | 55% | 35% or 0% |
| Logit contribution | 45% | 65% or 100% |
| Candidate limit | 8 | 16 |
| Opponent plies | 2 | 1 |

Sources: [cfr.rs:219–251](engine/src/solver/cfr.rs#L219), JS 1125–1148.

JS uses 35% regret-average weight only when `cfrMax < 0.72`, otherwise zero, subject to its fallback.

The 2.5-percentage-point cutoff only removes the **logit component**. Rust's regret-average component can still assign positive probability to those actions.

An EV deficit against one modeled continuation also does not establish strict dominance.

**Exact fix:**

> Rust blends 55% weighted RM+ strategy with 45% truncated logit response at τ = 0.0055. The logit term assigns zero weight to actions more than 2.5 percentage points below the best retained estimate. The browser uses τ = 0.0025 and an adaptive blend.

Delete HN 83's asserted typical 0.05–0.20% EV differences and 98/2 cliffs unless supporting measurements are supplied.

---

## C06 — Hidden-information leakage undermines the equilibrium interpretation

**Affected:** HN 40–41, 70–71, 86–91; RD 165–166; LI 19, 27.

This is an important implementation issue a technically sophisticated reviewer could uncover.

The Rust MCTS path correctly samples hidden deck orders and opponents' blind-reserved cards in [state.rs:269–299](engine/src/state.rs#L269).

However:

- `cfr.rs:174–181` clones the actual root state to construct the response tree.
- `cfr.rs:369–378` applies opponent actions to that concrete state.
- `rules.rs:497,517,1045–1054` exposes the actual next deck card when actions cause refills or blind reservations.
- `eval.rs:325–334` evaluates the identities of all reserved cards, including opponents' hidden cards.
- `is_mcts.rs:141–146` uses the actual state for fallback evaluation.
- `splendor_100k.rs:149–155` gives the one-ply benchmark the same concrete-state access.

Consequently, the refinement and one-ply evaluation can depend on information unavailable to the acting player.

The browser has a similar concrete-state refinement at JS 1046–1059.

**Exact fix:**

> The MCTS stage resamples hidden information from the root observer's perspective. The current refinement and heuristic paths can depend on concrete hidden state, so the combined solver has incomplete information-set isolation.

**Recommended code fix:** Evaluate continuation trees over observer-consistent determinizations and test that changing only hidden information does not systematically change recommendations.

Until fixed, avoid claims of strategically valid imperfect-information equilibrium play.

---

## C07 — Browser search selects illegal actions in sampled game states

**Affected:** HN 46, 121–125; RD 40, 101, 116, 157; X 160–162, 250–252; LI 27.

**Ground truth:** JS 917–979.

The browser initializes child edges using one sampled deck order. During subsequent simulations with different deck orders, it reuses those edges without checking the currently legal action set.

Rust explicitly checks availability and legality at [is_mcts.rs:228–284](engine/src/solver/is_mcts.rs#L228).

### Reproduction result

I instrumented the JS module in memory to check each PUCT-selected action against `legalActions(st)` before application.

Using Base seed 42, 750 simulations, 220 refinement iterations, and 45 successive highest-frequency moves:

| Check | Result |
|---|---:|
| PUCT edge selections inspected | 91,206 |
| Selections absent from the current legal set | **302** |
| Invalid selection share | **0.331%** |

One observed example involved a cached buy for card 29 in slot 0 after the slot had changed to card 6, which the simulated player could not afford.

These are internal simulation errors. This test does not establish that the visible UI permits illegal user moves.

**Exact fix in launch copy:**

> The browser demo implements a simplified, client-side determinized search inspired by the native engine.

**Required code fix for parity claims:** Recompute legal actions at every sampled node, merge newly available actions, filter unavailable edges before selection, and validate action application.

---

## C08 — Browser/native parity is false beyond the search bug

**Affected:** HN 46, 123–125; RD 40, 101, 140; X 162, 252; LI 27.

> “Exact parity”

> “identical `eval.rs` economic weights”

I compared all 120 card records, 10 Noble records, and 14 City records between Rust and `catalog.json`. They match. The rules and evaluation implementations differ.

| Feature | Rust | JavaScript |
|---|---|---|
| Blind opponent reserves | Resampled during MCTS | Retained during deck shuffling |
| Orient blind reserves | All six eligible decks | Only three Base decks |
| Orient Noble reservation | Explicit phase | Missing purchase effect |
| Satchel pairing | Explicit choice | Automatic heuristic |
| Stronghold movement/removal | Explicit choices | Automatic placement |
| Discard decisions | Explicit choices | Automatic discard |
| Multiple Noble/City choices | Explicit choices | First qualifying tile |
| Double-Gold vouchers | Separate accounting | Included in purchased array |
| Endgame Maxⁿ | Implemented | Absent |
| Neural inference | Optional | Absent |
| Availability damping | Implemented | Absent |

Additional evaluation discrepancies:

- Rust reserved-card value at deficit \(d\le3\): \(0.30VP/(1+0.5d)\).
- JS reserved-card value: \((0.28VP+0.12)/(1+0.55d)\).
- JS omits Rust's wildcard City requirement from its distance heuristic.
- JS omits Rust's Stronghold-control evaluation and some Trading Post proximity terms.

Sources: [eval.rs:230–254,325–394](engine/src/eval.rs#L230), [rules.rs:224–240,884–976](engine/src/rules.rs#L224), JS 358–370, 428–538, 597–635, 714–796.

**Exact fix:**

> The browser shares the native catalog and several evaluation coefficients. It implements simplified expansion resolution, deck-randomized MCTS, CRN resampling, and a shallower regret-based refiner. Native Rust provides more complete action handling and a dedicated endgame search.

---

## C09 — The endgame pruning explanation and exactness claims are unsafe

**Affected:** HN 42, 72, 131–135; RD 15, 52, 127, 167; X 49, 153, 197; LI 19.

HN 133 states that a sibling can receive at most `1 - best_val[p]`. This is mathematically incorrect as written.

For distinct players \(p,q\), if the parent's incumbent is \(b\), a child continuation with \(u_q\ge1-b\) implies

\[
u_p\le1-u_q\le b.
\]

That is a cutoff condition for improving the parent's incumbent. The next player's attainable utility can exceed \(1-b\).

See [Sturtevant's treatment of shallow Maxⁿ pruning](https://www.cs.du.edu/~sturtevant/papers/multiplayergamesthesis.pdf#page=63).

### Implementation concerns

[solver/endgame.rs:174–265](engine/src/solver/endgame.rs#L174) has several limitations:

- It passes `1 - best_val[p]` even when the same player continues through a micro-phase. The distinct-player bound does not apply there.
- It can cache cutoff results as exact values without distinguishing bounds from fully searched values.
- The transposition key does not encode the incoming bound.
- `infoset_hash(None)` omits deck order and some phase-specific state.
- Search can stop at `0.9999`, rather than requiring exactly 1.
- `forced_win` means estimated root value ≥0.995.
- `has_hidden` is false in final-round positions without opposing blind reserves, even when unseen deck order remains relevant.

The flags therefore do not certify exhaustive, game-theoretically exact solutions.

**Exact fix:**

> The endgame module performs depth- and budget-limited PIMC-Maxⁿ search with prior ordering, selective branching, memoization, and shallow sum-of-payoffs cutoffs. In the mirror study, 228 reports were flagged exact, including four flagged forced wins.

The implementation should be validated against exhaustive small-state searches before advertising exactness.

---

## C10 — The advertised sequential solver pipeline is incorrect

**Affected:** HN 38–42, 52, 72, 117; RD 134, 164–167; X 241; LI 19.

[solver/hybrid.rs:183–285](engine/src/solver/hybrid.rs#L183) checks endgame eligibility **before** MCTS.

When the endgame path returns successfully, it bypasses MCTS and CFR and constructs a separate distribution using

\[
w(a)=e^{-120\Delta(a)}
\]

for gaps ≤0.015.

The report explicitly sets `cfr_iterations: 0`.

`TurnPhase` is part of the rules state machine, separate from solver dispatch.

**Exact fix:**

> The rules engine represents turns using 12 phase variants. The solver dispatches eligible positions to Maxⁿ endgame search. Other positions use SO-ISMCTS followed by root regret refinement.

Also qualify the 220/160 and 400/200 settings as configured budgets for the applicable search path.

---

## C11 — Round counts and throughput math are wrong

**Affected:** HN 116; RD 65, 133; X 92; LI 18.

This is a confirmed off-by-one error in the study exporter.

[state.rs:199](engine/src/state.rs#L199) initializes `round = 1`.

[rules.rs:1244–1254](engine/src/rules.rs#L1244) increments the round counter **before** setting `GameOver`.

The study then records `state.round` directly at `splendor_100k.rs:726,1232`.

### Corrected figures

| Metric | Draft | Correct |
|---|---:|---:|
| Fast average completed rounds | 29.15 | **≈28.15** |
| Fast estimated main turns | 11.66M | **≈11.26M** |
| Fast estimated turns/sec | 3.74M | **≈3.61M** |
| Mirror average completed rounds | 28.83 | **27.83** |
| Showcase completed rounds | 25 | **25, correct** |

Independent confirmation:

\[
\frac{40,072}{360\times4}=27.82778
\]

\[
\frac{100,000\times28.15\times4}{3.12}
\approx3,608,974.
\]

**Exact fix:**

> The 100,000-game benchmark recorded approximately 28.15 completed rounds per game, or 11.26 million main turns in 3.12 seconds, approximately 3.61 million main turns per second.

The games/sec and seats/sec calculations remain correct.

---

## C12 — The Championship does not isolate a 24-point search gain

**Affected:** HN 53, 56, 103–106; RD 172–175; X 125–140, 184–190; LI 23.

The following Championship results are correctly quoted.

| Strategy | Win share |
|---|---:|
| Hybrid | 44% |
| Over-Builder | 32% |
| GTO Eval 1-Ply | 20% |
| Noble Hunter | 4% |

But the causal interpretation is unsupported.

### Seat imbalance

I reproduced all eight reported fast-study strategy seat counts using the exact seeded PRNG and **14 worker threads**.

Under that configuration, `splendor_100k.rs:1501–1525` produces this allocation:

| Strategy | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|
| Hybrid | 28 | 28 | 28 | 16 |
| Over-Builder | 72 | 28 | 0 | 0 |
| GTO Eval 1-Ply | 0 | 44 | 56 | 0 |
| Noble Hunter | 0 | 0 | 16 | 84 |

The heuristic opponents retain fixed relative order. This is particularly damaging to interpretations of Noble Hunter's 4% result.

Additionally:

- The one-ply solver uses the same `evaluate_heuristic_4p` function, but the hybrid adds rollout policies, selective search, refinement and endgame handling.
- Championship Hybrid chooses `best_action()`. Mirror self-play samples its output distribution.
- The Championship exports no card-count or reservation statistics.

### Statistical uncertainty

With 100 games, a simple binomial approximation gives Hybrid's 44% result a standard error of roughly **4.96 percentage points**.

The observed Hybrid versus Over-Builder difference is 12 points. A simple mutually exclusive winner approximation gives a difference SE of approximately 8.63 points, only 1.39 SE.

**Exact fix:**

> In a separate 100-game Championship, Hybrid recorded 44% win share versus 32%, 20%, and 4% for the three benchmark leaders. The 24-percentage-point difference from the one-ply evaluator is descriptive. The experiment did not isolate the causal effect of search or regret refinement.

Replace “+24%” with “+24 percentage points.” The relative increase from 20% to 44% is 120%.

---

## C13 — Different experimental populations are being combined

**Affected:** HN 56, 106; RD 174–175; X 140, 186–190; LI 23.

> “cutting winning Tier-1 counts in half”

The figures originate from different datasets and denominators.

| Figure | Actual population |
|---|---|
| 10.91 T1 | All 49,842 one-ply seats in the fast study |
| 4.93 T1 | Mirror self-play winners |
| 5.13 T2 | Mirror self-play winners |
| 1.00 T3 | Mirror self-play winners |
| 4.96 reserves | Mirror self-play winners |
| 44% versus 20% | Championship participants |

The Championship does not show that Hybrid winners purchased 4.93 T1s. The 10.91 figure is also not restricted to winners.

**Exact fix:**

> Separately, winners in the 360-game Hybrid mirror study averaged 4.93 T1, 5.13 T2, 1.00 T3, and 4.96 reservation actions. The fast benchmark's one-ply evaluator averaged 10.91 T1 purchases across all its seats.

Remove claims that the Championship demonstrated the proposed causal card-composition change.

---

## C14 — The 4.27% blocker result does not prove mathematical kingmaking

**Affected:** HN 30–32, 94–95; RD 21–23, 160–161; X 14, 29, 35–42, 174–181; LI 12, 22.

The raw numbers are correct. The interpretation is not.

[bin/splendor_100k.rs:1375–1407](engine/src/bin/splendor_100k.rs#L1375) calculates the opponent win share by pooling all three opponents and dividing by three.

\[
\frac{100-4.27}{3}=31.91\%.
\]

This is an arithmetic consequence of the blocker's aggregate result. The study does not separately measure the targeted victim and the two uninvolved beneficiaries.

It also tests a complete aggressive-blocking strategy, whose other decisions differ from the comparison bots. It does not isolate early blocking.

The same Aggressive Blocker archetype scored **20.92%** in the more diverse fast benchmark.

**Exact fix:**

> In 19,992 games with one Aggressive Blocker against three one-ply evaluation bots, the blocker earned 4.27% win share. The other three seats averaged 31.91%. We did not isolate the marginal value of individual blocking moves.

Remove “mathematical suicide,” “proof,” “each passive bystander,” “free equity” and the claim that vector-valued search automatically avoids negative-EV blocking.

---

## C15 — The 15-VP statistic does not measure overtakes

**Affected:** HN 60, 140; RD 37–38, 49; X 146–153, 233–238.

> “hitting 15 VP only holds 53.6% of the time”

> “46.4% ... because equal-turns final-round overtakes”

The exporter records the maximum final VP, not the score or identity of the player triggering the final round.

[bin/splendor_100k.rs:1234–1246](engine/src/bin/splendor_100k.rs#L1234).

| Winning score | Games | Share |
|---|---:|---:|
| 15 | 193 | 53.61% |
| 16 | 100 | 27.78% |
| 17 | 47 | 13.06% |
| 18+ | 20 | 5.56% |
| **16+ combined** | **167** | **46.39%** |

A player can trigger the final round directly at 16, 17 or 18+ VP without anyone overtaking them.

**Exact fix:**

> In 360 mirror games, the winning score was exactly 15 in 193 games (53.61%) and at least 16 in 167 games (46.39%). The study did not track how often the initial 15-point trigger was overtaken.

---

## C16 — Incorrect standard-error comparison

**Affected:** HN 137–140; RD 38.

The individual-seat standard errors are correct.

\[
SE_{360}=\sqrt{0.25(0.75)/360}=2.282\text{ pp}
\]

\[
SE_{1000}=1.369\text{ pp}.
\]

However, the five-point P2–P1 difference is incorrectly compared with a single-seat standard error.

Under equal seat probabilities and one winner per game, the seat outcomes have negative covariance. The appropriate approximate null standard error for the difference is

\[
SE(P2-P1)=\sqrt{\frac{0.25+0.25}{360}}
=3.727\text{ pp}.
\]

Hence

\[
z\approx5/3.727=1.34.
\]

Shared wins and simulation dependence warrant additional qualification.

**Exact fix:**

> P2 led P1 by five percentage points in the mirror study. Under a simplified equal-seat multinomial model, the difference is approximately 1.34 standard errors from zero. The evidence is insufficient to establish a reliable seat advantage.

The average-VP ordering is correct, but its proposed causal explanation is unmeasured.

---

## C17 — Pure and mixed strategy percentages use incompatible denominators

**Affected:** RD 175; X 241–247.

[bin/splendor_100k.rs:1005–1021,1671–1679](engine/src/bin/splendor_100k.rs#L1671) exports:

\[
\text{pure\_pct}=\frac{N_\text{pure}}{N_\text{pure}+N_\text{mixed}}\times100
\]

\[
\text{mixed\_pct}=\frac{N_\text{mixed}}{N_\text{all phase decisions}}\times100.
\]

These cannot be presented as comparable proportions of all states.

There is also an unclassified category, such as a distribution with one action at 85% and three actions at 5%.

| Phase | Mixed / all decisions | Exported pure metric | Implied pure / all decisions |
|---|---:|---:|---:|
| R1–8 | 40.01% | 41.32% | ≈28.17% |
| R9–16 | 28.43% | 61.15% | ≈44.74% |
| R17+ | 25.37% | 63.01% | ≈43.21% |

The final column is reconstructed approximately from the rounded exports.

Exact reports are excluded from the classification numerators, while approximate endgame distributions can still contribute.

**Exact fix:**

> The share of phase decisions recorded with at least two actions receiving 10% or more declined from 40.01% early to 28.43% midgame and 25.37% late.

Remove the “63.01% pure” headline pending a corrected exporter. The data does not establish monotonically increasing purity.

---

## C18 — Arena 0% → 83.3% fails reproduction

**Affected:** HN 127–129; X 210–215; LI 24.

The supplied study JSON contains no Arena history, historical evaluation coefficients, or before-and-after experiment.

I ran the existing release binary twice using the documented settings:

```bash
engine/target/release/splendor-cli arena \
  --games 12 --sims 400 --expansions all
```

| Run | Result |
|---|---:|
| First | 4/12 = 33.3% |
| Second | 4/12 = 33.3% |
| Advertised | 10/12 = 83.3% |

The CLI uses three greedy prior-maximizing opponents, as shown in [splendor_cli.rs:325–402](engine/src/bin/splendor_cli.rs#L325).

The existing README repeats 83.3%, but that is not independent evidence.

The historical 0% result and attribution to a single coefficient change are unverified.

**Exact fix:**

> An early design concern was that overvaluing temporary gems could discourage purchases. The current evaluation gives permanent bonuses greater base weight than individual temporary tokens.

Remove the historical win-rate story unless archived binaries, seeds, configurations and results substantiate it.

---

## C19 — The claimed 10–14 ms latency is too broad

**Affected:** HN 118, 125; RD 132–135; LI 19.

I ran ten repetitions of the existing release CLI benchmark at 1,600 simulations, 400 refinement iterations and four threads.

| Preset | Median | Observed range |
|---|---:|---:|
| Base opening | 13 ms | 12–26 ms |
| Orient cascade | 17.5 ms | 15–21 ms |
| Strongholds conquest | 10 ms | 7–14 ms |
| Cities endgame | 49.5 ms | 46–70 ms |
| All expansions | 14 ms | 12–35 ms |

The Cities preset dispatches to Maxⁿ, which has a different computational budget.

The claimed browser latency of 30–90 ms is not established by either supplied JSON file. Browser latency also depends on hardware, workload, JIT warm-up and actual simulation count.

**Exact fix:**

> In a local ten-run release benchmark, the Base opening had a median solve time of 13 ms at 1,600 simulations, 400 refinement iterations and four threads. More complex positions and endgame searches took longer.

The reported 0.87 ms amortized study time is mathematically correct, but it measures aggregate throughput across concurrent games.

---

## C20 — Reservation statistics have multiple denominator and interpretation errors

**Affected:** HN 58, 90; RD 28–31, 85–92; X 65–85, 227–231; LI 23.

### Phase-rate correction

The quoted 22.90% and 19.18% are **visible reservations only**.

| Phase | Visible reserve | Blind reserve | Combined |
|---|---:|---:|---:|
| R1–8 | 22.90% | 0.05% | ≈22.95% |
| R9–16 | 19.18% | 0.14% | ≈19.32% |
| R17+ | 11.34% | 1.07% | ≈12.41% |

The early bucket includes Round 1. It is incorrect to attribute its rate specifically to Turns 2–8. The reconstructed combined reservation rate for Rounds 2–8 is approximately **26.09%**.

### Empty-Gold correction

The 0.402% measurement is

\[
P(\text{reserve}\cap\text{bank Gold}=0),
\]

not

\[
P(\text{reserve}\mid\text{bank Gold}=0).
\]

The number of opportunities with zero Gold is not exported.

### Other corrections

- 4.96 measures reservation actions per winning seat, including reservations without Gold.
- 3.214% measures visible reservations with calculated deficit ≥6, divided by all main decisions.
- There is no human comparison dataset establishing that humans reserve once per game or under-reserve.

Sources: `splendor_100k.rs:1195–1216,1263–1277,1862–1875`.

**Exact fix:**

> Mirror-study winners averaged 4.96 reservation actions. Visible reservations accounted for 22.90% of R1–8 decisions and 19.18% of R9–16 decisions. Reservations made with an empty Gold bank accounted for 0.402% of all main decisions.

---

## C21 — Incorrect opening definitions and first-purchase inference

**Affected:** HN 99–100; RD 25–26, 56, 63; X 48–58, 202–208.

**Board-hot definition:** [splendor_100k.rs:86–132](engine/src/bin/splendor_100k.rs#L86) requires at least **two** of the three highest-demand colors.

Demand includes all three visible card tiers, weighted 1.45, 1.05 and 0.45, alongside Noble alignment and cheap-T1 adjustments.

RD 26 incorrectly requires all three highest-demand colors. RD 56 omits Tier 3.

**First purchase:** The exporter stores only whether P1's first buy was T1. The complement of 61.11% is 38.89% **non-T1**, with no exported subdivision into T2/T3 or Gold usage.

The claim that these purchases were backed by Gold is unsupported. The showcase's own P3 first T2 purchase was made with zero Gold.

**Tempo:** Taking two instead of three tokens reduces immediate token intake by 33.3%. The draft's “giving up 50% gem tempo” is incorrect.

**Exact fix:**

> In 360 P1 openings, 335 selected three distinct gems containing at least two of the three highest-demand colors under our board-weighting heuristic. P1's first purchase averaged Round 4.38 and 4.91 printed gems. Of those first purchases, 61.11% were Tier 1.

Remove “solved script,” “always,” “never,” and categorical advice that other openings necessarily lose tempo.

---

## C22 — Seed 206 is mostly accurate, but the ending is misrepresented

**Affected:** HN 159; RD 94–99.

I checked the complete Showcase sequence, including seat order, rounds, top actions, final utilities and resource conservation across all 100 recorded states.

| Claim | Audit result |
|---|---|
| Seed 206 | Verified |
| 100 recorded main turns | Verified |
| Last played round 25 | Verified |
| JSON `total_rounds` | 26, due to counter increment |
| Winner P3 | Verified, zero-based winner index 2 |
| Scores in seat order | **12, 8, 15, 7** |
| Move 8 | P4 reserves red T2, 2 VP, 78.9% |
| Move 8 bank | Blue and Green both zero |
| Move 15 | P3 buys black T2, 1 VP, 99.9% |
| Move 15 EV advantage | 7.9 percentage points |
| Move 95 | P1 estimated equity 73.9% |
| Move 99 | P3 buys white T2, 2 VP, claims Noble |
| Move 99 exact flag | **False** |
| Move 100 exact flag | True |

The 73.9% estimate occurs on P3's Round 24 decision. P1's own Round 24 estimate was 84.3%.

At move 99, the selected action has rounded EV 100.0%, root equity 99.9%, and `endgame_exact: false`.

The showcase was deliberately selected from seeds 201–214 using interesting-game criteria and uses 420 simulations, 220 refinement iterations and four threads. See `bin/export_gto_game.rs:149–158,261–281`.

**Exact fix:**

> In the selected Seed 206 showcase, P3 won on Round 25 after 100 main turns. Final scores were P1 12, P2 8, P3 15, P4 7. On move 99, P3 bought a two-point white Tier-2 card and claimed a three-point Noble. The solver estimated the action at 100.0% EV after rounding.

---

## C23 — The late zero-VP T1 metric is narrower than advertised

**Affected:** HN 97–100; RD 83, 183.

The 49.48% figure is correctly quoted but incompletely defined.

`bin/splendor_100k.rs:1105–1125` increments the numerator only for **visible** T1 purchases that:

- Occur at Round 15 or later.
- Award zero printed VP.
- Do not supply the single missing bonus for a visible Noble under the implemented check.

The reserved-purchase branch at lines 1149–1173 increments the total T1 denominator but does not increment the late-zero-VP numerator.

No aggregate actual token-payment distribution is exported.

**Exact fix:**

> Visible zero-VP T1 purchases at Round 15+, excluding purchases detected as immediately completing a Noble requirement, accounted for 49.48% of all T1 purchases. Whether these purchases reflect efficient discounts or evaluation bias remains an open question.

The stated explanation that these purchases typically cost 0–1 tokens is plausible but unmeasured.

---

## C24 — The 4-simplex terminology is mathematically wrong

**Affected:** RD 150; X 27; LI 12.

Four nonnegative coordinates summing to one define

\[
\Delta^3=\{u\in\mathbb R_{\ge0}^4:\sum_i u_i=1\}.
\]

This is a **three-dimensional simplex embedded in four-dimensional space**, geometrically a tetrahedron.

A 4-simplex has five vertices.

**Exact fix:**

> Four-player win shares lie on the three-dimensional probability simplex Δ³.

HN 94 and RD 160 already use the correct notation.

Also replace HN 30 and RD 22's “costing your opponent a turn gives you a turn.” Zero-sum utility means opposing payoff changes cancel. It does not imply a literal transfer of turns.

---

## C25 — Unsupported licensing, exhaustive testing and reproducibility claims

**Affected:** HN 5, 110–112, 150–159; RD 40, 119, 124; X 160, 193; LI 30.

### MIT licensing

No tracked `LICENSE` or `COPYING` file was found. `engine/Cargo.toml` has no declared license.

RD 40's “all MIT/open-source” is unsupported.

**Fix:** Remove MIT until a license is actually supplied. Use “source available” subject to verifying public repository access.

### Test coverage

[lib.rs:22–179](engine/src/lib.rs#L22) contains seven tests covering catalog counts, eight selected expansion configurations, selected mechanics, determinization and solver output invariants.

It does not exhaustively test all 120 card definitions or every expansion interaction. `rules.rs` contains the implementation rather than an exhaustive unit-test suite.

**Fix:**

> The repository includes catalog-count checks, randomized games across selected expansion configurations, targeted rules tests and solver-output sanity checks.

### Reproducibility

The study uses `available_parallelism()`. Thread count influences strategy selection, game seeds, Championship seat distribution and the number of blocker games.

The blocker harness performs

\[
T\lfloor20,000/T\rfloor
\]

games. The archived result matches 14 workers and 19,992 games.

**Fix:**

> The repository includes the seeded study harness and archived results. Exact numerical reproduction depends on worker count and build configuration. The archived strategy counts match a 14-worker run.

Remove the unconditional one-minute reproduction guarantee.

# 2. MINOR PRECISION IMPROVEMENTS

| Location | Issue | Recommended correction |
|---|---|---|
| HN 36, 111; RD 110–130; X 199; LI 14 | LOC scope | **10,319 tracked Rust source lines**. The working tree contains 11,282 including untracked `mine_puzzles.rs` (963 lines). |
| RD 110 | “0 crates” | “Zero external crates.” The package itself builds Rust crates. |
| HN 39; RD 124; LI 17 | Twelve sequential phases | Twelve enum variants, including `GameOver`, with branching and optional transitions. A turn does not traverse all twelve. |
| HN 39 | “thousands of compound branches” | Plausible combinatorial motivation, but no branching-factor measurement is supplied. |
| HN 40, 111; RD 125, 139 | Worker pool / lock-free | Scoped independent worker trees with root-statistics aggregation. Threads are spawned per multithreaded solve. |
| HN 70 | Every root move estimated through MCTS | Unvisited root actions receive fallback leaf evaluation. |
| HN 71 | 65/35 on every leaf | Correct for ordinary depth-limited leaves. Terminal states return terminal utilities directly. |
| HN 74 | PPAD-hardness | General equilibrium-computation complexity does not establish a complexity result for this fixed Splendor implementation. Remove the parenthetical. |
| HN 87–91 | Strategy fusion | PIMC solves sampled worlds separately. SO-ISMCTS shares action-history statistics, mitigating some fusion. Avoid universal statements about all determinization methods. See [Cowling et al.](https://eprints.whiterose.ac.uk/id/eprint/75048/1/CowlingPowleyWhitehouse2012.pdf). |
| HN 90 | Unseen deck order is private information | Distinguish unresolved chance from opponent-private blind reserves. |
| HN 94 | Paranoid search is always pathological | Describe it as a pessimistic coalition model whose usefulness depends on the objective. |
| HN 100, 129; RD 183 | Every bonus receives 1.80 late | 1.80 is the base coefficient after Round 22, before demand weighting and diminishing returns above five bonuses. |
| HN 103 | Adaptive 3–5 T1 potentially grouped with 18.57% | Adaptive scored **23.16%**. The 5–6 T1 archetype scored 18.57%. |
| HN 105; RD 173 | All benchmark bots described as one-ply | One archetype evaluates successor states exhaustively. The other seven use action-scoring heuristics. |
| HN 110–112 | Compile anywhere, in seconds, avoiding 150 crates | Keep the dependency claim. Remove unbenchmarked time, platform and hypothetical dependency counts. |
| HN 124 | Three shuffled decks | Three sampled deck configurations, each potentially containing six decks. |
| HN 124 | “up to ≥45 sims” | The six highest estimated-EV contenders are topped up to **at least 45 total visits** if needed. |
| HN 124; LI 27 | Eliminate Winner's Curse | CRN resampling is intended to reduce variance. It does not eliminate selection bias. |
| HN 124 | Default 480 browser simulations | Function default is 480. The local demo's `index.html:799` requests **750 manually and 360 during autoplay**, with 220 refinement iterations. Playoff simulations can exceed those budgets. |
| HN 125; RD 140 | WASM is trivial and faster | A proposed port requiring work on threading, networking, timing, bindings and benchmarking. |
| HN 129 | Gold always 0.46 | Gold is 0.46 normally and 1.15 with the relevant Trading Post, with additional synergy scoring. |
| HN 132 | Alpha-beta requires exactly zero-sum utility | Standard alpha-beta applies to scalar minimax with opposing objectives, including constant-sum games after normalization. |
| HN 134; RD 167 | Four to six determinizations | Six normally, four in final-round hidden positions, and one when `has_hidden` is false. |
| HN 148; RD 128, 178; LI 15 | MPS training provenance | The model supports and preferentially selects MPS. Actual device provenance is not established by the supplied model definition. |
| HN 148 | Heuristic outperforms lightly trained network | No comparable speed or accuracy experiment is supplied. Remove or provide results. |
| RD 35; X 98 | 6.7% of winners finish rainbow | **6.74% of all 1,440 seats**, or 97 seats. Winner-only rainbow share is unavailable. |
| RD 63, 76 | Average first-tier purchase rounds | Conditional on seats that purchased each tier. |
| RD 80–82; X 100 | T1 count U-curve proves flexibility | Describe a roughly U-shaped observational association. Final card count is outcome-dependent, with small extreme bins and substantial selection effects. |
| RD 85–92; X 77–85 | “Nine” behaviors | Reddit lists eight individual metrics in that section. X lists seven. Rename or correct counts. |
| RD 91; X 85 | Overflow rate | The counter records turns with a nontrivial discard decision. Forced single-action discards can bypass it. |
| RD 129 | Non-destructive branching | `server.rs:91–98` truncates the alternate future when branching. Use “timeline replay with branching that replaces the previous future.” |
| RD 138 | 2–4× speedup | Unmeasured hypothesis. Other `Vec` fields, including reserved Nobles and board tile collections, must also be addressed before making the entire state `Copy`. |
| RD 139–141 | Shared trees, automatic SIMD and expected acceleration | Present as optimization proposals requiring profiling. |
| X 48, 58, 208, 218–231 | Human behavior and universal best-play advice | The datasets contain simulated policies only. Frame as hypotheses for human players. |
| LI 37 | LinkedIn PDFs drive 2–3× dwell time | No supporting evidence supplied. Remove. |

### Neural architecture terminology

HN 44, 142–148; RD 177–180; LI 15.

The neural architecture is substantially accurate, with four qualifications.

1. [training/model.py:65–72](training/model.py#L65) emits raw logits and regret predictions. Legal masking and value softmax occur downstream in Rust.
2. The 256 action indices are a compact encoding with collisions, including hashed Stronghold movements. They are not a unique action identifier for every possible move.
3. [training/export_weights.py:13–20](training/export_weights.py#L13) exports JSON decimal numbers rounded to six places, which Rust loads into `f32`. “Raw float32 JSON” is imprecise.
4. The training code distills solver-generated regret targets. Calling it a full implementation of canonical [Deep CFR](https://proceedings.mlr.press/v97/brown19b.html) overstates what is demonstrated. Rust's `action_regrets` output is not used to guide the demonstrated search path.

**Recommended wording:**

> An optional PyTorch residual MLP predicts policy logits, four seat-relative value logits and action advantages. Rust loads JSON-exported weights, masks policy outputs to legal actions and rotates normalized values back into absolute seat order. Training includes solver-generated policy and positive-advantage targets.

### X launch readiness

All 12 flagship tweets and all 10 standalone posts exceed 280 characters under a conservative plain-text count after stripping Markdown formatting and shortening URLs.

The resulting lengths range from approximately **284 to 383 characters**. Shorten them if targeting standard-length posts.

The referenced seven chart files and three MP4 clips exist locally. The two referenced carousel directories were absent during inspection. Their visual contents were outside this technical source audit.

# 3. VERIFIED STRONG CLAIMS

## A. Benchmark results

The eight-strategy leaderboard is correctly represented, subject to the qualification about heuristic versus one-ply behavior.

| Rank | Strategy | Seats | Win share | Average T1 |
|---:|---|---:|---:|---:|
| 1 | Over-Builder | 49,951 | 52.15% | 9.46 |
| 2 | GTO Eval 1-Ply | 49,842 | 51.53% | 10.91 |
| 3 | Noble Hunter | 50,081 | 28.39% | 7.68 |
| 4 | Adaptive Hybrid | 49,985 | 23.16% | 5.74 |
| 5 | Aggressive Blocker | 50,106 | 20.92% | 2.90 |
| 6 | 5–6 T1 Engine | 49,770 | 18.57% | 5.56 |
| 7 | Two-Color Specialist | 50,029 | 4.85% | 3.55 |
| 8 | Big-Money Rush | 50,236 | 0.64% | 0.79 |
| | **Total** | **400,000** | | |

The following arithmetic is correct:

- 100,000 Base games.
- 400,000 player seats.
- 3.12 seconds of recorded benchmark time.
- Approximately **32,051 games/sec**.
- Approximately **128,205 seats/sec**.
- 360 mirror games and 1,440 seats.
- 40,072 recorded main decisions in 34.82 seconds.
- Approximately **0.869 ms amortized per main decision**.

These are archived measurements. The study JSON does not independently establish the original CPU model or build flags.

## B. Opening statistics

All reported P1 opening percentages are numerically correct.

| Action | Count | P1 share | All-seat share |
|---|---:|---:|---:|
| Board-hot distinct gems | 335 | 93.06% | 92.01% |
| Other distinct gems | 21 | 5.83% | 6.81% |
| Take two identical | 3 | 0.83% | 0.21% |
| Reserve T1 | 0 | 0.00% | 0.00% |
| Reserve T2 | 1 | 0.28% | 0.42% |
| Reserve T3 | 0 | 0.00% | 0.56% |
| Blind reserve | 0 | 0.00% | 0.00% |

Combined P1 Take-3 rate:

\[
356/360=\mathbf{98.8889\%}.
\]

All-seat first-turn reservation rate:

\[
14/1440=\mathbf{0.9722\%}.
\]

The P1 Rounds 1–5 action distribution is also correctly transcribed from the study, including the 54.78% distinct-gem action bucket and 24.17% visible reservation share.

A useful statistical qualification for HN is that zero occurrences in 360 observations still permit an approximate one-sided 95% upper probability of 0.83%.

## C. Winner anatomy

RD 66–74 correctly reproduces the study's winner and non-winner averages.

| Metric | Winners | Non-winners |
|---|---:|---:|
| VP | 15.73 | 10.48 |
| Cards | 11.05 | 9.48 |
| T1 | 4.93 | 4.40 |
| T2 | 5.13 | 4.57 |
| T3 | 1.00 | 0.51 |
| Nobles | 0.60 | 0.05 |
| Reservation actions | 4.96 | 4.81 |
| Highest color stack | 3.82 | 3.49 |

The apparent discrepancy between 11.05 total cards and the sum of rounded tier averages, 11.06, is consistent with independent rounding.

The approximate 12× Noble ratio follows from the rounded means. Use “about 12×,” since the underlying unrounded ratio is unavailable.

Noble winner shares are correct:

- Zero Nobles — **52.78%**
- One Noble — **36.81%**
- Two or more — **10.42%**

The percentages sum to 100.01% solely because of rounding.

## D. Phase T1 share — verified

This particular claim survives scrutiny.

The phase data and rounded T1 telemetry jointly support the following counts.

| Phase | Decisions | T1 buy rate | Reconstructed T1 purchases |
|---|---:|---:|---:|
| R1–8 | 11,520 | 13.16% | 1,516 |
| R9–16 | 11,520 | 13.89% | 1,600 |
| R17+ | 17,032 | 20.03% | 3,412 |
| **Total** | **40,072** | | **6,528** |

\[
\frac{3412}{6528}=52.2672\%\approx\mathbf{52.3\%}.
\]

The phase percentages alone permit a small rounding ambiguity. Cross-checking the independently rounded 49.48% late-zero-VP and 35.23% clunky-T1 measurements resolves it consistently to 6,528.

Other correctly quoted statistics:

| Metric | Verified value |
|---|---:|
| First T1 purchase | R7.41 |
| First T2 purchase | R8.17 |
| First T3 purchase | R20.20 |
| Midgame T2 buys | 19.42% |
| Midgame T1 buys | 13.89% |
| Printed cost ≥5, zero-VP T1 | 35.23% of T1 buys |
| Restricted late zero-VP metric | 49.48% of T1 buys |
| Blind reservations | 0.512% |
| Empty-Gold reservations | 0.402% |
| Visible reservations with deficit ≥6 | 3.214% |
| Recorded discard events | 6.50% |

## E. T1 distribution

The unusual descriptive pattern is real in the supplied study.

| Final T1 count | Seats | Conditional win share |
|---|---:|---:|
| 0 | 17 | 47.06% |
| 1 | 72 | 26.39% |
| 2 | 158 | 24.05% |
| 3 | 242 | 19.83% |
| 4 | 263 | 19.39% |
| 5 | 255 | 24.31% |
| 6 | 186 | 24.19% |
| 7 | 118 | 29.24% |
| 8 | 70 | 32.86% |
| 9+ | 59 | 53.39% |

Verified:

- **57.22%** of winner share comes from seats finishing with 3–6 T1s.
- The modal winning count is five T1s, representing **17.22%** of winner share.
- The zero-T1 and 9+-T1 endpoint percentages are correct.
- Shared ties explain fractional win shares.

The numerical pattern is publishable as an observation. It does not establish that deliberately targeting either endpoint improves results.

## F. Seat-order statistics

| Seat | Fast win share | Mirror win share | Mirror average VP |
|---|---:|---:|---:|
| P1 | 26.21% | 22.36% | 12.16 |
| P2 | 25.20% | 27.36% | 12.04 |
| P3 | 24.77% | 26.81% | 11.67 |
| P4 | 23.82% | 23.47% | 11.36 |

All quoted values are correct. The inversion between average points and win share is a legitimate descriptive result.

## G. Rust architecture

The strongest engineering claims are well supported.

| Claim | Verification |
|---|---|
| Zero external Cargo dependencies | Confirmed |
| Release LTO | `lto = true` |
| Code generation units | `codegen-units = 1` |
| Optimization | `opt-level = 3` |
| Xoshiro256++ | Confirmed |
| SplitMix64 seeding | Confirmed |
| Fisher–Yates shuffle | Confirmed |
| Custom recursive-descent JSON parser | Confirmed |
| Multithreaded `TcpListener` server | Confirmed |
| Static asset serving | Confirmed |
| Four-player `[f64; 4]` search values | Confirmed |
| Scoped independent MCTS workers | Confirmed |
| Availability-damped PUCT in Rust | Confirmed |
| Optional pure-Rust NN inference | Confirmed |
| Runtime model selection and loading | Confirmed |
| Four expansion configuration flags | Confirmed |
| Twelve `TurnPhase` variants | Confirmed |
| Seven colored tokens per color, five Gold | Confirmed |
| Equal-turn final round and fewest-card tiebreak | Confirmed |

All individual Rust line counts quoted in RD 122–130 and HN 111 match `wc -l`.

| File | Verified lines |
|---|---:|
| `rng.rs` | 62 |
| `json.rs` | 319 |
| `is_mcts.rs` | 470 |
| `cfr.rs` | 393 |
| `endgame.rs` | 266 |
| `nn_bridge.rs` | 240 |
| `server.rs` | 947 |
| `splendor_100k.rs` | 1,917 |
| `types + data + state + rules` | 2,944 |
| **All tracked Rust source** | **10,319** |

## H. Neural dimensions

The feature arithmetic is exact.

| Feature group | Dimensions |
|---|---:|
| Global | 16 |
| Four rotated players | 96 |
| Eighteen board slots | 72 |
| Five Nobles | 10 |
| Three Cities | 24 |
| Relative race | 6 |
| **Total** | **224** |

I also inspected both local exported model snapshots. Both contain the advertised 224-input, 256-hidden, two-residual-block architecture, with output dimensions 256/4/256.

Confirmed in [is_mcts.rs:369–447](engine/src/solver/is_mcts.rs#L369):

- 70% neural policy and 30% heuristic prior.
- 75% neural value and 25% heuristic value for the static neural evaluation.
- The static value is subsequently blended with rollout evaluation.

The neural pipeline is optional. The archived 100k and mirror studies pass `None` for neural weights.

# 4. Recommended publication positioning

The strongest defensible engineering narrative is:

> I built a four-player Splendor solver in 10,319 lines of dependency-free Rust. It combines information-set Monte Carlo tree search, a restricted regret-matching refinement stage and selective Maxⁿ endgame search.
>
> A 100,000-game heuristic benchmark completed in 3.12 seconds. Separately, I recorded 40,072 main decisions across 360 hybrid self-play games.
>
> In a 100-game comparison against the three leading benchmark strategies, the hybrid earned 44% win share. The experiment has seat-order and sample-size limitations, and the solver makes no full-game equilibrium guarantee.

That remains a compelling Show HN submission without relying on unproven mathematical guarantees.

**Verification limitation:** I reproduced the targeted Arena, native latency and browser legality checks using the available local executable and source. The sandbox approval request for an isolated instrumented rebuild failed, so I could not independently regenerate the complete study or run the Rust test suite. Public deployment status, historical training performance and original hardware provenance remain unverified.

**Final assessment:** The empirical and systems work supports a strong launch after correcting the mathematical framing, measurement denominators, browser parity claims and causal interpretations. The browser legal-action defect and hidden-information leakage deserve particular attention before presenting the results to r/MachineLearning.

