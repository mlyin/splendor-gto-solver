# VERDICT — NEEDS_FIXES

**I would not publish the essay unchanged.** Most of the underlying measurements are accurate, including all eight leaderboard rows, the mirror-game build statistics, and the expansion summary tables. Several headline conclusions, however, misinterpret those measurements.

The most consequential errors are the superseded T3 conversion statistic, the incorrect Championship experimental design, the misreported showcase equity peak, the interpretation of Strongholds disruption rates, and overstatements about solver exactness and information safety.

I checked all 259 lines against the requested files, compared baseline `967a190` with merged Wave 2 `3f6348d`, inspected the additional uncommitted neural-network changes, and independently reran several benchmarks.

## Independent reproduction results

| Test | Archived result | My rerun | Verdict |
|---|---:|---:|---|
| Wave 2 hidden-deck invariance | 0/100 | 0/100 | PASS |
| Original 360 opening calibration | 345/360 | 345/360 | PASS |
| Fresh 1,440 opening calibration | 1,350/1,440 | 1,350/1,440 | PASS |
| Wave 2 Championship | 262.5/480 | 262.5/480 | PASS |
| Wave 2 T3 conversion | 350/1,125 | 350/1,125 | PASS |
| Original JS illegal PUCT selections | 302/91,206 | 302/91,206 | PASS |
| Patched JS illegal PUCT selections | 0% | 0/88,081 | PASS |
| Rust debug tests | 10 passed | 10/10 | PASS |
| Rust release tests | 10 passed | 10/10 | PASS |
| Companion T1 endgame probe | 50.2% | 50.2% | PASS |

The Rust reruns used existing compiled binaries. The JavaScript checks used in-memory instrumentation of the historical and current source. I independently reproduced all eight 100k archetype seat counts using the seeded Rust PRNG algorithm and 14 workers.

---

# CRITICAL ERRORS

## C01 — The baseline T3 headline uses the known-buggy measurement

**Lines 127, 137**

> “the 73.2% T3 Call Option”

> “only 26.8% (326 / 1,218) of those first-reserved Tier-3 cards were ever bought later!”

The Wave 2 measurement correction recovered four purchases previously missed because blind reserves were assigned sentinel card ID `255`.

| Metric | Original | Corrected |
|---|---:|---:|
| Purchased | 326 | **330** |
| Unpurchased | 892 | **888** |
| Conversion | 26.77% | **27.09%** |
| Unpurchased share | 73.23% | **72.91%** |

Line 204 already uses the corrected result, creating an internal inconsistency.

**Ground truth:** `wave2_upgrade_benchmark.json → t3_reserve_probe_360.baseline`, `t3_reserve_probe.rs:105–122`.

**Exact fix**

> **Discovery 2: Surgical Gold-Reserve Cadence — and the 72.9% T3 Call Option**
>
> After correcting blind-reserve card tracking, 330 of 1,218 first-reserved Tier-3 cards were purchased later (27.09%). The remaining 888 (72.91%) went unpurchased.

Also qualify the call-option explanation as a hypothesis. The measurement does not establish that players intentionally reserved those cards primarily for Gold or denial.

---

## C02 — The 480-game Championship design is mathematically impossible as written

**Line 206**

> “120 boards × 4 seat rotations × all 6 opponent permutations”

That multiplication produces **2,880 games**.

The actual implementation is:

```rust
let board_idx = g / 4;
let hybrid_seat = g % 4;
let perm = PERMS[board_idx % 6];
```

Each board receives one opponent permutation, with permutations cycled evenly across the 120 boards. Each board is played four times.

| Dimension | Actual design |
|---|---:|
| Distinct boards | 120 |
| Hybrid seat assignments per board | 4 |
| Opponent permutations per board | 1 |
| Distinct permutations across experiment | 6 |
| Boards per permutation | 20 |
| Games per permutation | 80 |
| Total games | **480** |

The experiment is globally balanced but incompletely crossed by board and opponent permutation.

**Ground truth:** `bench_wave2.rs:494–505, 519–534`.

**Exact fix**

> The Championship comprised 120 boards played four times each, with Hybrid occupying every seat once per board. All six opponent permutations were distributed evenly across the 120 boards, with 20 boards assigned to each permutation.

---

## C03 — P1 Championship performance did not hold steady

**Line 206**

> “while P1/P2 held steady at 53.3% / 53.3%”

| Seat | Baseline | Upgraded | Change |
|---|---:|---:|---:|
| P1 | 55.0% | 53.3% | −1.7 pp |
| P2 | 53.3% | 53.3% | 0.0 pp |
| P3 | 45.0% | 52.9% | +7.9 pp |
| P4 | 45.0% | 59.2% | +14.2 pp |

My rerun confirmed upgraded seat-equivalent wins of 64, 64, 63.5 and 71 out of 120.

**Exact fix**

> P1 declined slightly from 55.0% to 53.3%, P2 remained at 53.3%, and the largest observed gains came in P3 and P4.

