"""
Generates studio-clean Neural TTS narration (en-US-BrianMultilingualNeural at
natural +0% cadence, broadcast vocal EQ + EBU R128 loudnorm) and a whisper-soft
low-passed warm ambient pad for the rebuilt Base 4-Player Splendor GTO Solver
explainer episode (`audio_base_v2/manifest.json`).

Every unit, formula, symbol, and benchmark is explicitly defined in plain
English before it appears on screen.
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path
import edge_tts
import numpy as np
from scipy.io import wavfile

from make_audio import probe_duration

VOICE = "en-US-BrianMultilingualNeural"
RATE = "+0%"

SCRIPT: list[tuple[str, str, list[tuple[str, str]]]] = [
    (
        "s0",
        "Classic 4-Player Base Rules",
        [
            (
                "b0_1",
                "Today, we are going to build a four-player Base Splendor Game Theory Optimal solver completely from scratch. No skipped steps, and no unexplained jargon.",
            ),
            (
                "b0_2",
                "First, let's set the table. Four players share a bank of seven gems in each of five colors, plus five wild Gold chips. Between them sit twelve face-up development cards across three tiers, along with five Nobles worth three Victory Points each.",
            ),
            (
                "b0_3",
                "On your turn, you pick one of four legal moves. Take three different gems, or take two of the same color if at least four remain in the bank. You can reserve a card for later and collect one wild Gold chip. Or you can buy a card to earn Victory Points and a permanent color discount for the rest of the game. The first player to reach fifteen points triggers the final round, and ties go to the player with fewer bought cards.",
            ),
        ],
    ),
    (
        "s1",
        "Why Minimax Breaks at 4 Players",
        [
            (
                "b1_1",
                "Now here is our first big hurdle. In a two-player game like chess, every position sits on a simple tug-of-war line. If my win chance goes up by ten percent, yours must drop by ten percent. Hurting you always helps me.",
            ),
            (
                "b1_2",
                "Add two more seats, and that line unfolds into a three-dimensional pyramid called a probability simplex. Every board state is now a list of four win probabilities that add up to one hundred percent.",
            ),
            (
                "b1_3",
                "Inside this pyramid, hurting the leader can completely backfire. Suppose Player Two leads at forty-six percent, and you spend your turn blocking their best card. Player Two crashes to sixteen percent. Yet your own win chance actually dips from twenty-four to twenty-two percent, while Player Three shoots up to forty-nine percent. Game theorists call this the kingmaking paradox.",
            ),
            (
                "b1_4",
                "There is a second catch. Just like Rock Paper Scissors, if you play predictably, three opponents will choke your favorite colors. So Game Theory Optimal means choosing a balanced mix of moves. In math terms, an epsilon Nash equilibrium means that no single player can improve their win chance by more than a tiny sliver, epsilon, by switching strategies alone.",
            ),
        ],
    ),
    (
        "s2",
        "Hidden Decks & Information Sets",
        [
            (
                "b2_1",
                "Next comes hidden information. Although twelve market cards are face up, the three draw decks are shuffled face down, and opponents can blindly reserve cards off the top of any stack.",
            ),
            (
                "b2_2",
                "A fair solver can never peek under those decks. Instead, all possible hidden deck orders that look identical from your seat form one Information Set, written I sub p. Before every simulation, our solver shuffles only the unknown cards into a plausible parallel world, and keeps one shared search tree across all worlds so it picks moves that work no matter what is hidden.",
            ),
        ],
    ),
    (
        "s3",
        "Eval Points, Arena Test & Softmax",
        [
            (
                "b3_1",
                "Now, how do we tell who is winning in the middle of a game, long before anyone reaches fifteen points? Think of it like chess, where a pawn counts as one point and a queen counts as nine. We invent one shared ruler called eval points. Eval points are not win percentages. They are internal strength points that let us add Victory Points, permanent cards, Noble progress, and temporary gems on one scale. Our very first prototype priced raw gems too high, at zero point six two eval points each. Spending four gems cost two point four eight eval points, which looked worse than buying a zero-point discount card. So the bot hoarded ten gems and refused to buy anything.",
            ),
            (
                "b3_2",
                "To fix that, every weight must match Splendor's real economics. Each Victory Point starts at four point four eval points. Once a player reaches ten points, we add a steep squared sprint bonus, zero point nine times points minus nine squared, because going from thirteen to fourteen points almost ends the game. Permanent discount cards start at two point six five eval points early, when they pay discounts for twenty turns, and fade smoothly to one point eight zero late in the game. Being one to three cards away from your closest Noble adds four minus the missing cards times one point three five, up to four point zero five when you are one card away. And temporary gem chips score only zero point three four each for your first six chips, dropping to zero point one eight past six so the bot spends gems instead of hoarding.",
            ),
            (
                "b3_3",
                "How do we test whether those weights actually work? We run a twelve-game four-player Arena tournament. One seat runs our Hybrid solver, rotating fairly across seats one through four. The other three seats run strong greedy bots. Those greedy bots do zero look-ahead. Each turn, they simply score every legal move with a one-turn rule-of-thumb checklist, like buy Victory Point cards first or grab needed gems, and blindly pick the highest score. If all four seats were equally skilled, each player would win one in four games, or twenty-five percent. Our buggy gem-hoarding bot won zero out of twelve games. After fixing the weights, our solver won ten out of twelve, jumping from zero percent to eighty-three point three percent.",
            ),
            (
                "b3_4",
                "Wait. Does earning one Victory Point, worth four point four eval points, mean your win chance goes up by four point four percent? No. Win percentages cannot add linearly forever, or eight points would pass one hundred percent. Instead, we pass all four eval scores into a function called Softmax, dividing by a scale factor called temperature, T, around six point three five in midgame. Watch what happens when all four players start tied at fifty eval points, or twenty-five percent each. If Player One gains one Victory Point, adding four point four eval points, the ratio e to the four point four over six point three five equals two point zero. That doubles Player One's relative odds, turning weights of one, one, one, one into two, one, one, one. So Player One jumps from twenty-five percent to forty percent, while the other three drop to twenty percent each.",
            ),
            (
                "b3_5",
                "Here is that same Softmax ruler on a real Round eleven board. Player Two shows nine Victory Points on the scoreboard while Player One shows only eight. Yet Player One has more permanent discounts and is closer to a Noble, scoring fifty-six point eight eval points against fifty-six point one. Softmax translates that narrow lead into thirty-nine point four percent win equity versus thirty-five point three percent.",
            ),
        ],
    ),
    (
        "s4",
        "4-Color Tree Search & PUCT",
        [
            (
                "b4_1",
                "A static score only judges the board right now. To plan several turns ahead, four parallel threads run sixteen hundred practice futures in about ten milliseconds using Information-Set Monte Carlo Tree Search. At the bottom of each simulated path, our Softmax function outputs a four-color win bar, and all four numbers flow back up the tree so each seat maximizes only its own color.",
            ),
            (
                "b4_2",
                "At every branch, how does the search decide which move to test next? It adds two numbers together: proven strength plus curiosity. Q sub p is the active player's average win rate on that move so far. The right term is curiosity: a tuning dial c, times P, the starting guess from our one-turn checklist, multiplied by the square root of legal parent visits divided by one plus how many times we have already tested this move.",
            ),
            (
                "b4_3",
                "Watch how cleanly that balances focus and exploration. First, the search tests its favorite starting guess, buying a Tier two card, and sends that four-color result back to the root. As visit count N grows, the curiosity bonus shrinks, so the search automatically branches out to inspect taking three gems instead of getting tunnel vision.",
            ),
        ],
    ),
    (
        "s5",
        "Regret-Matching+ & GTO Mixing",
        [
            (
                "b5_1",
                "Tree search alone still tends to pick one single favorite move every time. On turn one, suppose taking White, Red, and Black wins twenty-six point six percent of the time, while Blue, Red, and Black wins twenty-six point one percent. That gap is only half a percent. Playing the first move one hundred percent of the time makes you easy for three opponents to read and block.",
            ),
            (
                "b5_2",
                "To compute a true mixed strategy, we run four hundred quick rounds of Discounted Regret Matching Plus. Think of regret in plain English: after seeing how a round turned out, how much extra win chance would you have earned by picking move a instead of your current mix? We fade older rounds slightly with gamma, ignore negative regrets by flooring them at zero, and play each move in proportion to its positive regret.",
            ),
            (
                "b5_3",
                "We also prune obvious blunders that lose more than two point five percent win chance, forcing them to zero. Within a few hundred passes, the frequencies settle smoothly to eighty-seven percent White, Red, and Black and thirteen percent Blue, Red, and Black, shrinking the epsilon Nash gap to just zero point zero seven percent.",
            ),
        ],
    ),
    (
        "s6",
        "Exact 15-VP Max^n Endgames",
        [
            (
                "b6_1",
                "Once any player reaches thirteen Victory Points or enters the final round, random simulations are no longer sharp enough. A single missed card-count tie-breaker can decide the entire match. So the engine switches to an exact solver called Max N. Instead of guessing, it checks every legal move sequence to the finish line, where each of the four players maximizes only their own exact win or loss.",
            ),
            (
                "b6_2",
                "Here is the trick that makes exact search fast. Because all four players' win shares must add up to one hundred percent, the instant our first move proves a one-hundred-percent forced win, like hitting fifteen points with fewer cards than Player Two, no other move can possibly beat one hundred percent. Every remaining sibling branch gets pruned immediately.",
            ),
        ],
    ),
    (
        "s7",
        "PyTorch Self-Play Neural Net",
        [
            (
                "b7_1",
                "Finally, can the solver learn deeper intuition than hand-tuned eval weights? We train a small PyTorch Residual Neural Network through self-play. Strip away the buzzwords, and it is just three simple ideas: layers of weighted sums, a simple filter called Re-Loo that turns negative numbers into zero, and skip connections that add the input back to the output so deep layers train cleanly.",
            ),
            (
                "b7_2",
                "Before feeding a board into the network, we rotate the four seats so the active player always sits in slot zero. That simple symmetry multiplies our training data efficiency by four. The network outputs three predictions at once: which legal moves look best, all four players' win chances, and expected regrets. Exported as a plain JSON file, our Rust engine loads the weights directly with zero external libraries.",
            ),
            (
                "b7_3",
                "Put all five pieces together: honest Information Sets, calibrated eval points and Softmax, four-color tree search, regret-matched mixing, exact endgame pruning, and neural self-play. That is how a real-time four-player Base Splendor GTO coach thinks.",
            ),
        ],
    ),
]


def synthesize_clean_pad(out_wav: Path, total_seconds: float) -> None:
    """
    Synthesizes an ultra-clean, whisper-soft warm low-frequency harmonic pad
    (Cmaj9 -> Am9 -> Fmaj7 -> G6) with ZERO bright/cluttered arpeggio notes so
    the spoken narration sits completely clear and unobstructed in the midrange.
    """
    sr = 48000
    n_samples = int(total_seconds * sr)
    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    # Low, warm root + fifth + gentle ninth voicings (mostly 87–294 Hz)
    chords = [
        [130.81, 196.00, 246.94, 293.66],  # Cmaj9
        [110.00, 164.81, 220.00, 246.94],  # Am9
        [87.31, 130.81, 174.61, 220.00],   # Fmaj7
        [98.00, 146.83, 196.00, 246.94],   # G6
    ]
    bar_len = 6.0  # Slow, meditative 6-second chord swells
    num_bars = int(np.ceil(total_seconds / bar_len))

    for bar in range(num_bars):
        chord = chords[bar % len(chords)]
        t0 = bar * bar_len
        s0 = int(t0 * sr)
        s1 = min(n_samples, int((t0 + bar_len + 1.5) * sr))
        if s1 <= s0:
            continue
        tb = np.arange(s1 - s0, dtype=np.float32) / sr
        env = np.sin(np.clip(tb / (bar_len + 1.5), 0.0, 1.0) * np.pi) ** 1.6
        pad_l = np.zeros_like(tb)
        pad_r = np.zeros_like(tb)
        for idx, f in enumerate(chord):
            w = 0.28 / (1.0 + 0.35 * idx)
            # Subtle stereo detune for silky warmth
            pad_l += w * np.sin(2.0 * np.pi * f * tb)
            pad_r += w * np.sin(2.0 * np.pi * (f * 1.0012) * tb + 0.4 * idx)
        left[s0:s1] += pad_l * env
        right[s0:s1] += pad_r * env

    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    stereo = np.stack([left / peak * 0.72, right / peak * 0.72], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    wavfile.write(str(out_wav), sr, pcm)
    print(f"  [Music] Synthesized {total_seconds:.1f}s clean warm pad -> {out_wav}")


async def generate_voices(audio_dir: Path) -> dict:
    manifest = {"voice": VOICE, "rate": RATE, "scenes": {}}
    voice_fx = (
        "highpass=f=85,"
        "equalizer=f=2900:width_type=o:width=1.4:g=2,"
        "acompressor=threshold=-18dB:ratio=2.2:attack=10:release=120,"
        "loudnorm=I=-16:TP=-1.5:LRA=9"
    )
    for scene_id, title, beats in SCRIPT:
        scene_entries = []
        for beat_id, text in beats:
            mp3_path = audio_dir / f"{beat_id}.mp3"
            wav_path = audio_dir / f"{beat_id}.wav"
            if not wav_path.exists() or wav_path.stat().st_size < 4096:
                for attempt in range(6):
                    try:
                        comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
                        await comm.save(str(mp3_path))
                        break
                    except Exception as e:
                        if attempt == 5:
                            raise
                        print(f"  [TTS retry {attempt+1}] {beat_id}: {e}")
                        await asyncio.sleep(2.0 * (attempt + 1))
                subprocess.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-v",
                        "error",
                        "-i",
                        str(mp3_path),
                        "-af",
                        voice_fx,
                        "-ar",
                        "48000",
                        "-ac",
                        "2",
                        str(wav_path),
                    ],
                    check=True,
                )
            dur = probe_duration(wav_path)
            scene_entries.append(
                {
                    "id": beat_id,
                    "text": text,
                    "wav": str(wav_path),
                    "duration": round(dur, 3),
                }
            )
            print(f"  [TTS] {beat_id}: {dur:.2f}s", flush=True)
        manifest["scenes"][scene_id] = {"title": title, "beats": scene_entries}
    return manifest


async def main() -> None:
    audio_dir = Path(__file__).resolve().parent / "audio_base_v2"
    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest = await generate_voices(audio_dir)

    total_dur = 6.0
    for s in manifest["scenes"].values():
        for b in s["beats"]:
            total_dur += b["duration"] + 0.95
        total_dur += 0.95

    music_wav = audio_dir / "pad_base_v2.wav"
    synthesize_clean_pad(music_wav, total_dur + 12.0)
    manifest["music_wav"] = str(music_wav)
    manifest["estimated_total_seconds"] = round(total_dur, 2)

    manifest_path = audio_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"Saved Base v2 audio manifest ({total_dur:.1f}s est.) -> {manifest_path}")


if __name__ == "__main__":
    asyncio.run(main())
