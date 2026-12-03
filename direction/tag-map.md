# Drama 3 tag map

Syntax per Fish docs, fetched 2026-11-30: free-form `[...]` at the head of the text; inline cues such as `[shaky breath]`; paired tags `<whisper> <emphasis> <soft> <fast> <slow> <stress> <forceful>`. No seed. Observed below = heard only as numbers (timing, level, pitch, ASR), not by ear.

| Direction | Sent as | Voice | Observed (4 takes each) |
|---|---|---|---|
| B1 whole line | verbatim in one leading `[...]` | ghost-ref-a | Text exact. One pause at the comma, about 0.42 to 0.46 s. |
| B4 whole line | verbatim in one leading `[...]` | ghost-ref-a | Text exact. Spoken in 2.9 to 3.2 s. Pause before the second clause, 0.44 to 0.52 s. |
| B5 "Audible breath before 'They say'" | verbatim in one leading `[...]` | ghost-ref-a | **Not produced.** Speech starts within 0.08 s in 4/4 takes. |
| B5 "Gaps a fraction too long" | verbatim in one leading `[...]` | ghost-ref-a | Sentence gaps 0.52 to 1.04 s. Within-sentence gaps at most 0.24 s. |
| B5 "low, quiet floor" of the arc | verbatim in one leading `[...]` | ghost-ref-a | Not shown by level: takes come out peak-normalised near -0.4 dBFS in all beats. |
| B5 audible breath | `[shaky breath]` after the direction, before "They say" | ghost-ref-a | **Not produced.** Speech still starts by 0.08 s in 4/4 (baseline the same). |
| B5 halting | `<slow>` round the whole text | ghost-ref-a | Speech span 10.1 to 11.6 s (baseline 10.1 to 10.4). Pause before "and you can be trapped" 0.38 to 0.54 s in 3/4 (baseline at most 0.24 s). |
| B4 weight on "smart" | `<emphasis>smart</emphasis>` | ghost-ref-a | "Dead" still louder in 4/4, by 3.4 to 7.5 dB (baseline 4.4 to 7.2). Two takes land below the baseline range; weak evidence. |

Breath and slow were sent together, so their effects on B5 are not separable.
Not yet tried: breath placed mid-line, `<soft>`, `<stress>`, splitting B5 into sentences.
Tagged text lives in `tagged-units.json`; `generate.py --tags` refuses any tagging that changes the script's words.

Breath-only units (`generate.py --cue`, ghost-ref-a, text is nothing but the cue):

| Cue | Result |
|---|---|
| `[shaky breath]` | Panting or repeated breaths, 1 to 3 s. Not usable as one breath. |
| `[a slow, close, audible intake of breath before speaking]` | Single breath in 3/4, but the ASR calls it a sigh. |
| `[inhales]` | 3/4 read as inhale or deep breath, 0.8 to 0.9 s. |
| `[quick quiet inhale through the nose]` | 2/4 read as inhale, 1 deep breath, 1 sigh. |

In-line breath between words (`[long pause] [audible breath in] [long pause]`): mostly near-silence.
The B5 breath is joined by `pipeline/breath_join.py`, dry, no gain.
B2: all 4 takes read 1,748,000 as "one million seven hundred forty-eight thousand" (ASR), without "and". `normalize: true` was sent; not yet tried off.

| B3 whole line | verbatim | ghost-ref-a | Text exact; pitch centre 125 to 163 Hz (reference 104), the highest of the beats. |
| B7 whole line | verbatim | ghost-ref-a | Text exact. t02 pauses 0.80/0.94/1.22 s; the others run "A room, in London" 0.2 s and "1998" 0.9 s. |

## Ghost, scene 1 (ruminating), 2026-11-30

| Want | Sent as | Result (4 takes each) |
|---|---|---|
| slower, weary | direction words alone | Little change in pace or pitch on the long lines. |
| slower, weary | `<slow>` round the line plus `[pause]`, `[short pause]`, `[long pause]` at thought breaks | "All that we are" 6.8 to 7.3 s, was 4.9 to 5.3. "The world is" 3.2 to 3.9 s, was 2.1 to 2.4. Words intact in all. |
| stress on "What's" | `<emphasis>What’s</emphasis> not?` | Not measurable here; needs the director's ear. |
| quoting | direction "quoting", "reading off" | Reads as reciting. Avoid; use "thinking aloud". |