Avoid implying statistical significance. The aggregate JSON lacks the paired board-level outcomes necessary for a proper uncertainty estimate.

---

## C04 — Championship deltas contain rounding and comparison errors

**Lines 199–204**

Several deltas are computed by subtracting rounded percentages.

| Claim | Essay | Recomputed |
|---|---:|---:|
| Original 360 hot Take-3 improvement | +2.77 pp | **+2.78 pp** |
| Fresh 1,440 hot Take-3 improvement | +2.01 pp | +2.01 pp |
| Hybrid Championship improvement | +5.11 pp | **+5.10 pp** |
| Over-Builder change | −5.10 pp | −5.10 pp |
| Frozen 1-Ply change | −33.86 pp | **−0.94 pp** |
| Upgraded Hybrid advantage over Frozen 1-Ply | 33.86 pp | **33.85 pp** |
| T3 conversion improvement | +4.02 pp | +4.02 pp |

The archived Wave 2 JSON itself reports `5.11`, but the underlying counts give:

\[
100\frac{262.5-238}{480}=5.1041667\text{ pp}.
\]

Line 203 additionally confuses a between-version change with a within-version performance gap.

**Exact fix:** Use the recomputed deltas above. Keep **24.5 additional win equivalents** and **54.69%** unchanged.

There is also an inconsistent hardcoded `45.68% rotated` reference in `bench_wave2.rs:616`. The supplied JSON's 238/480 baseline supports **49.58%**. The essay correctly uses that baseline.

---

## C05 — The 100k leaderboard was randomized, not seat-rotated

**Line 75**

> “100,000 seat-rotated four-player Base games”

The harness samples four distinct strategies from eight without replacement for each game using a partial Fisher–Yates shuffle. It does not replay the same board under rotated assignments.

I independently reproduced the exact strategy allocations:

| Strategy | Seats |
|---|---:|
| Over-Builder | 49,951 |
| GTO Eval | 49,842 |
| Noble Hunter | 50,081 |
| Adaptive Hybrid | 49,985 |
| Aggressive Blocker | 50,106 |
| 5–6 T1 | 49,770 |
| Two-Color | 50,029 |
| Big-Money | 50,236 |
| **Total** | **400,000** |

The separate 19,992-game blocker experiment genuinely rotates the blocker seat.

**Ground truth:** `splendor_100k.rs:1312–1325, 1375–1395`.

**Exact fix**

> We ran 100,000 four-player Base games, randomly selecting and seating four distinct strategies from the eight archetypes in each game.

---

## C06 — The showcase game's equity peak is wrong

**Line 177**

> “Player 1 peaks at 84.3% estimated equity on Round 24”

The actual P1 equity sequence is:

| Move | Acting player | P1 root equity |
|---|---|---:|
| 92 | P4 | 81.2% |
| 93 | P1 | 84.3% |
| 94 | P2 | **86.0%** |
| 95 | P3 | 73.9% |
| 96 | P4 | 71.9% |
| 97 | P1 | 41.0% |
| 98 | P2 | 0.0% |

84.3% was P1's highest equity **on their own turn**. The overall peak was 86.0%.

The finishing sequence also deserves explicit separation of action EV and root equity:

| Move | Top action EV | Root equity for P3 | `endgame_exact` |
|---|---:|---:|---|
| 99 | 100.0% | 99.9% | false |
| 100 | — | 100.0% | true |

Move 99 used the general Hybrid search path.

**Ground truth:** `gto_showcase_game.json → steps[92…99]`.

**Exact fix**

> P1's estimated equity reached 84.3% on Move 93 and peaked at 86.0% on Move 94, before falling to 73.9% on Move 95. On Move 99, P3 bought a two-point White T2 and claimed a three-point Noble, reaching 15 VP. The chosen action had 100.0% rounded estimated EV, with `endgame_exact: false`. P4's final Move 100 was flagged exact.

---

## C07 — The showcase paragraph incorrectly attributes aggregate mixing statistics

**Line 179**

> “You can also watch how the solver's mixing profile behaves across the game”

The quoted 40.01%, 28.43%, and 25.37% are aggregate results from the 360-game mirror study.

They do not describe Seed 206.

| Phase | 360-game study | Seed 206, reconstructed from displayed frequencies |
|---|---:|---:|
| R1–8 | 40.01% | 15/32 = **46.88%** |
| R9–16 | 28.43% | 8/32 = **25.00%** |
| R17+ | 25.37% | 5/36 = **13.89%** |

The showcase exports rounded top-five frequencies, so its reconstruction is approximate.

The baseline exporter also excludes exact reports from the mixed-decision numerator while retaining them in the phase denominator.

**Ground truth:** `splendor_100k.rs:1003–1020, 1677–1678`.

**Exact fix**

> Across the separate 360-game mirror study, the share of all phase decisions recorded with at least two actions receiving 10% or more strategy weight declined from 40.01% early to 28.43% midgame and 25.37% late.

---

## C08 — The Wave 2 late-T1 statistic has the wrong numerator definition

**Line 216**

