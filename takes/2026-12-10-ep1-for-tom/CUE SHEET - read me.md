# Amphetamine, Episode 1: the files for mastering

Thanks for mastering this, Tom. All the files are 44.1 kHz WAV, the native rate of the voices (Fish Audio renders at 44.1 kHz), so nothing has been resampled, they start at 0:00 together, and they are 5:25.635 long. They line up sample for sample.

The file to mix with is **`Amphetamine ep1 - FOR MIXING - no theme (unmastered).wav`**. Everything in the `reference - contains Adrian's theme` folder has the theme in it on purpose. Those files are guides only, not for release.

| File | What it is |
|---|---|
| `Amphetamine ep1 - FOR MIXING - no theme (unmastered).wav` | The whole episode with none of Adrian's music: voices, the night ambience (wind and traffic), the house music from the club below, sound effects and the credits. 24-bit, truly unmastered: no limiting, compression or loudness processing anywhere in the chain after the scene mixes. It has one static 3 dB trim for headroom, so it peaks at about −3.3 dBFS. |
| `reference - contains Adrian's theme/Amphetamine ep1 - theme guide (placement only).wav` | Adrian's theme exactly where, and at the level, it sits in the current mix. It is cut from a SoundCloud download of "Gas Stop, Prom Night", so it is a guide only: replace it with Adrian's master. It has the same 3 dB trim, so the two WAVs added together give the current balance, before the final mastering. |
| `reference - contains Adrian's theme/Amphetamine ep1 - current mix (reference).mp3` | The current finished episode: −16 LUFS, −2 dBTP. |
| `Amphetamine ep1 - transcript.txt` | Who says what, and when. |

## Where the theme goes

The "source" times below are timestamps in the SoundCloud file. Adrian's master may start at a slightly different point, so line it up by ear against the guide.

### 1. The theme's statement (1:16.4 to 1:45.7)

- **1:15.4:** the Ghost finishes "…I'm smart." The trivia before this is dry, with no music under it.
- **1:16.4:** after 1 s of silence, the theme enters at source 0:02.0. It rises over 1.5 s and plays alone. Its loudest moments sit about 6 dB under the loudest dialogue (in the guide that is +3.1 dB on the SoundCloud file).
- **1:35.7 to 1:45.7:** a slow 10 s fade (quarter-sine) over its last phrases. It ends at source 0:31.3, a natural breath in the music, just before the build at 0:33, which is never heard.
- **1:45.7 to 1:46.7:** a breath of air, wind only.
- **1:46.7:** the club's house music fades in from below. It is part of the drama, not Adrian's music, and it is in the episode file.
- **1:52.6:** "They say at dawn…". There must be no theme here.

### 2. The curtain (4:39.0 to the end)

- **4:29.7 to 4:31.0:** the Woman: "Do you feel it too?" Let the word "too" and its tail ring out fully. It should sound seductive, not like a question, so nothing may cut or fade into it.
- **4:33.0:** the house beat swells back from below and falls away. It is in the episode file.
- **4:39.0:** the theme's ending enters (source 4:40.0 to the end of the track) on a soft 4.5 s S-curve fade-in.
- **4:42.0 to 4:43.0:** the theme dips 8 dB.
- **4:42.5 to 5:05.2:** the credits, spoken by the Woman, over the dipped theme.
- **5:05.5 to 5:07.5:** after "Written in Python." the theme comes back up by 8 dB and plays to its composed end.
- **5:25.6:** the episode ends where the track ends. Nothing follows it: don't fade or gate the theme's tail.

## Targets for the finished episode (from the spec)

- −16 LUFS integrated, true peak no higher than −1.0 dBTP, 44.1 kHz.
- The last second should be at or below −60 dBFS, which is the track's own natural ending.
- Deliver a WAV, plus an MP3 at 192 kbps or better, for Spotify and Transistor.
