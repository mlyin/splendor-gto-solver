"""
Generates studio-quality Neural TTS voiceover segments (via edge-tts AndrewNeural)
for every narrative beat, measures exact clip durations with ffprobe, writes a
synchronization manifest (`audio/manifest.json`), and synthesizes a warm,
Vincent-Rubinetti-inspired felt-piano & ambient pad background score (`audio/music.wav`).
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path
import edge_tts
import numpy as np
from scipy.io import wavfile

VOICE = "en-US-AndrewNeural"  # Warm, calm, articulate 3Blue1Brown-like narrator voice
RATE = "-4%"  # Slightly deliberate, unhurried mathematical pacing

SCRIPT: list[tuple[str, str, list[tuple[str, str]]]] = [
    (
        "s1",
        "The 4-Player Simplex",
        [
            (
                "s1_b1",
                "Suppose you're sitting at a four-player table of Splendor—with Cities, Trading Posts, the Orient, and Strongholds all in play. What is the mathematically optimal move?",
            ),
            (
                "s1_b2",
                "In two-player chess or heads-up poker, every position lives on a one-dimensional tug-of-war: if I gain ten percent, you lose ten percent. One minimax equilibrium settles everything.",
            ),
            (
                "s1_b3",
                "Add two more players, and that line unfolds into a three-dimensional tetrahedron. Every board state is now a four-component win vector inside this simplex—where blocking the leader can accidentally hand the crown to player three.",
            ),
        ],
    ),
    (
        "s2",
        "Hidden Information & Determinization",
        [
            (
                "s2_b1",
                "There's a second wrinkle. Even though the market is face up, the decks are shuffled—and opponents can reserve top-deck cards completely face down.",
            ),
            (
                "s2_b2",
                "If a solver peeked at those hidden cards, it would cheat. Instead, all board states that look identical to you form a single information set. Before every simulation, our Rust engine shuffles only the unknown cards into a consistent parallel universe.",
            ),
        ],
    ),
    (
        "s3",
        "4-Color SO-ISMCTS",
        [
            (
                "s3_b1",
                "Inside each sampled universe, four parallel threads grow an Information-Set Monte Carlo search tree—running sixteen hundred simulations in about ten milliseconds.",
            ),
            (
                "s3_b2",
                "At each branch, the active player balances empirical win rate against curiosity using the PUCT rule. Crucially, every edge stores a full four-color equity vector, and each seat maximizes only its own color.",
            ),
        ],
    ),
    (
        "s4",
        "Regret-Matching+ & GTO Mixing",
        [
            (
                "s4_b1",
                "Tree search alone favors a single best line. Yet on turn one, when taking White, Red, and Black is barely ahead of Blue, Red, and Black, playing one move one hundred percent of the time makes you predictable.",
            ),
            (
                "s4_b2",
                "So we solve a four-player counterplay subgame with four hundred iterations of Discounted Regret-Matching Plus. Cumulative regrets smoothly converge to mixed GTO frequencies—driving the epsilon-Nash exploitability gap near zero.",
            ),
        ],
    ),
    (
        "s5",
        "Expansions & Exact Max^n Endgame",
        [
            (
                "s5_b1",
                "Now turn on all four expansions at once. Buying an Orient cascade, pairing a satchel, taking a Trading Post bonus gem, and placing a Stronghold tower in a single turn would explode into thirty thousand compound actions.",
            ),
            (
                "s5_b2",
                "We eliminate that explosion by breaking turns into sequential micro-phases—shrinking thirty thousand choices down to roughly twenty-five clean branches per step.",
            ),
            (
                "s5_b3",
                "And once anyone approaches fifteen points or a City tile, an exact Max-n endgame solver kicks in. Because the four win shares sum to one, the instant any move proves a hundred-percent forced win, every remaining subtree prunes away immediately.",
            ),
        ],
    ),
    (
        "s6",
        "Self-Play Neural Loop",
        [
            (
                "s6_b1",
                "Finally, to learn intuition beyond hand-crafted heuristics, Rust plays self-play games across every expansion and feeds two hundred twenty-four seat-rotated features into a PyTorch residual network on Apple Silicon—jointly predicting policy, four-player equity, and CFR regrets.",
            ),
            (
                "s6_b2",
                "Together, Information-Set search, regret-matched mixing, exact endgame pruning, and neural self-play turn a four-player gem race into a real-time GTO coach.",
            ),
        ],
    ),
]


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


async def generate_voices(audio_dir: Path) -> dict:
    manifest = {"voice": VOICE, "scenes": {}}
    for scene_id, title, beats in SCRIPT:
        scene_entries = []
        for beat_id, text in beats:
            mp3_path = audio_dir / f"{beat_id}.mp3"
            wav_path = audio_dir / f"{beat_id}.wav"
            if not wav_path.exists() or wav_path.stat().st_size < 4096:
                for attempt in range(4):
                    try:
                        comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
                        await comm.save(str(mp3_path))
                        break
                    except Exception as e:
                        if attempt == 3:
                            raise
                        print(f"  [TTS retry {attempt+1}] {beat_id}: {e}")
                        await asyncio.sleep(2.0 * (attempt + 1))
                # Convert to clean 48kHz stereo WAV for precision mastering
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
        manifest["scenes"][scene_id] = {
            "title": title,
            "beats": scene_entries,
        }
    return manifest


def synthesize_ambient_piano(out_wav: Path, total_seconds: float) -> None:
    """
    Synthesizes a warm, gentle, contemplative 3Blue1Brown-style felt piano &
    soft sine pad progression (Cmaj9 -> Am9 -> Fmaj7#11 -> G6add9) at 48 kHz.
    """
    sr = 48000
    n_samples = int(total_seconds * sr)
    t_all = np.arange(n_samples, dtype=np.float32) / sr
    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    # Frequencies (Hz) for warm Rhodes/felt-piano voicings
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63, 493.88],  # Cmaj9
        [110.00, 164.81, 220.00, 246.94, 329.63, 392.00],  # Am9
        [87.31, 174.61, 220.00, 246.94, 329.63, 440.00],   # Fmaj7#11
        [98.00, 196.00, 246.94, 293.66, 329.63, 440.00],   # G6add9
    ]
    arpeggio_offsets = [0.0, 0.45, 0.90, 1.35, 2.0, 2.55, 3.10, 3.55]

    bar_len = 4.2
    num_bars = int(np.ceil(total_seconds / bar_len))

    for bar in range(num_bars):
        chord = chords[bar % len(chords)]
        t0 = bar * bar_len

        # Soft warm pad swelling gently across the bar
        s0 = int(t0 * sr)
        s1 = min(n_samples, int((t0 + bar_len + 0.8) * sr))
        if s1 <= s0:
            continue
        tb = np.arange(s1 - s0, dtype=np.float32) / sr
        pad_env = np.sin(np.clip(tb / (bar_len + 0.8), 0, 1) * np.pi) ** 1.4
        pad = np.zeros_like(tb)
        for idx, f in enumerate(chord[:4]):
            pad += 0.14 * np.sin(2 * np.pi * f * tb + idx * 0.4)
            pad += 0.04 * np.sin(2 * np.pi * f * 2.0 * tb)
        left[s0:s1] += pad * pad_env * 0.22
        right[s0:s1] += pad * pad_env * 0.22

        # Felt-piano arpeggiated notes with gentle stereo pan & natural exponential decay
        for ni, off in enumerate(arpeggio_offsets):
            nt0 = t0 + off
            if nt0 >= total_seconds:
                break
            freq = chord[(ni * 2 + bar) % len(chord)] * (2.0 if ni >= 5 else 1.0)
            note_dur = 2.6
            ns0 = int(nt0 * sr)
            ns1 = min(n_samples, int((nt0 + note_dur) * sr))
            if ns1 <= ns0:
                continue
            tn = np.arange(ns1 - ns0, dtype=np.float32) / sr
            # Soft felt hammer attack (12ms) + warm decay
            attack = np.clip(tn / 0.014, 0, 1)
            env = attack * np.exp(-tn * 1.45)
            tone = (
                0.70 * np.sin(2 * np.pi * freq * tn)
                + 0.22 * np.sin(2 * np.pi * freq * 2.0 * tn) * np.exp(-tn * 2.6)
                + 0.07 * np.sin(2 * np.pi * freq * 3.0 * tn) * np.exp(-tn * 4.5)
            )
            pan = 0.5 + 0.28 * np.sin(ni * 1.1 + bar)
            amp = 0.16 if ni == 0 else 0.11
            left[ns0:ns1] += tone * env * amp * (1.0 - pan * 0.35)
            right[ns0:ns1] += tone * env * amp * (0.65 + pan * 0.35)

    # Gentle stereo delay reverb shimmer
    delay1 = int(0.19 * sr)
    delay2 = int(0.37 * sr)
    wet_l = left.copy()
    wet_r = right.copy()
    wet_l[delay1:] += 0.26 * right[:-delay1]
    wet_r[delay1:] += 0.26 * left[:-delay1]
    wet_l[delay2:] += 0.15 * left[:-delay2]
    wet_r[delay2:] += 0.15 * right[:-delay2]

    # Smooth fade in/out
    fade_in = np.clip(t_all / 2.0, 0, 1)
    fade_out = np.clip((total_seconds - t_all) / 3.0, 0, 1)
    master_env = fade_in * fade_out
    stereo = np.stack([wet_l * master_env, wet_r * master_env], axis=-1)
    peak = np.max(np.abs(stereo)) + 1e-6
    stereo = (stereo / peak * 0.72 * 32767.0).astype(np.int16)
    wavfile.write(str(out_wav), sr, stereo)
    print(f"  [Music] Synthesized {total_seconds:.1f}s ambient felt-piano score -> {out_wav}")


async def main() -> None:
    audio_dir = Path(__file__).resolve().parent / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest = await generate_voices(audio_dir)

    # Compute total episode length (sum of all voice beats + deliberate 3b1b breathing pauses)
    total_dur = 4.0  # intro + outro padding
    for s in manifest["scenes"].values():
        for b in s["beats"]:
            total_dur += b["duration"] + 1.2
        total_dur += 1.0

    music_wav = audio_dir / "music.wav"
    synthesize_ambient_piano(music_wav, total_dur + 4.0)
    manifest["music_wav"] = str(music_wav)
    manifest["estimated_total_seconds"] = round(total_dur, 2)

    manifest_path = audio_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"Saved audio manifest ({total_dur:.1f}s est.) -> {manifest_path}")


if __name__ == "__main__":
    asyncio.run(main())