> “51.24% were late R15+ 0-VP visible T1 buys”

The upgraded exporter counts **both visible and reserved purchases**. It also removes the baseline Noble-completion exclusion.

| Measurement | Baseline 360 | Upgraded 1,000 |
|---|---|---|
| Round threshold | ≥15 | ≥15 |
| Printed points | 0 | 0 |
| Visible purchases | Included | Included |
| Reserved purchases | Excluded | Included |
| Immediate Noble completion | Excluded by heuristic | Included |
| Result | 49.48% | 51.24% |

**Ground truth:** `splendor_100k.rs:1105–1125, 1161–1173`, `study_wave3.rs:319–357`.

**Exact fix**

> Across all Tier-1 purchases, 51.03% occurred in Round 17 or later. Separately, 51.24% were zero-point Tier-1 purchases in Round 15 or later, including both visible and reserved cards.

The 49.48% and 51.24% measurements should not be directly compared without harmonizing their definitions.

---

## C09 — The late-game experiment does not rule out evaluation bias

**Line 216**

> “Late-game heavily discounted Tier-1 pickups aren't just an eval artifact — they are a durable structural feature of competitive 4-player Splendor!”

Wave 2 suppresses the permanent-engine scoring term when:

```rust
!state.expansions.cities && max_pts >= 13
```

That condition differs from `round >= 17`.

Many Round-17+ purchases occur before anybody reaches 13 VP. Other evaluation terms, action priors, rollout policies and search limitations remain. The study does not export the paid cost of every late T1 purchase either.

**Ground truth:** merged `eval.rs:168–177, 287–296, 456–465`, `study_wave3.rs:319–357`.

**Exact fix**

> Late Tier-1 purchasing remained common after the evaluator changes. This suggests that the original permanent-engine weight alone does not explain the pattern, although further controlled ablations are needed to separate strategic value from residual evaluation and search biases.

---

## C10 — “Exact Maxⁿ” and “forced wins” require narrower definitions

**Lines 59, 194, 210, 217**

> “120 3-world Full-Orbit CFR + Exact Max^n”

The general endgame module remains selective, budget-limited PIMC-Maxⁿ.

| Implementation detail | Merged Wave 2 |
|---|---|
| Normal endgame depth | 4 |
| Final-round depth | 5 |
| Nominal determinizations | 6 / 4 |
| Normal heuristic node budget | 18,000 per determination, divided by root action |
| Non-final branching | Up to 6 or 5 |
| Final-round branching | No explicit branch cap |
| Near-unit early exit | ≥ 1 − 10⁻⁹ |
| Forced-win flag | Best estimated EV ≥ 0.995 |
| Exact flag | `all_exact && !has_hidden` |

Under Wave 2's implementation, `has_hidden` is true unless the state is in the final round, P4 is acting, and no opponent has a hidden reserve.

The **571 exact flags and 1,302 forced-win flags are correctly quoted**. They are separate counters. A forced-win flag does not require exact search.

**Ground truth:** `endgame.rs:77–85, 102–123, 154–164, 209–265`, `study_wave3.rs:274–280`.

**Exact fix**

> The upgraded study used 200 SO-ISMCTS simulations and 120 iterations of three-world local RM+ refinement on the general path, with selective PIMC-Maxⁿ endgame dispatch. The engine emitted 571 exact-search flags and 1,302 estimated forced-win flags, the latter defined by a best-action EV of at least 99.5%.

---

## C11 — The root-gap comparison uses different populations

**Lines 113, 217**

> “mean local root gap tightened to 0.029%”

Both reported numbers are correct individually. Their denominators differ.

| Study | Mean reported gap | Included reports |
|---|---:|---|
| Baseline 360 | 0.090 pp | Non-exact main solver reports |
| Upgraded 1,000 | 0.029 pp | All main solver reports |

For the refiner the metric is:

\[
g=\max_{a\in A_{\mathrm{retained}}}Q_p(a)
-\sum_a \sigma_p(a)Q_p(a).
\]

For the endgame path it uses the endgame action values and corresponding exponential mixture.

A smaller value can arise mechanically from sharper strategy weights or a lower logit temperature. It does not establish improved equity calibration, lower global exploitability, or closer Nash convergence.

**Ground truth:** `cfr.rs:262–304`, `hybrid.rs:201–265`, `splendor_100k.rs:1005–1012`, `study_wave3.rs:274–280, 664`.

**Exact fix**

> The upgraded study reported a mean local root-selection gap of 0.029 percentage points across all main decisions. The baseline reported 0.090 percentage points across non-exact solver reports. These are internal action-selection metrics collected under different averaging conventions.

---

## C12 — The essay overstates hidden-information safety

**Lines 7, 189, 194, 198, 210, 245**

> “100% eliminated”

> “With the upgraded, leak-free solver merged”

The Rust fix is real and independently reproduced. The test checks whether reversing each unseen Base deck on 100 opening positions changes:

- The selected best action.
- P1 root equity by more than \(10^{-9}\).

