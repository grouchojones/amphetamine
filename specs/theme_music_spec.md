# Theme Music Integration Spec — Amphetamine (v2)

## Purpose

Integrate the series theme into the episode audio masters. The theme is the only non-diegetic music in the series. It plays when the Ghost is between worlds, and at no other time. The play is serialised as four episodes; BED and CURTAIN regions are fixed for every episode, and only the mid-episode FRAGMENT cue changes. This version adds the Episode 1 cue sheet.

## Source assets

| Asset | Location |
|---|---|
| Theme | `C:\Dev\amphetamine\music\Gas Stop, Prom Night [2316851213].wav` |
| Episode script | `script\Amphetamine_v5_audio.md` |
| Episode dialogue/SFX assembly | Existing Fish Audio pipeline output |

Theme file properties: 44.1 kHz, 16-bit PCM stereo, duration 5:26.64.

This file is a SoundCloud-derived WAV (lossy source). All edits are defined as timestamps against this file. When the original master arrives from Adrian North, swap the source file and re-render with the same timestamps. Verify the replacement is the same duration (±0.5 s) before re-rendering; if it differs, flag and stop.

## Where things live

`music\` holds only the composer's source file (and, when exported, the licence thread in `music\licence\`). Everything made from it follows the project's one rule: a dated run folder under `takes\` with a `manifest.json`.

| What | Folder |
|---|---|
| The three regions, cut from the source | `takes\2026-12-10-theme-regions\` |
| Placement previews (curtain, bed D/A, the statement) | `takes\2026-12-10-theme-previews\` |
| Demos sent to Adrian North | `takes\2026-12-10-ep1-demos-for-adrian\` |
| Episode 1 ending variants | `takes\2026-12-10-ep1-endings\` |
| Episode 1 master with the theme | `takes\2026-12-10-ep1-master-theme\` |

## Theme regions (timestamps in source file)

| Region | In | Out | Character |
|---|---|---|---|
| BED | 0:02.0 | 0:35.4 | Flat plateau, −9 to −7 dB below track peak. The last 2.4 s (0:33.0–0:35.4, the start of the build) exist only to be faded over: never audible at full level. |
| FRAGMENT | 3:28.0 | 3:43.0 | Bass-less suspended passage (provisional — see Open items) |
| CURTAIN | 4:40.0 | 5:26.64 | Final crescendo, peak at ~5:07, natural die-away to composed silence |

## Series rules

- The theme is the only non-diegetic music. Diegetic party sound (the beat from below, music through doors) is unchanged by this spec.
- The theme never plays under the dawn chorus SFX. Adjacent, never simultaneous.
- The FRAGMENT plays only where an episode contains a crossing moment — a line it can be anchored to. An episode with no crossing has no fragment.
- Episode front-matter (the "C is for charlie" poem, the title announcement) takes no theme. It is packaging, not crossing.
- BED always pairs with the Ghost's trivia, wherever the trivia falls in the episode. BED never extends past source 0:35.4, and 0:33.0–0:35.4 is only ever heard inside the fade-out.
- CURTAIN ends every episode. Nothing follows it. No added fade on its tail.

## Episode 1 cue sheet

As built and signed off 2026-12-10: `takes/2026-12-11-ep1-master-theme-d/` (the BED sequence from demo E with a 10 s fade and 1 s of air; the ending from C3). Times are episode times.

Episode 1 runs from the opening to "Do you feel it too?", then the credits, then the curtain. The space for the theme was made by re-timing the read (sanctioned): the dawn lines and everything after them come 36.12 s later than in the first published Episode 1.

### Placement 1 — BED: the theme's statement

**Cut from Episode 1 on 2026-12-16** (director: "i made a mistake with this episode. i want to cut the early theme music at 1.20. the dry audio of ep2 is superior."; `takes/2026-12-16-ep1-dry`). The statement is gone: 29.4 s were cut between the wind after "…I'm smart." and the air before the house music, joined with a 0.4 s crossfade in wind only. The house music now fades up about 2.3 s after "smart". Episode 1, like Episode 2, opens dry. The theme plays only under the end credits. The steps below record what was built and signed off on 2026-12-10.

1. Episode opens as assembled: wind and distant house music at 0:00, poem 0:05–0:30, title at 0:35, thunder at 0:38. No theme.
2. The trivia (0:44.6–1:15.4) is dry: no theme under it.
3. 1:16.4, after 1 s of silence: BED enters (source 0:02.0), 1.5 s quarter-sine rise, and plays alone at its solo level (+3.1 dB on the source: its loudest moments 6 dB under the dialogue's loudest).
4. BED plays out to source 0:31.3, ending at a natural breath (no new onsets 0:29.6–0:31.3): a slow 10 s quarter-sine fade over its last phrases, 1:35.7–1:45.7 (director: 6 s felt cut off). The 0:31.3 phrase and the build (0:33) are never heard.
5. 1:45.7–1:46.7: a breath of air, wind only, no music.
6. 1:46.7: the diegetic house music fades in from below over 4 s and holds; it drops under "They say at dawn…" (1:52.6) as it always did, and wells again after "…trapped."

### Placement 2 — FRAGMENT

Episode 1 has no fragment. The fragment belongs to Episode 4 (the Fibonacci count in the raid). See Open items.

### Placement 3 — Credits and CURTAIN (ending C3, signed off)

**Superseded for Episode 1 on 2026-12-15** (director: "listen-end-A"; `takes/2026-12-15-ep1-end-title-music`). This is the end treatment from Escape From Samsara. The credits are unchanged. The music under them is now the theme's opening, from source 0:02.0: it enters 3 s before the credits at −8 dB (4.5 s esin), rises 0.3 s after "Written in Python." over 2 s, then fades over 10 s into the breath at source 0:44.6. The episode ends there, at 5:22.1. CURTAIN no longer plays. This ending breaks two rules below: it adds a fade on the tail, and it runs past 0:35.4. The director: "don't worry about bibles - we can always be creative." The same run removes the beep at source 0:10.31–0:10.47 from the opening statement (master 1:24.71–1:24.87), using the repaired copy of the music. Steps 1–3 below still stand.

**Revised for Episodes 1 and 2 on 2026-12-16** (listener: "the end credits are a bit flat and quiet. except for the music, which is a bit loud. it is the swell of loudness at the end."; director: "by 'flat' my listener meant quiet"; chose trial "l"). The credits come up 2 dB. After the last word the theme rises only to 4 dB under full, not to full, then makes the same 10 s fade. The last line is now "Built in Python." (was "Written in Python."). Each episode also opens with 1 s of silence. Episode 2 (`takes/2026-12-17-ep2-master-o`) sets its end against its quieter scenes: theme and credits are 3.7 dB under Episode 1's gains, then the whole episode is raised 2 dB. Episode 1 (`takes/2026-12-16-ep1-close-c`) raises its credits by 1.3 dB, not 2, because that is the most that stays at or under −1 dBTP.

1. "Do you feel it too?" (4:29.7–4:31.0) plays out whole: scene 2a's own ending, the word's room tail and the dying beat, over about 2.5 s. It is seductive, not a query: never cut or fade into the word.
2. 4:33.0: the beat from below swells back (1.5 s rise), plays briefly and falls away (`pipeline/ep_coda.py --no-wind --rise 1.5`).
3. A beat or two of near-silence, then 4:39.0: CURTAIN enters on a 4.5 s S-curve (esin) fade-in, softly.
4. 4:42.5: the credits, in the WOMAN's voice (relaxed, her own voice; `takes/2026-12-11-ep1-credits-w2` take 1, cut in `takes/2026-12-11-ep1-credits-mix`, lines 1 s apart; text in `script/ep1-credits.txt`), over the theme, which is 8 dB down beneath them.
5. After "Written in Python." (ends 5:05.2) the theme rises over 2 s (5:05.5–5:07.5) into its crescendo and plays to its composed end. Nothing follows it; the episode ends where the track ends (5:25.6).

## Mastering targets

- Integrated loudness: −16 LUFS stereo.
- True peak: −1.0 dBTP.
- Output: 44.1 kHz, 16-bit WAV master; encode distribution formats from it.

## Verification

1. Measure integrated loudness and true peak; confirm targets.
2. Confirm BED is inaudible by "They say at dawn…" (render a 10 s window around the line, check the theme stem is at silence).
3. Confirm the final second of the episode is at or below −60 dBFS. Do not gate or fade the theme's tail to pass this; the tail is the composer's.
4. Spot-render the placements as separate preview clips for review before assembling the full master.

## Credit

Show notes line: `Theme: "Gas Stop, Prom Night" — Liminal Distance (Adrian North). Used with permission.` Confirm canonical track title against the Spotify release before publishing; the SoundCloud and Spotify titles may differ for the same piece.

## Open items

- Episode 4: the Fibonacci count now sits under the dawn chorus (sirens end before it; the chorus starts on "It's nearly light"). This breaks the never-simultaneous rule. Either the fragment cue moves or the sequence around the count changes. Decide when cutting Episode 4; do not resolve by guesswork.
- Episode 4: the curtain cue ("1 s after the single close bird") depends on which ending is used; the current assembly has no close bird. Decide when cutting Episode 4.
- Episodes 2 and 3: fragment cues not yet named. An episode gets a fragment only if a crossing line exists in it.
- FRAGMENT region (3:28–3:43) is provisional pending an ear check of source 3:20–4:00 for rhythmic pulse. If a pulse is audible, select a 10–15 s pulse-free window inside the same passage and update the table.
- Licence: WhatsApp confirmation thread to be exported and stored in the repo (`C:\Dev\amphetamine\music\licence\`).
