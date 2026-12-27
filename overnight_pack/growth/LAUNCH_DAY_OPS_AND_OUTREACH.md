# Launch-Day Operations & Non-Spammy Outreach Playbook

> **Hard Safety Rules:**
> 1. **Zero external sends or posts are executed from this repo.** Every script, PR template, and outreach message below is copy-paste ready for Matthew's manual review and execution.
> 2. **Strict Hacker News Integrity:** NEVER post your Show HN URL to X, Discord, Slack, or group chats asking for upvotes or comments — HN's voting-ring detector automatically penalizes coordinated traffic and kills front-page ranking. Share the *live browser demo* and *GitHub repo* on X/LinkedIn, never an HN upvote solicitation.
> 3. **Credibility-First Positioning (Astra-Audited):** Lead every pitch with an immediately playable interactive artifact (`daily.html` / `index.html`), transparent numbers (`100,000` fast games in `3.12s`, `1,640` Upgraded Hybrid games / `180,552` decisions across Base + all 4 expansions, `480`-game balanced Championship `54.69%`, `0/100` hidden-deck leaks, `19,992`-game blocking test `4.27%` vs `31.91%`), and explicit honesty about open research limitations.

---

## Part 1: Pre-Flight T-24h Technical & Visual Verification Checklist

Run this 15-minute verification the evening before Day 1 so launch traffic never hits a broken asset:

1. **Live Production Smoke Test (`matthewlandonyin.com`):**
   - Open `https://matthewlandonyin.com/demos/splendor-gto/daily.html` in an incognito window on desktop (`1440×900`) and iPhone Safari (`390×844`): solve Puzzle #01, confirm `BEST 🟩 / BLUNDER 🟥` reveal, click **Copy Share Grid**, verify zero console errors and zero clipped `5:7` cards.
   - Open `https://matthewlandonyin.com/demos/splendor-gto/`: test **Move History Drawer**, click **🧩 Daily GTO Puzzle** top-nav button, and verify the `#clips` tab plays smoothly.
2. **GitHub Repo Front-Door Polish (`github.com/mlyin/splendor-gto-solver`):**
   - Confirm top 12 lines of `README.md` include: (a) live interactive demo link, (b) Daily Puzzle link, (c) clean embedded `docs/charts/chart_07_gto_championship.png` or `Trailer_Splendor_4P_GTO_Launch.mp4` preview, (d) crisp `cargo test --release` one-liner, and (e) **Zero-Dependency `Cargo.toml`** callout.
   - Verify `git status` is spotless and no unintended private files or temporary scratch logs are tracked.
3. **Browser Tabs Pre-Staged (Before 08:00 AM EST Launch Morning):**
   - Tab 1: `overnight_pack/content/Show_HN_Launch_Pack.md` (exact title + first comment + 15-Q Astra-audited FAQ open for fast 2-minute replies).
   - Tab 2: `overnight_pack/content/X_Twitter_Launch_Kit.md` + `overnight_pack/videos/Trailer_Splendor_4P_GTO_Launch.mp4` + `docs/clips/Clip1_HybridGTO_Opening_R1_to_R4.mp4`.
   - Tab 3: `overnight_pack/content/LinkedIn_Systems_Post.md` + `overnight_pack/carousels/carousel_05_minimax_vs_4p_simplex/` compiled into a single 8-page PDF (`carousel_05.pdf`) for native LinkedIn document swipe.
   - Tab 4: `overnight_pack/videos/Short01_Why_99pct_Throw_Turn1.mp4` ready for `@FourthSeat` TikTok / IG Reels / YT Shorts.

---

## Part 2: Minute-by-Minute Launch Execution Schedule (Day 1 & Day 2)

> **Why Split Day 1 (X + Short01 Warm-Up) and Day 2 (Show HN + LinkedIn Peak)?**
> Splitting lets you iron out any browser/mobile UX feedback from X on Day 1 BEFORE Hacker News traffic surges on Tuesday morning (historically the highest-engagement weekday window on HN: **08:30–10:30 AM EST / 13:30–15:30 UTC**).

### Launch Day 1 (Monday): X Flagship Launch + `@FourthSeat` Opening Drop

