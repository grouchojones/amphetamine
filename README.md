# Amphetamine: the audio production

*Amphetamine*, a ghost story by Groucho Jones, produced as an audio drama. The voices are made with Fish Audio and directed by an agent (Claude Code). The mixing is written in Python, and the theme is by Liminal Distance (Adrian North).

This file is the map. If you only remember one rule, it is this one:

> **Every piece of audio ever made is in `takes/<date>-<label>/`, with a `manifest.json` saying exactly how it was made. What the director chose is recorded in `casting/*-locked.json`.**

Audio files are not in git (they are too big). Manifests, code, scripts and direction are. So the repo can rebuild any take from its manifest, and a backup of `takes/` keeps the audio itself.

## Where to find the finished things

| I want... | Look in |
|---|---|
| The finished episode or play | `takes/leaderboard/`, the director's shelf of final files with readable names. It is not in git: copy it somewhere safe. |
| Which take is final, and why | `casting/*-locked.json`: one file per scene, plus `continuous-keeper.json` (the whole play), `ep1-locked.json` and `acks-locked.json`. Each one names its `takes/` folder and the director's words. |
| The script being performed | `script/Amphetamine_v5_audio.md` (current). `Amphetamine_v3.md` is the original and never changes. |
| How a scene is directed | `direction/` holds the cue lists (`scene2n-cues-v5.json` etc.), the transcript line lists and the tag map. |
| The theme music and how it is used | `music/` holds the composer's source file only. `specs/theme_music_spec.md` is the spec, and it lists the theme's `takes/` folders. |
| How it was all made, conversation by conversation | `sessions/`, the full transcripts of the working sessions. |

## Folders

| Folder | What it holds |
|---|---|
| `script/` | The play's texts, the acknowledgements and the episode credits. |
| `direction/` | Cue lists, voice briefs, direction scripts and transcript specs. Authoritative on performance. |
| `casting/` | Voice choices, take selections and the `*-locked.json` records of every final decision. Voice IDs live only in `casting/voices.local.json`, which is not in git. |
| `pipeline/` | The code: `generate.py` (Fish Audio), `scene2a.py` (scene mixer), `bed.py`, `intro_bed.py`, `stitch.py`, `stitch_doof.py`, `append_acks.py`, `episode.py`, `ep_transcript.py`, `ep_coda.py` and the sound makers (`sfx.py`, `birds.py`, `thunder.py`, `wind.py`, `traffic.py`). |
| `takes/` | Every run: `takes/<YYYY-MM-DD>-<label>/` with audio and a manifest. Names say what they are, for example `2026-12-10-v5-s2n-mix-n` (scene 2n, v5 script, mix n). |
| `music/` | The theme's source WAV (and `licence/` when the permission thread is exported). Nothing generated. |
| `specs/` | Specs handed in by the director, such as the theme music spec. |
| `sessions/` | Archived session transcripts, swept for secrets and voice IDs. |

## How the play is built (in order)

1. **Takes:** `generate.py` records lines from Fish Audio into `takes/<date>-<label>/`.
2. **Scenes:** each scene is mixed from a cue list (`direction/sceneXX-cues*.json`) by `scene2a.py`. The opening uses `bed.py` and `intro_bed.py`, and scene 1 uses `stitch.py`.
3. **The play:** `stitch.py` → `append.py` (2a) → `stitch_doof.py` (2b–2n, one continuous beat) → `append_acks.py`. The current whole play is named in `casting/continuous-keeper.json`.
4. **Episodes:** `episode.py` cuts and masters, `ep_transcript.py` writes the transcripts, and the theme, credits and coda are mixed in with ffmpeg (see the theme spec).