| Want | Sent as | Result |
|---|---|---|
| "What's not?", weight on "What's" only | `<emphasis>`, `<stress>` on the first word; `<soft>` on the second | Unreliable on a two-word line: level difference (What's minus not) ranged from -3.8 to +2.6 dB over 12 takes. `<slow>` round the line lengthens "not" into a second stress. Pick by ear; cut or ride in assembly if needed. |

| Want | Sent as | Result |
|---|---|---|
| "What's not?" as one word, weight on "What's" | `--cue` with the spelling `Whatsnot?` after a low/flat/one-word direction | Works. ASR hears "What's not?" in 6 of 6. First vowel leads by 2.7 to 10.7 dB (tags and direction: -1.1 to 7.2). `Whatsnut`, `WHATSnit`, `Whatsn't` change the word. This replaces the earlier dB figures above, which came from coarse ASR timestamps. |

| Want | Sent as | Result (measured) |
|---|---|---|
| intimate close whisper, not loud close | `<whisper>...</whisper>` plus "an intimate whisper, mouth to the ear..." | Works. Frames voiced: mostly 0 to 20 percent ("world is" 15 to 43), was about 50 to 75 percent. Takes come back quiet (p95 -19 to -33 dB), not peak-normalised; level them in assembly (`--ghost-level`). Lines run about 20 to 40 percent longer. |
| almost a whisper | direction words only | Barely moves voicing on the long lines (50 to 75 percent). |

| Want | Sent as | Result (measured) |
|---|---|---|
| halfway between half-voiced and whisper | `<soft>` + "low breathy murmur, half voice and half breath" | Partial: voicing 40 to 60 percent, a little under direction alone; short lines go further. |
| same | `<whisper>` + "voiced murmur, not a full whisper" | Mostly a full whisper (0 to 20 percent). "World is" (22 to 50) and one take of "It seemed" (47) landed between. The middle is picked take by take. |

| Want | Sent as | Result (measured) |
|---|---|---|
| "Who are *you*?" (Woman) | `Who are <emphasis>you</emphasis>?` | "you" rises above "are" in pitch in 5 of 6 (t05 does not), louder in 4 of 6 (t05 no, t01 level). Best of the three. `Who're YOU?` loses "are" in 2 of 6; capitals plus a direction is heard as angry in 2 of 6. |

| Want | Sent as | Result |
|---|---|---|
| "Who're you?" thrown away | `[low, quiet, flat, tired, casual, mildly curious, quick, level pitch] Who're you?`, no tags | Phrase 0.45 to 0.52 s; pitch falls in 6 of 8 takes (t06, t08 spike at the end). The `<emphasis>` versions above were rejected by the director as far too emphatic. |
| "Thanks." downbeat (Ghost) | `<soft>Thanks...</soft>` + "beaten, empty, sad, the pitch sinking" | Starts at 76 to 102 Hz in 7 of 8, was 125. |

| Want | Sent as | Result (measured) |
|---|---|---|
| "guv", not "goov" (Man) | spelled `guvv` in a directed cue | Vowel F1 611 to 726 Hz in 8 of 8 (preview "goov": 483). Plain `Guv`: 375 to 655 over 4. |

## The Man: multi-speaker exchanges, 2026-12-01

| Want | Sent as | Result |
|---|---|---|
| spoken dialogue, not narration | a whole exchange in one request, `reference_id` array and `<|speaker:n|>` turns, a short direction per turn (`pipeline/dialogue.py`, `direction/man-dialogue-a.json`) | Words correct in 20 of 20 takes, bar ASR variants "gov" and "in it" (both T3). Director on T4's entrance: "just how i imagine him". Voice and directions changed along with the method, so the gain is not attributed to one of them. |

Voice design: the API rejects `reference_text` over 150 characters, though the docs say 300 (2026-12-01).

**Multi-speaker swaps speakers (2026-12-01).** After a shouted turn by the Man, the next Woman line came out in the Man's voice. "Look, he's hurt": 6 of 6 T4 takes. "There's no need to shout. We're just here": 4 of 4 of the eased takes, 0 of 2 of the originals. "So why are you here": 0 of 6. Words were right every time, so ASR does not catch it. Check every exchange take with `who.py` then `who_voice.py` (measured by voice model, heard by the director). Repair: `splice_exchange.py`, her lines generated single-voice, his kept sample for sample.

## Ghost, scene 2a (the window), 2026-12-02

| Want | Sent as | Result (voiced fraction, same measure as the approved scene-1 takes: 0.14 to 0.68) |
|---|---|---|
| scene-1 breathiness on new lines | soft recipe (`scene1-o`) + mood words | 0.63 to 0.89 on the long lines: too voiced. |
| same | soft recipe verbatim | 0.51 to 0.88: no better. The mood words were not the cause. |
| same | voiced-whisper recipe (`scene1-p`) verbatim | 0.05 to 0.65, mostly 0.3 to 0.55. Use this for his longer lines; the soft recipe is fine for "Distant traffic." (0.36 to 0.48). |
| a short laugh | `--cue "[soft, short, rueful laugh]"` | 0.19 to 0.42 s, a breathy huff; ASR writes it in Chinese or Japanese. |

Exchange X (Hopkins and the flirt): her lines swapped into his voice in 3 of 4 takes; t01 clean.

## Scenes 2b-2d: Ghost single-voice lines and three-voice exchanges (2026-12-02/03)

| Asked | Sent | Observed |
|---|---|---|
| Ghost yes/no question, whisper or soft recipe | S2-06 or scene1-o recipe, `<whisper>`/`<soft>` | Comes back as a statement in most takes ("Club promoters?" 12 of 12 flat). Adding "a real question, rising at the end" helps only partly. Filter by measured end rise (pipeline/rise.py, 2 to 12 st) and by the transcriber hearing "?". |
| Ghost whisper with a line note | S2-06 recipe + "lost, genuinely asking" / "puzzled" / "querulous" | Tips into full whisper: bright (tilt +1 to +6 dB against -7), barely voiced. The exact S2-06 recipe with no notes keeps the voiced whisper better; "querulous" alone was the least harmful note. Short questions ("Why am I here?") go full whisper even with no notes: take those from the soft recipe. |
| Ghost quotations in his poetic (soliloquy) register | B-unit style direction, no tags | Clean, but the director rejected it in this scene: his whisper throughout. |
| Man in an exchange with the Ghost voice as context | three voices, Man "mock thoughtful, playing the philosopher" | 3 of 5 Man turns scored nearer the Ghost model than the Man's. The director heard it: "he almost sounds like the ghost". Leaving the Ghost out of the request (Man+Woman only) and directing "cocky, ironic" put every Man turn clearly back as himself. Check Man turns against the Ghost model whenever the Ghost is in the request. |
| Speaker check alignment | who_voice.py | Aligns script and ASR words by matching, not counting: the ASR splits words ("anteroom" -> "anti room"), and counting shifted every later turn. |

| Long drawn vowel ("straaange") | spelled long, `<slow>`, or "[...long wailing vowel of a cartoon ghost...] strrraaaa... aaaange" | Spelled long or `<slow>`: 1.0 to 1.7 s, no longer than plain. The ellipsis form held 3.5 to 3.7 s in 2 of 6 takes, but with a 0.5 to 0.7 s silence in the middle (heard as split). Fix in editing: pipeline/join_cut.py. |
| A sound, not the word ("Humph") | "[a small sceptical sound through the nose ... no words]" (cue only) vs "[a short sceptical grunt through the nose, mouth closed] Hmph." | Cue only: sighs and "hmm"s. With the text "Hmph.": a real 0.1 s nasal scoff in 8 of 8 (ASR: "Hmph" or Chinese 哼). |


## Scene 2f lessons (2026-12-03)

- A beat inside a line ("So Sherlock... why's he not a ghost?"): record it whole with an ellipsis, then split the take in its gap and add the beat in the cue (two segments of one file). Give both halves one gain: each segment is levelled against the turn it replaces, so offset the first by the halves' level difference (here -1.19 dB).
- The transcriber hears 'why's' as 'why is' in 15 of 16 takes; pick the take it hears as written.
- Stage business ('pours another Jack Daniel's') is better as a held beat than a synthesised sound: the director found the pour incongruous.
- A line added to a turn: re-record the whole turn single-voice in the same direction and pick by nearness (pitch, tilt, voicing) to the exchange turn it replaces.
- Contractions with 'd: 'ghost'd', 'ghostud', 'ghost-de' all come back 'ghost would' (12 takes). The director's spelling 'ghosted' gives the contraction (4 of 6; the mix is heard as "ghost'd"). Spell an 'd contraction as -ed.