| Time (EST) | Channel & Account | Exact Action | Asset / Reference |
| :--- | :--- | :--- | :--- |
| **08:45 AM** | Prep | Final incognito load test of `daily.html` & `index.html`; verify GitHub repo loads cleanly. | `matthewlandonyin.com/demos/splendor-gto/` |
| **09:00 AM** | **X (`@mlyin`)** | Publish **Pinned Flagship Launch Trailer** (`87.92s`, `5.61 MB`, `-13.99 LUFS`) attached natively to Tweet 1 of the 12-Tweet Mega-Thread (`X_Twitter_Launch_Kit.md`) so it auto-plays muted with crisp karaoke subtitles! | `Trailer_Splendor_4P_GTO_Launch.mp4` + `X_Twitter_Launch_Kit.md` |
| **09:02–09:06 AM** | **X (`@mlyin`)** | Post Tweets 2–12 sequentially with every exact media cue (`slide_03_4p_simplex.png`, `slide_04_20k_experiment.png`, `chart_01_p1_opening.png`, etc.). Put direct `daily.html` & GitHub links in Tweet 12 (NOT Tweet 1, to protect X algorithmic reach!). Pin Tweet 1. | `X_Twitter_Launch_Kit.md` |
| **09:06–10:30 AM** | **X (`@mlyin`)** | **Active Reply Sprint (90 min):** Reply to EVERY technical or strategy comment within 5 minutes. When someone disputes a finding (*"Blocking works in my group!"*), invite them to test Puzzle #01 (`daily.html`) and share their `🟩🟦🟨🟥` score. | `daily.html` |
| **12:00 PM** | **TikTok / IG Reels / YT Shorts (`@FourthSeat`)** | Upload clean, watermark-free `Short01_Why_99pct_Throw_Turn1.mp4` (`54.1s`, `-14.0 LUFS`). Use Astra-hardened caption (*"My 4-player Splendor solver reserved on Turn 1 once in 360 games—and took 2-same just 0.83%. Play Daily #01 free → matthewlandonyin.com/demos/splendor-gto/daily.html"*). | `overnight_pack/videos/Short01_Why_99pct_Throw_Turn1.mp4` |
| **12:15 PM** | **TikTok / IG / YT** | Pin top comment on `@FourthSeat` with an open question (*"Do you ever take 2 of the same gem on Turn 1? Comment why before playing Daily #01!"*) to seed comment velocity. | — |
| **06:00 PM** | Ops Review | Check Cloudflare analytics / browser console feedback from Day-1 X testers; patch any mobile edge case before Tuesday's Show HN! | — |

### Launch Day 2 (Tuesday): Show HN Front-Page Push + LinkedIn Systems Drop

