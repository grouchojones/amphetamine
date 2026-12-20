# Episode 1 Render Pass Spec — Amphetamine (v2)

Settled 2026-12-17 against the audit at `takes/2026-12-17-render-pass-audit/`. This version supersedes the first issue; where they differ, this governs.

## Scope

One render pass across all episode masters: loudness, the Episode 1 closing-line retake, credits levels. Amends `claude/theme_music_spec.md` (§4).

## 1. Loudness

Confirmed faults: the credits voice runs 2.9–5.9 LU above the surrounding dialogue (E2–E4), and E1 sits hot at −14.2 LUFS against E2–E4 at −16 to −20.

The Ghost's levels are structure, not fault. He has two registers: narrator (poem, trivia, dawn lines, trailer blurb) at about −13 LUFS, and in scene at about 4 LU under the Man and Woman, consistently in every episode. Settled: the two-register scheme stands; the in-scene Ghost sits at **−4 LU** against the Man and Woman of the same episode. No single global offset.

Order of work:

1. Audit — done 2026-12-17. Raw ebur128 output at `takes/2026-12-17-render-pass-audit/audit-raw.txt`, one file per measurement in `raw/`.
2. Ghost per-line pass, measured from the pre-mix stems (mastered-file figures are beat-contaminated in E3/E4). Classify each line by register. Re-gain outliers to register: narrator lines to the narrator level, in-scene lines to −4 LU against the episode's Man/Woman. Known outliers: E2's soliloquy. Report per-line numbers before and after.
3. Normalise every episode to **−16 LUFS integrated**, true-peak limiter ceiling **−1.0 dBTP**. E3/E4 take ~1.6 dB of peak limiting; E1 comes down from −14.2. Rationale: masters left at −20 get Spotify's limiter instead, uncontrolled, when boosted toward −14.
4. Credits voice region within **±1 LU** of the surrounding dialogue-gated loudness, every episode; never above it.
5. Re-render masters as 44.1 kHz, 16-bit WAV; re-encode all distribution formats from the new masters; replace the Spotify uploads. Do not patch encodes.

Listening check: the originating complaint was the in-scene Ghost's intelligibility on headphones. The −4 LU offset is kept by design, so his audibility now rests on the −16 lift and the credits fix. If he is still hard to make out after the pass, the knob is the offset (−4 → −3), not the file level.

## 2. Closing line retake — "Do you feel it too?"

The line carries two gestures in four words and they must be sequenced, not blended:

- **"you"** — the cut: does a dead man feel anything at all? Sarcastic, pointed.
- **"too"** — the turn: she concedes she feels it. Softer, seductive.

Directions auditioned:

1. Cut on *you*, soften into *too*.
2. Cut on *you*, hold the edge, soften only on the final vowel of *too*.
3. Near-flat until *you*, then the whole second half warm.

Any take with uniform stress on both words is rejected.

Mic placement: the Woman is room-distance and wet throughout the episode. For this one line she steps half a step closer to the mic — drier, more present — applied at the splice, not baked into the takes. Not fully close-and-dry; that register belongs to the Ghost.

Status: the line was previously re-recorded once; the teasing take is live. Audition reel at `takes/2026-12-17-ep1-feel-audition/` — clip 0 is the live take, clips 1–6 the three directions. Selection is the author's; splice held until made.

## 3. Credits — settled

Credits stay as built and approved: the Woman's voice, over the theme, ending in the 10 s fade. The Ghost-voiced dry credits in the first issue of this spec are withdrawn; they were specified without knowledge of the approved asset. The fix is levels only (§1 step 4).

Open option, author's call: add the character descriptions to the Woman's credits script — her reading her own description is in character. Copy from the v5 character block (v3 carries only terse one-liners).

## 4. Amendment to theme_music_spec — revised

The first issue's reorder (theme tail → silence → credits) is withdrawn. The approved masters run: programme → credits over the theme → 10 s fade to end of file. theme_music_spec v3 states this; "Nothing follows it", the no-added-fade rule on the composed tail, and the −60 dBFS final-second check are superseded.

## 5. Verification

1. Each master: −16 LUFS ±0.5 integrated, true peak ≤ −1.0 dBTP.
2. Credits voice within ±1 LU of surrounding dialogue-gated loudness, every episode.
3. Ghost per-line levels on register, stem-measured: narrator level consistent across episodes; in-scene at −4 LU against the episode's Man/Woman.
4. Episode 1: selected closing-line take spliced; render a 15 s preview around it.
5. A/B each new master against its old at matched playback volume before upload.

## 6. Series forensic pass (remaining)

The Ghost level work moved into §1. The rest runs over the new masters.

**Layer 1 — parameter audit.** Read the assembly pipeline's per-line gain and reverb/wet settings. Cluster per character; flag outliers. Exact, cheap, runs before any audio analysis.

**Layer 2 — acoustic verification.** Per line segment on the rendered masters (speaker known from the script; no diarization):

- Dialogue-gated short-term LUFS per character
- Direct-to-reverberant ratio or C50 clarity (perceived mic distance)
- Spectral tilt (proximity effect)

**Layer 3 — synthesis artifact audit (Ghost priority).** Some lines sound synthetic for reasons acoustics cannot explain. The Ghost's dry close mic masks nothing, so he is most exposed. Admissibility rule: uncanny *timing* (over-regularity, too-perfect pacing) is in character — his voice is composed and constructed; uncanny *timbre* (metallic shimmer, smeared consonants, vocoder edge) is never admissible. Per line:

- Prosodic self-similarity: pitch-contour correlation across the character's lines (TTS repeats contour templates)
- F0 jitter/shimmer statistics vs the character's own corpus
- Breath presence and inter-phrase gap distribution
- Neural naturalness score (NISQA-class); ear-review the bottom decile

Remedy is regeneration in Fish Audio, never post-processing repair. Flagged-but-in-character lines may be kept deliberately; the keep/reject call is the author's.

**Discontinuity rule.** Do not flag deviation from a character's mean — players move; that is the intended natural variation. Model each character's per-line feature series as a smooth trajectory per episode and flag jumps (changepoint detection) with no scripted movement to justify them. The Ghost is modelled as two registers (narrator / in-scene); within each register his trajectory should be nearly flat — tight thresholds.

**Output.** Per-episode report: flagged lines with timestamps for ear review. The machine proposes; the ear decides.