It does not test every policy probability, arbitrary midgame positions, opponent information sets, expansion interactions, or information-set consistency throughout the tree.

The three sampled CFR worlds also maintain independent opponent decision nodes. Equivalent opponent information sets are not constrained to share strategies across worlds.

**Ground truth:** `bench_wave2.rs:470–484`, `state.rs:269–301`, `cfr.rs:199–225`.

**Exact fix**

> Wave 2 eliminated all observed sensitivity in our 100-deal opening deck-reversal test, reducing failures from 100/100 to 0/100. The solver remains a determinization-based approximation with independently modeled continuation worlds.

---

## C13 — The JavaScript legality patch does not establish Rust-equivalent information safety

**Lines 194, 245**

> “0% illegal internal sim picks”

The specific legality repair works.

I reproduced the historical test using Base Seed 42, 750 simulations, 220 refinement iterations, and 45 successive highest-frequency moves.

| Version | Illegal action keys | Total PUCT selections |
|---|---:|---:|
| Historical `d07d507` | 302 | 91,206 |
| Patched JavaScript | 0 | 88,081 |

The patched JS regenerates legal non-root actions, maps them to cached edges and applies the current legal action object. Its exploration bonus uses:

\[
U=1.45P(a)\frac{\sqrt{\mathrm{availability}(a)}}{1+N(a)}.
\]

Rust additionally clamps an availability scaling factor, so the implementations are related but different.

**Important remaining limitation:** JS `buildSubChild` still clones the concrete root and evaluates one opponent's top three replies. It does not implement Rust's three-world, three-opponent refinement.

I independently reversed the hidden Base decks on Seed 42:

| JavaScript input | P1 root equity |
|---|---:|
| Original hidden order | 26.640734% |
| Reversed hidden order | 26.584240% |

The selected action stayed the same, but the estimated equity changed by approximately **0.05649 pp**.

**Ground truth:** `solver-engine.js:954–1014, 1093–1108`, `is_mcts.rs:259–285`.

**Exact fix**

> The browser patch eliminated stale-edge legality failures in the repeated Seed 42 test, with 0 invalid action keys across 88,081 PUCT selections. The JavaScript port retains a simplified search and refinement architecture and has not achieved the native engine's tested deck-order invariance.

---

## C14 — Strongholds disruption and conversion statistics are event ratios

**Lines 228, 235**

> “83.68% of 2-tower setups get smashed”

> “opponents immediately smashed 2+ tower stacks”

> “Only 4.50% of 2-tower setups ever converted”

The arithmetic is correct:

\[
\frac{2066}{2469}=83.6776\%,\qquad
\frac{111}{2469}=4.4957\%.
\]

The interpretation is unsupported.

The exporter counts:

- Transitions from one tower to two, including moves and placements.
- Opponent removals from stacks containing at least two towers.
- Conquest purchases.

It does not link a two-tower setup to its eventual outcome or record how quickly disruption occurred. A removal from three towers to two also contributes to the disruption numerator.

**Ground truth:** `study_wave3.rs:927–967, 1225–1227`.

**Exact fix**

> Across 160 games, the solver recorded 2,469 transitions to two-tower stacks, 2,066 opponent removals from stacks containing at least two towers, and 111 Conquest purchases. This corresponds to 83.68 disruption events and 4.50 Conquest purchases per 100 recorded two-tower transitions. Individual setup outcomes were not tracked.

The headline should replace **“83.7% Conquest Trap”** with **“83.7 Disruption Events per 100 Two-Tower Transitions.”**

---

## C15 — Strongholds Conquest is not a free card

**Line 235**

> “reaching 3 towers lets you trigger a free `ConquestBuy`”

The purchase requires affordability and payment.

The engine generates affordable Conquest payment choices, permits skipping, and calls `execute_card_purchase`, which deducts gems, Gold and applicable vouchers.

The same paragraph also omits moving an existing Stronghold when the player's supply is exhausted.

**Ground truth:** `rules.rs:329–396, 775–797, 849–867`.

**Exact fix**

> After a purchase, players can place a Stronghold, move an existing one when their supply is exhausted, or remove an opponent's Stronghold. A three-tower stack enables an optional additional purchase of the occupied card when affordable, with normal payment required.

Additionally, **66.94%** refers specifically to placements aimed at T3 cards, excluding moves and removals.

---

## C16 — ReserveNoble is not the second-most-adopted Orient power

**Lines 227, 234**

> “the two most frequently adopted powers — DoubleGold … & ReserveNoble”

Actual ranking:

| Rank | Power | Seat adoption | Purchases |
|---:|---|---:|---:|
| 1 | DoubleGold | 44.22% | 341 |
| 2 | Satchel | 38.44% | 302 |
| 3 | DiscardBonuses | 37.34% | 282 |
| 4 | DoubleBonus | 35.00% | 263 |
| 5 | **ReserveNoble** | **33.28%** | **250** |
| 6 | Cascade2 | 23.75% | 165 |
| 7 | SatchelCascade1 | 17.50% | 114 |

ReserveNoble ranks fifth by both measurements.

