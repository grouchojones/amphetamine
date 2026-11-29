# Amphetamine — Ghost soliloquy — direction script v1

Source: voice brief v2 (forensic analysis). Target: Fish Audio Drama 3 via API.
The brief is ground truth. This script is its projection onto the generation pipeline.

## Generation plan

- One generation unit per beat, B1–B7. Never generate the soliloquy as one block.
- Inter-beat silence is cut in assembly, not generated. Models rush silence; the edit controls time exactly.
- Each unit: id, text, direction, take count. Default 8 takes per unit for the audition; 4 in production.
- Direction lines below are model-agnostic. Map them to Drama 3's actual tag vocabulary during the audition and record the mapping in the repo.
- Every run writes takes plus the exact prompt to a dated directory.

## Units

### B1
Text: There's safety in numbers, so let's have some numbers.
Direction: soft baritone, dry, a private smile audible. Brisk but measured. Light downward landing on the second "numbers."

### B2
Text: Pope Benedict IX was eleven years old on his ascension to the throne of St Peter. At Nishapur, in 1221, Genghis Khan killed 1,748,000 people in a single hour. The orgasm of a pig lasts thirty minutes.
Direction: even recitation, relished. Three facts as three courses, micro-pause between each. Savour the precision of "1,748,000." "Thirty minutes" laid down like a card. No irony — he rates this material.

### B3
Text: Thirty minutes. Can you believe it?
Direction: bright, quick, conspiratorial, direct to the listener. The repetition delighted. The question genuine — he wants an answer he won't get.

### B4
Text: Oh yes, I may be dead, but I'm smart.
Direction: slow, low, quiet. Complete, sincere, enjoyed conviction. "Dead" thrown away; "smart" carries the weight and is believed. Proud, one degree above the material. He does not know it's funny.

### B5
Text: They say at dawn you can move between the worlds. The clubs close. Morning rides through on his pale horse. Linger too long and you can be trapped.
Direction: halting, low, narrow. Audible breath before "They say." Gaps a fraction too long. Every word perfectly formed — the effort lives in breath and timing only. No self-pity.

### B6
Text: In London, before dawn, you can always hear the sound of distant house music.
Direction: slow, legato, warm. The smile audible. Tender, entirely undefended. "Distant" given its double weight.

### B7
Text: A room, in London. 1998. Enter a girl from stage left.
Direction: three flat declaratives, evenly spaced, telegraphic. Low, settled, liturgical calm. The last sentence a quiet command — not announced, effected.

## Casting and audition

- Voice spec (brief §7): 30s, soft baritone, dry, dark-warm. Accent: mid-Atlantic, light and modern — the placement without the period. Not RP, not General American, not 1940s announcer. Composed, constructed, seamless. Precision consonants, slight breathiness, minimal fry. Narrow dynamics; he never projects.
- Rationale: mid-Atlantic is a constructed accent belonging to no place — the brief's "built, not inherited" voice made literal — and a stable model attractor, unlike a bespoke "unplaceable" ask.
- Audition order: accent first, register second. Test placement with B2; test period drift with B6 — pastiche shows first in tenderness. Fail any take that goes full-period announcer or regional.
- Primary audition line: B4.
- Secondary audition line: B5.
- If using a reference recording for voice design: it must span B3, B5 and B7 at minimum, or the model flattens him to one register.

## Pass/fail

- B4 fails if knowing, smug, winking, cracked, or spooky. Passes only as sincere pride.
- B5 fails if any word breaks. The struggle must live in breath and gaps; diction stays perfect.
- Any take that projects fails. Peak energy is B3; floor is B5.
- Any take whose timbre asserts death fails: no hollow tone, no sepulchral colour. He sounds more present than the living.
- Accent drift to RP or General American fails.

## Mix

- Generate dry. No reverb, no processing on the Ghost stem. Close, intimate, at the listener's ear.
- Music bed distant and wet. The proximity contrast is the staging: the soliloquy bypasses the room; the living characters sit in it.
- B6 is cut to ride the music swell in assembly.
- If generated tempo runs fast, time-stretch no more than 10% in post; beyond that, re-cut pauses instead.

## Known risks

- Accent risks, in order: period drift (full 1940s mid-Atlantic — codes him dead, forbidden by the undecidability rule) and placement drift (collapse to RP or General American). Audition screens for both before register work begins.
- Sustained slow tempo: models drift back to conversational pace. Per-beat generation plus assembly-controlled silence is the countermeasure.
- Register flattening across beats: expect the model to collapse five registers to two. Countermeasure is per-beat direction; escalation is the multi-register reference sample.