| Time (EST) | Channel & Account | Exact Action | Asset / Reference |
| :--- | :--- | :--- | :--- |
| **08:30 AM** | **Hacker News (`Show HN`)** | Submit URL: `https://matthewlandonyin.com/demos/splendor-gto/` (direct playable demo — satisfies Show HN's *"something people can try immediately"* rule!). Title: **`Show HN: A zero-dependency Rust solver for four-player Splendor, tested over 100k games`**. | `Show_HN_Launch_Pack.md` (Title #1) |
| **08:31 AM** | **Hacker News (Comment 1)** | Immediately paste the pre-audited Author Launch Comment from `Show_HN_Launch_Pack.md` (architecture, 10,319 LOC zero-dep Rust, `32,051 games/sec`, honest caveats on `cfr.rs` and JS search, plus link to `daily.html` and GitHub). | `Show_HN_Launch_Pack.md` (§2) |
| **08:31–12:30 PM** | **Hacker News (4-Hr Live Shift)** | **Golden HN Rule:** Refresh `/newest` & your thread every 3 minutes for the first 2 hours. Answer EVERY skeptical question directly, concisely, and non-defensively using the 15-Q Astra-audited FAQ (§3). Admitting open engineering warts (`cfr.rs` concrete-state refinement, `N=100` Championship SE) earns massive HN goodwill and comment depth! | `Show_HN_Launch_Pack.md` (§3 FAQ) |
| **10:00 AM** | **LinkedIn (`Matthew Yin`)** | Publish `LinkedIn_Systems_Post.md` attaching the 8-slide `carousel_05_minimax_vs_4p_simplex/` PDF swipe document (native document posts earn 2–3× LinkedIn dwell time vs raw link posts!). Put demo + repo URLs cleanly in the body and first comment. **Do NOT mention or link Show HN.** | `LinkedIn_Systems_Post.md` + `carousel_05` |
| **10:30 AM** | **This Week in Rust (GitHub PR)** | Open a clean, minimal PR against `rust-lang/this-week-in-rust` adding the Splendor 10.3k LOC zero-dependency Rust engine + interactive study under *Updates from Rust Community* / *Project/Tooling Updates* (following their exact `CONTRIBUTING.md` format!). | `github.com/mlyin/splendor-gto-solver` |
| **02:00 PM** | **Lobste.rs** *(if member/invited)* | Submit GitHub repo or Substack/demo with tags `rust`, `games`, `ai` — pure engineering framing, zero hype. | — |
| **05:00 PM** | **Post-Mortem Log** | Capture top 5 recurring HN questions — each unanswered technical question becomes a Week-3 *Zero to Solver* post or Week-4 Substack addendum! | — |

### Launch Day 3 (Wednesday) & Staggered Reddit Protocol (Days 3, 6, 9, 14)

- **Why Stagger Across 11 Days?** Posting the same link to 4 subreddits in 24 hours triggers Reddit's automated spam filters and annoys cross-subscribed moderators.
- **Schedule:**
  - **Day 3 (Wed 10:00 AM EST):** `r/boardgames` (Post 1 in `Reddit_Deep_Dives.md` — strategy takeaways + honest discussion prompt for BGA players).
  - **Day 6 (Sat 11:00 AM EST):** `r/splendor` (Post 2 — deep-dive Seed 206 + exact opening telemetry).
  - **Day 9 (Tue 09:30 AM EST):** `r/rust` (Post 3 — zero-dependency 10.3k LOC systems teardown).
  - **Day 14 (Sun 11:00 AM EST):** `r/MachineLearning` (`[P]` Post 4 — 4p SO-ISMCTS, RM+ refiner, PyTorch MPS zero-FFI bridge, open research problems).
- **Mandatory Reddit Hygiene:** Use a real active personal account; disclose *"I built this"* in Sentence 1; spend 45 minutes engaging genuinely in replies; never link-drop without full self-contained data in the post body.

---

## Part 3: Non-Spammy Outreach Pitch Templates (Zero Bulk Blasts!)

> **Outreach Rule of Craft:** Send at most **5–8 hand-personalized messages per week**, ALWAYS referencing a specific episode, video, or article the recipient actually published, and NEVER asking *"can you promote my app?"* Offer **an interactive experiment, a custom simulation run, or a genuinely surprising puzzle they can test in 60 seconds**.

---

### Track A: Tabletop Strategy Podcasts & BGA / Board Game YouTubers

#### Target Tier-1 List (Verified Real Shows & Creators)
| Target | Focus / Editorial Angle | Best Entry Hook |
| :--- | :--- | :--- |
| **Decision Space** *(Jacob Frydman, Brendan Hansen, Pete Wissinger, Paul Salomon)* | Deep analytical podcast explicitly about the **decision space** of board games! | Ideal fit: 4-player simplex $\Delta^3$, why 2p denial breaks in 4p (`4.27%` blocking collapse), and `daily.html`! |
| **Ludology** *(Erica Hayes-Bouyouris & Sen-Foong Lim)* | Game design theory, math, & tabletop mechanisms | Mechanism-design angle: 5-Gold scarcity bottleneck, equal-turns 15-VP endgame tension, 100k archetype testing |
| **Legendary Tactics** | Tactical tabletop strategy guides & winning heuristics | Interactive verification: test popular Splendor heuristics against 100k games + 40,072 Hybrid turns |
| **Actualol / Shut Up & Sit Down (Tips)** | Accessible, witty tabletop culture & meta-commentary | Contrarian angle: *"Does building a GTO solver ruin Splendor—or prove it's deeper than critics think?"* |
| **BoardGameGeek News / Splendor Strategy Forum** | Core tabletop hobbyists & designers | Native BGG **Splendor Strategy Forum** deep-dive post (NOT a PR press release!) — BGG News editors organically pick up standout community research threads! |
| **DyLighted / DandyDrew** *(Save for Phase 2 Catan Placement Lab!)* | High-level Colonist.io Catan strategy & tournaments | Reach out **only when Catan Placement Analyzer prototype is live** — offer free early access to test their favorite 4th-seat placements! |

#### Template A1 — Analytical Board Game Podcast Pitch (*Decision Space* / *Ludology*)
```text
Subject: Decision-space data from 100,000 4-player Splendor games (+ interactive browser sandbox)

Hi [Host Name] —

Huge fan of your breakdown of [specific recent episode/game they analyzed, e.g., how turn order warps engine-builders].

I'm a software engineer in NYC who got obsessed with a tabletop math question: how much of 4-player Splendor folk wisdom ("build 5–6 Tier 1s", "chase Nobles", "hate-draft the leader") actually survives when you put multi-turn search bots at all four seats?

I wrote a zero-dependency Rust engine to run 100,000 4-player benchmark games (3.12 seconds) plus 40,072 Hybrid search turns and put a free, zero-signup interactive sandbox + 60-second daily puzzle in the browser:
- Interactive 4p Studio: https://matthewlandonyin.com/demos/splendor-gto/
- 60-Second Daily Decision Puzzle: https://matthewlandonyin.com/demos/splendor-gto/daily.html

Three findings that surprised me most (and might be fun fodder for a segment or guest chat):
1. In 19,992 games of an Aggressive Blocker vs. 3 disciplined 1-ply bots, the blocker collapsed to 4.27% win share—handing each passive bystander 31.9% (the 4-player simplex externality in action).
2. Over half (52.8%) of our Hybrid mirror winners finished with ZERO Nobles, yet losers averaged 12x fewer Nobles than winners.
3. On 40% of early turns, the solver itself mixes across multiple moves rather than converging on one rigid answer.

No ask at all if it's not a fit for your upcoming slate—just thought your crew would enjoy poking at the live solver and seeing where human intuition beats our model! Happy to run custom simulations on any Splendor mechanic if you ever want data for an episode.

Best,
Matthew Yin
matthewlandonyin.com
```

#### Template A2 — Tabletop / BGA Strategy YouTuber Collab Pitch (*Legendary Tactics* / High-Elo BGA Streamers)
```text
Subject: Want to play "Human vs. 4-Player Splendor Solver" on 5 brutal positions?

Hey [Creator Name],

Loved your recent video on [specific video title & 1 concrete detail you genuinely liked].

I built an open-source 4-player Splendor solver in Rust + a free zero-backend browser puzzle trainer (30 mined high-leverage spots where one click swings estimated win probability by 10–50%+):
https://matthewlandonyin.com/demos/splendor-gto/daily.html

I'd love to see how a top human player does on 5 of our trickiest spots (especially Puzzle #15, a -57.7% kingmaking trap, and Puzzle #05, a 0-VP Tier-1 forced endgame win)—and honestly, I'm even more interested in spotting where our solver misses something a strong human immediately sees.

If you ever want to record a "Can a Human Beat the 4P Splendor AI?" video or stream:
- Zero sponsorship strings, 100% free tool
- Happy to mine 10 custom positions or run a custom simulation against your favorite opening/strategy so you have exclusive data for your channel

Either way, keep up the great strategy breakdowns!

— Matthew Yin
github.com/mlyin/splendor-gto-solver
```

---

### Track B: Quant, AI & Rust Newsletters and Podcasts

#### Target Map & Exact Submission Mechanics
| Outlet | Exact Submission Path | Angle That Gets Picked |
| :--- | :--- | :--- |
| **This Week in Rust** | Direct PR to `github.com/rust-lang/this-week-in-rust` | Pure systems craft: 10,319 LOC zero-dependency Rust (`Cargo.toml` empty!), 32,051 4p games/sec, custom `Xoshiro256++`, JSON parser, `TcpListener` server |
| **Rustacean Station Podcast** | `hello@rustacean-station.org` (or Discord/GitHub `@rustacean-station`) | Engineering interview: building zero-dependency Rust game solvers (Splendor + 4-Mac 65k-flop Poker cluster) & hot-loading PyTorch MPS weights with zero FFI |
| **Import AI** *(Jack Clark)* | `jack@jack-clark.net` (or `@jackclarkSF` on X) | **Research framing ONLY:** Multi-agent simplex externalities (20.9% -> 4.27% blocking collapse across opponent pools), 1-ply horizon trap vs multi-turn search, open methodological limitations |
| **Ben's Bites** | Directory/tool form via `bensbites.co` | Interactive playable demo hook: *"Wordle meets GTO Wizard for 4-player Splendor — runs 100% client-side in browser with $0 backend"* |
| **TLDR AI / TLDR Dev** | Organic curation pulls directly from **Show HN front page** & trending GitHub repos (skip cold pitching editorial; earn via Day-2 Show HN + GitHub stars!) | High-star open-source repo + clean interactive URL |

#### Template B1 — *Import AI* (Jack Clark) Concise Research Tip
```text
Subject: Multi-agent game-AI note: 100k-game 4-player Splendor study + open-source Rust solver

Hi Jack —

Quick reader tip in case you're collecting interesting small-compute / multi-agent RL & search experiments for Import AI.

I built an open-source 4-player Splendor solver in zero-dependency Rust + PyTorch (SO-ISMCTS, local RM+ root refinement, selective PIMC-Max^n) and ran controlled studies comparing 1-ply heuristics (100,000 games in 3.12s) against multi-turn search mirrors (360 games / 40,072 decisions):
- Repo & methodology: https://github.com/mlyin/splendor-gto-solver
- Interactive browser demo: https://matthewlandonyin.com/demos/splendor-gto/

Two crisp multi-agent findings (with explicit caveats on our approximation limits):
1. Positive-externality blocking collapse: an Aggressive Blocker archetype earned 20.92% in a mixed 8-bot field, but dropped to 4.27% across 19,992 games against three disciplined 1-ply bots—transferring win share to each bystander (31.91% avg) on the 4-player probability simplex.
2. Search-horizon inversion & leak-free upgrade: an Over-Builder heuristic topped the 100k 1-ply leaderboard (52.15%), yet dropped to 21.88% against our upgraded leak-free Hybrid solver (`0/100` hidden-deck leaks, `54.69%` win rate across 480 fully seat-balanced Championship games). Plus 1,640 new games (`180,552` decisions) across Base + all 4 expansions uncovering wild expansion traps (`93.6%` unclaimed Orient reserved Nobles; `83.68%` Strongholds conquest disruption rate).

Thought it might make a neat short item in the open-source / multi-agent section. Thanks as always for writing Import AI!

Best,
Matthew Yin
```

#### Template B2 — *Rustacean Station* Podcast Guest Pitch (`hello@rustacean-station.org`)
```text
Subject: Episode pitch: Zero-dependency Rust game solvers (32,051 4p games/sec, zero-FFI PyTorch bridge)

Hi Rustacean Station team —

I'd love to pitch a technical episode on building zero-dependency Rust simulation & game-AI engines without pulling in a single external crate.

I recently open-sourced a 10,319-LOC pure Rust solver for 4-player Splendor (+ all 4 expansions):
- Repo: https://github.com/mlyin/splendor-gto-solver
- Live browser demo: https://matthewlandonyin.com/demos/splendor-gto/

Concrete engineering topics I can walk through (including mistakes and benchmarks):
1. Writing a dependency-free stack: custom Xoshiro256++ PRNG, recursive-descent JSON parser, multithreaded TcpListener HTTP server, and release-LTO benchmarking (100,000 4-player games in 3.12s / 32,051 games/sec).
2. Taming combinatorial board-game rules with a 12-variant TurnPhase state automaton.
3. Fixing a real hidden-deck leak (`100/100` deals → `0/100` leaked via 3-world sorted-pool determinizations + full 3-opponent orbit CFR) and measuring a verified `49.58% → 54.69%` jump across 480 fully seat-balanced Championship games (`+24.5` wins).
4. Zero-FFI neural inference: training residual networks in PyTorch (Apple Silicon MPS), exporting float32 weights to JSON, and hot-loading into Rust behind Arc<NeuralModel>—plus honest latency comparisons (13.5ms heuristic vs ~720–858ms dense CPU inference).
5. Lessons from a parallel zero-dependency Rust poker solver (4-Mac cluster presolving 65,381 flops into SQLite, compressing 9-way bomb-pot JSON payloads from 10 MB to 3 KB).

Happy to tailor the angle to whatever your listeners enjoy most. Thanks for keeping the podcast awesome!

Best,
Matthew Yin
matthewlandonyin.com
```

---

### Track C: Highest-EV Commercial Outreach (B2B Publishers & Paid Workshop Leads)

> *Grounded in Astra's Monetization Audit (`ACCOUNT_PLAYBOOK.md`): One $7,500 solver/balance engagement equals ~192 annual $39 consumer subscriptions.*

#### Template C1 — Indie / Mid-Size Board Game Publisher Balance-Testing Wedge ($2,500 Diagnostic)
```text
Subject: Automated 100,000-game balance testing for [Upcoming Game / Studio Name]

Hi [Designer / Publisher Name] —

Congrats on [specific game they published or upcoming Kickstarter preview — 1 genuine observation about its mechanics].

I build high-speed Rust simulation & playtesting engines for multiplayer tabletop games. As a public benchmark of what's possible, I recently ran 100,000 4-player Splendor simulations in 3.12 seconds + 40,072 deep search turns to quantify exact seat-order advantage, dominant strategies, and kingmaking traps—paired with an interactive browser explorer:
https://matthewlandonyin.com/demos/splendor-gto/

Most tabletop studios only get 50–150 human playtests before locking print files. I'm offering a focused **Balance Diagnostic** for upcoming strategy titles before print run:
- Custom Rust simulator of your exact prototype rules
- 100,000+ automated games quantifying 1st-player edge, snowballs, dead cards/combos, and kingmaking frequency
- Interactive browser prototype + calibrated AI bots your playtesters can test immediately

If you have a prototype in late development and want to catch edge-case exploits before printing, I'd love to hop on a quick 15-minute call (no obligation—happy to sanity-check whether your ruleset is a good fit for automated simulation first).

Best,
Matthew Yin
matthewlandonyin.com
```

#### Template C2 — Technical Workshop / Cohort Interest Capture (Use Inside Day-11 Substack & Day-18 *Zero to Solver* Post)
```markdown
**Interested in building your own Rust multiplayer game solver?**
I'm gauging interest in a small 4-week live engineering workshop (*Zero to Solver*, 25 engineers max): writing a zero-allocation Rust game engine, chance-aware MCTS, exact endgame alpha-beta/Max^n, zero-FFI PyTorch MPS bridges, and zero-backend browser demos from scratch.
Reply to this email (or DM `@mlyin`) with **"RUST SOLVER"** and the game you'd want to solve—if 20+ engineers want in, I'll open Cohort #1.
```

---

## Part 4: Launch-Day Rapid-Response Escalation Playbook

| Scenario During Launch | Immediate Action |
| :--- | :--- |
| **HN hits Front Page (>100 pts)** | Pause all unrelated work; stay glued to HN replies for 6 hours. Ensure Cloudflare static assets stay 100% cached (zero backend = zero server crash risk!). Do NOT edit the page mid-surge unless fixing a genuine breaking JS bug. |
| **HN critic attacks "GTO" / "0.090% Nash gap" label** | Agree warmly and cite our explicit disclosure: *"Totally fair pushback — we use 'Hybrid GTO' as shorthand for our SO-ISMCTS + local RM+ refiner + selective Max^n pipeline, and explicitly note `0.090pp` is a root candidate selection gap, not a global 4p exploitability bound. Here's the exact line in `cfr.rs`..."* Honesty turns critics into top-comment defenders. |
| **Someone points out card-scan IP (`web/public/cards/`)** | Acknowledge cleanly and proactively: *"Great point — this is a free, non-commercial open-source research demo; we are building an original procedural SVG/vector card renderer before any commercial or sponsored use."* |
| **TikTok / Short hits >50k views quickly** | Immediately pin a top comment linking the Daily Puzzle concept + reply to the top 3 highest-liked debate comments with a follow-up video response using `@FourthSeat`! |
| **Publisher / Quant Recruiter DMs** | Reply within 2 hours with a clean calendar link + 1-paragraph summary of relevant engine (`splendor-gto-solver`, `local-gto-studio`, `guandan-solver`) — never pitch a generic deck; ask what specific problem they're trying to solve. |