**Exact fix**

> DoubleGold, the most frequently purchased Orient power, and ReserveNoble, purchased by approximately one-third of seats, exhibited slightly negative conditional win-share differences.

The Noble statistic is correct. **16/250 were claimed and 234/250 remained unclaimed.** Replace “died unused” with “remained unclaimed,” since denial value was not measured.

---

## C17 — Trading Posts was not faster than every other format by two rounds

**Line 233**

> “the fastest format by over two full rounds”

| Format | Completed rounds | Difference from Trading Posts |
|---|---:|---:|
| Trading Posts | 25.61 | — |
| Orient | 26.50 | **0.89** |
| Upgraded Base | 27.71 | 2.10 |
| Strongholds | 28.08 | 2.47 |
| Cities | 28.76 | 3.15 |

**Exact fix**

> Trading Posts was the fastest tested format, averaging 25.61 completed rounds, approximately 2.10 fewer than upgraded Base and 0.89 fewer than the next-fastest expansion, Orient.

---

## C18 — Expansion conditional win rates are repeatedly given causal interpretations

**Lines 226–228, 233–235**

> “gives the smallest lift”

> “free-card action economy ruled the board”

> “pulling off a Conquest lifted win share +9.55 pp”

The exporter computes observational, seat-level differences of the form:

\[
E[W\mid A=1]-E[W\mid A=0].
\]

It does not estimate the causal effect of acquiring a power.

Players already ahead can have greater access to powerful cards, unlocks or Conquest purchases. Several powers also correlate with how long a player survives, the development of their engine, and their proximity to victory.

The +5 VP Trading Post is an especially strong example: its 88.89% result represents **8 win equivalents from just 9 qualifying seats**.

**Ground truth:** `study_wave3.rs:1032–1075`.

**Exact fix throughout**

Replace “lift,” “delivered,” “carry wins,” and equivalent causal descriptions with **“observed conditional win-share difference”** or **“was associated with.”**

Add this sentence immediately before the expansion table:

> These comparisons are observational associations within solver self-play. Acquiring a power depends on the board and the player's existing position, so these differences do not estimate the causal benefit of pursuing that power.

For Strongholds, clarify that **103 seats** executed at least one Conquest, producing **111 purchases**. The 33.01% versus 23.46% comparison is seat-level.

---

## C19 — The Orient “leanest engine” and card accounting need correction

**Line 234**

> “The Orient produced the leanest, highest-tier winning engines in Splendor”

Upgraded Base winners averaged **10.35** cards, slightly fewer than Orient's **10.38**.

Orient does have the highest reported average T3 count, at **1.73**.

There is also a measurement distinction:

- Winner build counts use the terminal `purchased` collection.
- DoubleGold vouchers are handled separately.
- Sacrificed cards can be removed from `purchased`.
- Free cascade acquisitions can enter the terminal collection.
- Orient purchase telemetry counts `BuyVisible` and `BuyReserved` actions.

**Ground truth:** `study_wave3.rs:885–909, 996–1013`, `rules.rs:586–631, 869–921`, `state.rs:88–90`.

**Exact fix**

> Orient produced the smallest average terminal card collection among the four expansion studies, with 10.38 cards and the highest average Tier-3 count of any tested format, at 1.73. Winners made 3.21 direct Orient purchases on average, compared with 2.51 for the losing share.

---

## C20 — The game-theory introduction contains several mathematical overstatements

**Lines 15, 25, 34, 36**

> “In a two-player constant-sum game, win probabilities satisfy \(u_1+u_2=1\).”

This requires normalized utilities or exhaustive win shares, including an appropriate treatment of ties. Ordinary win probabilities need not sum to one when draws are possible.

> “That single symmetry is why … alpha-beta pruning cuts trees by orders of magnitude”

Alpha-beta's practical savings depend on move ordering, branching structure and depth. Constant-sum utility alone does not guarantee large savings.

> “the freed probability mass drifts straight toward the edge connecting Players 3 and 4”

If both P1 and P2 lose equity, P3 and P4 must gain **in aggregate**. Neither individual bystander is guaranteed to gain.

> “every search node has to carry a four-element vector”

This is a design choice. Four normalized coordinates contain three independent degrees of freedom, and alternative multiplayer search representations exist.

**Exact fix**

> With normalized constant-sum utilities, the two-player payoff vector can be represented by one scalar. In a four-player game with equally split ties, normalized win shares occupy a three-dimensional simplex. Reducing one opponent's equity does not guarantee an increase in your own. Our solver therefore propagates four-component value estimates and models each acting player as maximizing their own component.

Paranoid search producing timid play is a plausible failure mode. It was not measured by these studies.

---

## C21 — The horizon-trap explanation exceeds the experiment

**Lines 32, 90–96, 107, 152–154, 164**

> “Because none of those eight bots look more than one ply ahead.”

> “one of the fastest ways to burn your own win equity”

The underlying architecture claim is correct. The proposed causal explanation remains untested.

