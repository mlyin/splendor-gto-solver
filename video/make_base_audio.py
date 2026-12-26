"""
Generates studio-quality Neural TTS voiceover segments (en-US-AndrewNeural) and
a warm felt-piano ambient score for the dedicated Base 4-Player Splendor GTO
Solver explainer episode (`audio_base/manifest.json`), explaining EVERY basic
concept patiently from scratch with zero expansion clutter (~6 minutes).
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path
import edge_tts

from make_audio import probe_duration, synthesize_ambient_piano

VOICE = "en-US-AndrewNeural"
RATE = "-4%"

SCRIPT: list[tuple[str, str, list[tuple[str, str]]]] = [
    (
        "s0",
        "The Base 4-Player Rules",
        [
            (
                "b0_1",
                "Welcome! Let's break down, piece by piece from scratch, how a four-player Base Splendor Game Theory Optimal solver actually thinks.",
            ),
            (
                "b0_2",
                "First, the basics of classic Splendor. Four players share a bank of seven gems in each of five colors, plus five wild Gold tokens, and a face-up market of twelve cards across three tiers.",
            ),
            (
                "b0_3",
                "On your turn, you pick one of four actions: take three different gems, take two of the same color if at least four remain, reserve a card for a Gold wild, or buy a card for Prestige Points and a permanent color discount forever. First to fifteen points triggers the final round, with ties broken by fewest cards—and attracting three-point Nobles along the way.",
            ),
        ],
    ),
    (
        "s1",
        "Why Minimax Breaks at 4 Players",
        [
            (
                "b1_1",
                "Now here is the first big surprise. In two-player chess or heads-up poker, every position sits on a one-dimensional tug-of-war: if I gain ten percent, you must lose ten percent. Hurting you always helps me, so one minimax rule settles everything.",
            ),
            (
                "b1_2",
                "Add two more players, and that simple line unfolds into a three-dimensional pyramid—a tetrahedron called the probability simplex. Every board state is now a four-number win vector summing to one hundred percent.",
            ),
            (
                "b1_3",
                "Inside this tetrahedron, hurting the leader can backfire. Suppose Player Two leads at forty-six percent, and you spend a turn blocking their card. Player Two drops to sixteen percent—but your own win chance actually dips while Player Three rockets to forty-nine percent! That's the kingmaking paradox.",
            ),
            (
                "b1_4",
                "And just like Rock-Paper-Scissors, being predictable lets three opponents choke your colors. So Game Theory Optimal—or epsilon-Nash equilibrium—means choosing a mix of moves where no player at the table can gain more than a tiny sliver epsilon by switching alone.",
            ),
        ],
    ),
    (
        "s2",
        "Hidden Decks & Information Sets",
        [
            (
                "b2_1",
                "Second basic hurdle: hidden information. Even though twelve market cards are face up, the three draw decks are shuffled face down, and opponents can blindly reserve cards off the top of any deck.",
            ),
            (
                "b2_2",
                "A fair solver is never allowed to peek. Instead, every hidden deck shuffle that looks identical to you forms one Information Set, I sub p. Before every simulation, our Rust engine shuffles only the unknown cards per tier into a consistent parallel universe—and shares one tree across those worlds so it never cheats with strategy fusion.",
            ),
        ],
    ),
    (
        "s3",
        "Scoring a Board & Softmax",
        [
            (
                "b3_1",
                "Next: how does the solver judge a midgame board before anyone reaches fifteen points? We learned a hilarious lesson early on. Our first prototype valued raw gem tokens too high—so spending four gems to buy a zero-point discount card actually lowered the score! The bot hoarded ten gems and lost every single match.",
            ),
            (
                "b3_2",
                "Fixing Splendor's true economics changed everything. Permanent engine bonuses and Prestige Points must strictly outweigh temporary gems—instantly jumping our four-player Arena win rate from zero percent to eighty-three percent.",
            ),
            (
                "b3_3",
                "Then a function called Softmax converts those four raw scores into win percentages summing to one hundred, using an adaptive temperature that stays gentle early on and sharpens near fifteen points. On this Round eleven board, even though Player Two shows nine points to your eight, Softmax correctly rates you ahead at thirty-nine percent thanks to your stronger bonuses and Noble threat.",
            ),
        ],
    ),
    (
        "s4",
        "4-Color SO-ISMCTS & PUCT",
        [
            (
                "b4_1",
                "Static scores only see right now. To plan many turns ahead, four parallel Rust threads imagine sixteen hundred practice futures in about ten milliseconds using Information-Set Monte Carlo Tree Search.",
            ),
            (
                "b4_2",
                "At every branch, the active player scores each legal move with the PUCT formula: Exploitation plus Curiosity. Q sub p is the proven average win rate for only that player's color. The right side adds a curiosity bonus scaled by a policy prior—high when a move is unvisited, and shrinking smoothly as visits grow.",
            ),
            (
                "b4_3",
                "Watch what happens: first the tree tests the top prior, Buy Tier two. After two visits, its curiosity bonus shrinks enough that PUCT automatically peeks at Take Gems—and at every leaf, a full four-color win vector flows back up the tree so each seat maximizes only its own color.",
            ),
        ],
    ),
    (
        "s5",
        "Regret-Matching+ & GTO Mixing",
        [
            (
                "b5_1",
                "Tree search alone still tends to pick one favorite move a hundred percent of the time. On turn one, if taking White, Red, and Black wins twenty-six point six percent while Blue, Red, and Black wins twenty-six point one percent, always playing one line makes you easy to block.",
            ),
            (
                "b5_2",
                "So we build a compact opponent counterplay subgame and run four hundred iterations of Discounted Regret-Matching Plus. On each pass, every move measures its regret—how much better it did than your current mix—floors negative regret at zero, and plays moves in proportion to positive regret.",
            ),
            (
                "b5_3",
                "Blended with Quantal Regularization to prune clear mistakes beyond two and a half percent loss, the solver converges to an unexploitable mix—like eighty-seven percent White-Red-Black and thirteen percent Blue-Red-Black—driving the epsilon-Nash gap down to zero point zero seven percent.",
            ),
        ],
    ),
    (
        "s6",
        "Exact 15-VP Max^n Endgames",
        [
            (
                "b6_1",
                "Once anyone reaches thirteen points or triggers the final round, random sampling isn't sharp enough—one missed tie-breaker can flip the game. So a deterministic Max-n endgame solver takes over, backing up exact four-player win tuples.",
            ),
            (
                "b6_2",
                "Because all four win probabilities sum to one, the instant our first ordered branch proves a one-hundred-percent forced win—like hitting fifteen points with fewer cards than Player Two—no sibling can ever beat one hundred percent, so every remaining branch slashes away immediately.",
            ),
        ],
    ),
    (
        "s7",
        "PyTorch Self-Play Neural Net",
        [
            (
                "b7_1",
                "Finally, to learn intuition beyond hand-crafted rules, we train a PyTorch Residual Neural Network via self-play. Strip away the jargon: it's simply layers of weighted averages, a ReLU filter that turns negatives to zero, and skip connections that add the input back so gradients flow cleanly.",
            ),
            (
                "b7_2",
                "We rotate the board features so seat zero is always the active player—multiplying training data efficiency by four—and jointly predict legal move probabilities, four-player win equity, and CFR regrets. Exported as pure JSON, Rust loads the weights directly with zero overhead.",
            ),
            (
                "b7_3",
                "Put those pieces together—fair Information Sets, four-color tree search, regret-matched mixing, exact endgame pruning, and neural self-play—and you have a real-time four-player Base Splendor GTO coach.",
            ),
        ],
    ),
]


async def generate_voices(audio_dir: Path) -> dict:
    manifest = {"voice": VOICE, "scenes": {}}
    for scene_id, title, beats in SCRIPT:
        scene_entries = []
        for beat_id, text in beats:
            mp3_path = audio_dir / f"{beat_id}.mp3"
            wav_path = audio_dir / f"{beat_id}.wav"
            if not wav_path.exists() or wav_path.stat().st_size < 4096:
                for attempt in range(5):
                    try:
                        comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
                        await comm.save(str(mp3_path))
                        break
                    except Exception as e:
                        if attempt == 4:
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
            print(f"  [TTS] {beat_id}: {dur:.2f}s")
        manifest["scenes"][scene_id] = {"title": title, "beats": scene_entries}
    return manifest


async def main() -> None:
    audio_dir = Path(__file__).resolve().parent / "audio_base"
    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest = await generate_voices(audio_dir)

    total_dur = 5.0
    for s in manifest["scenes"].values():
        for b in s["beats"]:
            total_dur += b["duration"] + 0.9
        total_dur += 0.9

    music_wav = audio_dir / "music_base.wav"
    synthesize_ambient_piano(music_wav, total_dur + 8.0)
    manifest["music_wav"] = str(music_wav)
    manifest["estimated_total_seconds"] = round(total_dur, 2)

    manifest_path = audio_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"Saved Base audio manifest ({total_dur:.1f}s est.) -> {manifest_path}")


if __name__ == "__main__":
    asyncio.run(main())