The fast and Hybrid results differ in opponent composition, action priors, rollout behavior, search depth, refinement, endgame dispatch and move selection. The Championship does not isolate any one component.

Additionally, both baseline and frozen one-ply evaluators clone the concrete state before testing actions. They can therefore evaluate actual hidden replacements and private reserves. They are imperfect-information benchmark opponents with an information-handling limitation.

**Ground truth:** `splendor_100k.rs:149–161`, `bench_wave2.rs:173–185`.

**Exact fix**

> One possible explanation is a planning-horizon limitation in the fast archetypes. The Hybrid solver performed better in the Championship and exhibited substantially different card-purchase patterns in mirror play. Controlled search-depth and policy ablations would be needed to identify the individual causes.

The 4.27% blocker result supports a conclusion about that specific archetype against those opponents, without establishing the marginal cost of defensive reserving generally.

---

# MINOR PRECISION IMPROVEMENTS

## 1. Version the Rust architecture explicitly

**Lines 7, 40–62**

I counted the source lines directly.

| Source | Baseline `967a190` | Merged Wave 2 |
|---|---:|---:|
| Tracked Rust source | **10,319** | **12,266** |
| `rng.rs` | 62 | 62 |
| `json.rs` | 319 | 319 |
| Types/data/state/rules | 2,944 | 2,947 |
| `server.rs` | 947 | 947 |
| `nn_bridge.rs` | 240 | 240 |

The current workspace contains additional uncommitted neural changes, including a 335-line `nn_bridge.rs` and an exporter that no longer rounds weights to six decimal places.

The baseline six-decimal statement is accurate historically.

**Suggested opening to Section 2**

> This section describes baseline commit `967a190`, which contained 10,319 tracked lines of Rust source. Section 6 describes the subsequently merged Wave 2 changes.

Also replace “without losing exact rule fidelity” with “while supporting compound expansion turns.” The test suite demonstrates implemented rule coverage, without proving exhaustive fidelity.

## 2. Make the baseline/Wave 2 architecture distinction explicit

**Lines 59–62, 189–194**

| Feature | Baseline | Merged Wave 2 |
|---|---|---|
| Retained root candidates | Up to 8 | Up to 8 |
| Opponent branching | 3 × 2 | 3 × 2 × 2 |
| Refinement states | Concrete root | 3 common determinizations |
| Hidden-pool sorting | No | Yes |
| Unvisited MCTS fallback | Concrete state | Determinized |
| MCTS/continuation leaf blend | 65/35 | 65/35 |
| Positive-regret exponent | 1.5 | 1.5 |
| Negative regrets | Floored | Floored |
| Strategy iteration weighting | \((t/(t+1))^2\) | \(t^2\) |
| RM+/logit mixture | 55/45 | 75/25 |
| Logit temperature | 0.0055 | 0.0035 |
| Logit cutoff | 0.025 | 0.025 |
| Final-round branch cap | 12 | Uncapped |
| Node budgeting | Shared per determination | Divided per root action |
| Inherited shallow bound | Enabled | Disabled |
| Root micro-phase depth | Always decremented | Decremented on seat change |

The essay correctly quotes the baseline formula and both blend ratios.

Wave 2 remains **DCFR-inspired local RM+**. Its independent world subtrees and absence of counterfactual reach weighting preclude describing it as canonical full-game DCFR.

## 3. Tighten the Maxⁿ pruning explanation

**Line 59**

The inequality

\[
u_q\ge1-b\implies u_p\le1-u_q\le b
\]

is correct for distinct players and normalized nonnegative payoffs.

The baseline implementation passed that bound even across same-player micro-phases. It also cached returned vectors without distinguishing certain bound-cutoff results from fully explored values.

Wave 2 disables the inherited bound entirely. Its remaining early termination is near-unit utility or exhausted budget.

Cities also have a separate dispatch condition: claimed City, final round, or a City with a VP deficit of at most three and fixed-bonus deficit of at most one. The detector does not include `any_same_color` in that proximity calculation.

**Ground truth:** `endgame.rs:27–61, 209–265`.

## 4. Rename “Calibrated Elo”

**Line 77**

The leaderboard applies:

\[
1500+400\log_{10}\left(\frac{p/(1-p)}{0.25/0.75}\right).
\]

This is a parity-centered log-odds transformation with a probability clamp. No Elo fitting procedure is performed.

**Suggested label:** “Elo-style rating (25% = 1500).”

All eight displayed rating values match the export.

## 5. Clarify winner and loser weighting

**Lines 128, 140–150, 164, 212–213, 225–235**

Winner measurements use fractional terminal utility when ties occur.

The baseline loser accumulator includes seats with zero payoff. The upgraded study instead weights losing contributions by \(1-w\), including the losing fraction of tied seats.

Use “win-share-weighted winner averages” where methodological precision matters.

The ~12× and ~6.5× Noble ratios are correct using the displayed rounded averages.

## 6. Clarify reserve percentages

**Lines 133–135, 212**

The baseline percentages correctly use all 40,072 main decisions.

The upgraded equivalents also use all 110,832 main decisions:

- Empty-Gold reserves — 0.340%.
- Blind reserves — 0.436%.
- Visible deficit-6+ reserves — 2.329%.

Explicitly identify the denominator in line 212. The 97.7% baseline Gold-acquisition estimate is consistent with the exported counts and rounded reserve totals.

## 7. Refine the temporary-token valuation

**Line 161**

The baseline `1.80` permanent-engine coefficient is correct from Round 22 onward.

The temporary gem valuation is:

- 0.34 per colored token through six.
- 0.18 per additional colored token.
- Adjusted by a demand multiplier.
- Base Gold valued separately at 0.46.

The existing wording implies a flat 0.34 for every temporary token.

## 8. Avoid describing the upgraded seat results as flat

**Line 215**

The observed win shares span **5.8 pp**, from P2's 21.60% to P3's 27.40%.

A simple equal-seat Pearson calculation gives approximately \(\chi^2=7.16\), with three degrees of freedom and \(p\approx0.067\), ignoring fractional-tie complications.

**Suggested wording**

> Seat win shares ranged from 21.60% to 27.40%, with P3 highest and P1 leading average VP. These results do not establish a reliable seat-order advantage.

Line 166's baseline \(z\approx1.34\) and SE of 3.73 pp are correct under its stated multinomial null. Remove the suggestion that 1,000 games is a universal threshold for conclusiveness.

## 9. Describe the championship opponents more precisely

**Lines 103–107, 192, 201**

I independently reconstructed the 100-game seat allocations.

| Contender | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|
| Hybrid | 28 | 28 | 28 | 16 |
| Over-Builder | 72 | 28 | 0 | 0 |
| One-Ply | 0 | 44 | 56 | 0 |
| Noble Hunter | 0 | 0 | 16 | 84 |

The essay's 84% statement is correct. “Confounded by seat assignment” is more defensible than asserting that Noble Hunter was demonstrably handicapped.

The Wave 2 frozen heuristic implementations also use a different random score perturbation, `0.0001` versus `0.025` in the original fast harness. They are held fixed within the paired benchmark, with slightly different behavior from the original leaderboard harness.

## 10. Distinguish the championship and mirror move policies

The Championship selects `best_action()`. The mirror studies sample using `sample_gto_action()`.

The mirror and expansion studies also generally use one search thread per decision, parallelizing across games. Non-main expansion choices use one-ply heuristic selection.

Consequently, “pure Hybrid self-play” accurately identifies the seat policy, with the qualification that individual micro-decisions do not all invoke the full Hybrid dispatcher.

## 11. Clarify the Cities example

**Line 232**

The 5.0% figure means **8/160 games ended with multiple City holders**. It does not mean eight games ended in unresolved ties or equal VP.

I checked the companion Seed 301 trace:

- 30 completed rounds.
- P2 claimed Lisbon B with 15 VP.
- P3 claimed Pisa B with 14 VP.
- P2 won.

That example is correct. It is a separately selected showcase using 360 simulations and 180 refinement iterations, outside the main 160-game study.

## 12. Use internally consistent expansion deltas

Most quoted differences are correct when subtracting the displayed percentages. Reconstructing the underlying seat counts produces a few hundredth-point changes.

| Power | Essay difference | Count-based difference |
|---|---:|---:|
| Take-2 bonus | +9.69 | **+9.70** |
| Points per Coat | +31.65 | **+31.66** |
| Extra Gem on Purchase | +27.53 | +27.53 |
| Double-Value Gold | +13.03 | +13.03 |
| DoubleGold | −0.48 | −0.48 |
| ReserveNoble | −0.88 | −0.88 |
| Cascade2 | +22.44 | **+22.43** |
| SatchelCascade1 | +16.23 | +16.23 |
| DiscardBonuses | +9.51 | **+9.52** |
| Satchel | +8.25 | +8.25 |
| Strongholds Conquest | +9.55 | +9.55 |

Either calculate from underlying counts throughout or explicitly label the figures as differences between rounded exported rates.

## 13. Expansion card totals have harmless rounding discrepancies

**Lines 225–228**

| Expansion | Sum of displayed tier means | Exported total |
|---|---:|---:|
| Cities | 12.26 | 12.25 |
| Trading Posts | 11.01 | 11.01 |
| Orient | 10.37 | 10.38 |
| Strongholds | 14.10 | 14.11 |

All individual values match the export. Replace the equality signs with approximate equality signs or put the total in a separate column.

## 14. Separate verified observations from unsupported provenance claims

The following statements need qualification because the primary requested sources do not independently establish them.

| Lines | Claim | Assessment |
|---|---|---|
| 69 | Ten-run interactive latency | Corroborated by the companion Wave 1 audit. Raw timing samples absent. |
| 137 | Baseline 360/360 T3 occurrence and medians of 5 and 10 | Baseline summary JSON provides means of 5.77 and 11.54. It omits the medians and occurrence count. |
| 157 | Companion 50.2% T1 result | Reproduced from the existing `t3_breakdown` executable. Corresponding source is absent. |
| 185 | Exact audit model names and effort settings | Audit reports exist. Invocation metadata is unverified. |
| 206 | “10 debug + release cargo test suites” | Ten individual tests passed in each prebuilt profile. Say “10 tests in both profiles.” |
| 247 | Expected performance leap from inline arrays | Reasonable engineering hypothesis, currently unbenchmarked. |
| 253–257 | Everything is live and current | Local demo and 30 puzzles confirmed. Local Rust `main` is two commits ahead of its recorded `origin/main`. Public deployment was outside the supplied ground truth. |

---

# VERIFIED CLAIMS

The following claims survived the numerical and source-code audit, subject to the qualifications above.

### Baseline 100k study

- [x] 100,000 fast games and 400,000 player seats.
- [x] All eight leaderboard rows, including all **64 numeric result cells**.
- [x] 49,842 one-ply evaluation seats.
- [x] 3.12 seconds and derived throughput of approximately 32,051 games/sec, 128,205 seats/sec and 3.61 million main turns/sec.
- [x] Exported 29.15 round counter corresponds to approximately 28.15 completed rounds.
- [x] 19,992 separate blocker games, 4.27% blocker share and 31.91% pooled opponent average.
- [x] Blocker ranked fifth at 20.92%.
- [x] Fast-study seat shares of 26.21%, 25.20%, 24.77% and 23.82%.

### Original Championship and 360-game mirror

- [x] Championship results of 44%, 32%, 20% and 4%.
- [x] Hybrid binomial SE approximately 4.96 pp and the approximate 1.39-SE Hybrid–Over-Builder difference.
- [x] 360 games, 1,440 seats, 40,072 main decisions and 34.82 seconds.
- [x] \(40,072/1,440=27.82778\) completed rounds.
- [x] Baseline opening counts of 335, 21, 3 and 1, totaling 98.89% Take-3.
- [x] First purchase averages of Round 4.38 and 4.91 printed gems, with 61.11% Tier-1.
- [x] All seven winner/non-winner build comparisons.
- [x] First-tier purchase rounds of 7.41, 8.17 and 20.20.
- [x] 57.22% winner share at 3–6 T1, with the mode at five.
- [x] Conditional T1 win-share endpoints and sample sizes.
- [x] Reconstructed 3,412/6,528 = 52.27% endgame T1 purchases.
- [x] Zero-Noble winner share of 52.78%.
- [x] Winning VP distribution and baseline seat-order statistics.

### Seed 206 showcase

- [x] Seed, 420/220 configuration, 100 main moves and 25 completed rounds.
- [x] Final scores of 12, 8, 15 and 7.
- [x] All four opening Take-3 actions.
- [x] Move 8 bank exhaustion, reservation, 78.9% frequency and 0.7 pp estimated EV difference.
- [x] Move 15 Black T2 purchase, zero Gold, 99.9% frequency and 7.9 pp EV difference.
- [x] Move 20 purchase of the same reserved card, ID 58.
- [x] Move 99 White T2 plus Noble finish.

### Merged Wave 2 and upgraded Base

- [x] Bank-shortage penalties, scarcity control and opponent-choking priors.
- [x] Sorted hidden-card pools and determinized MCTS fallback.
- [x] Three common determinizations, 3×2×2 continuation, quadratic weighting and 75/25 blend.
- [x] Endgame card-count penalties, Noble-completion priors and corrected micro-phase depth handling.
- [x] 95.83% original and 93.75% fresh opening calibration.
- [x] 54.69% Championship win share.
- [x] 31.11% upgraded companion T3 conversion.
- [x] 1,000 games, 4,000 seats, 110,832 main decisions and 314.6 seconds.
- [x] 27.71 average rounds, median 28 and IQR 26–29.
- [x] 15.81 winner VP, 10.35 cards, 3.90/5.43/1.02 tier means and 5.21 reserves.
- [x] Noble distribution, opening distribution, seat shares and winning point distribution.
- [x] 931/3,065 = 30.38% first-reserved T3 conversion.

### Expansion studies

- [x] 640 total games, 2,560 seats, **69,720 main decisions** and 146.27 seconds.
- [x] All **24 numeric build, VP and round cells** in the expansion table.
- [x] Cities claim rates and conditional win shares.
- [x] Trading Post requirements, unlock rates, conditional win shares and Coat averages.
- [x] Orient direct purchase rates, conditional win shares and Noble claim figures.
- [x] Strongholds event counts, main-action buy percentage and terminal builds.
- [x] Combined upgraded study total of **180,552 main decisions**.
- [x] Combined baseline and upgraded total of **220,624 main decisions across 2,000 mirror/expansion games**.

---

**Bottom line:** The dataset supports a compelling article about practical multiplayer search and observed solver behavior. The strongest corrections are methodological. Preserve the measured results, correct the experimental descriptions, and distinguish observed associations, internal search estimates, and algorithmic guarantees.

I performed a read-only audit. The essay and source files remain unchanged.

