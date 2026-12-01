# Amphetamine — casting specification v2

Cast so far: the Ghost (cloned from the author's voice; spec in the voice brief and direction script) and the Woman (designed voice, passed both audition lines). This document's open role is the Man.

The design rule stands for all three voices: each is a different relationship to class, instantly separable in audio alone. The Ghost erased his origin; the Man wears his; the Woman plays hers, in both directions, at will.

Top rule: **a living voice**. Nothing in any timbre confirms death or asserts the supernatural.

---

## The Woman — CAST

Status: cast. Voice ID and design prompt live in casting/. The spec below stands as the record and as direction reference for her scenes.

- Script spec: "a cultured English voice, mixed with the inflections of the street." This is a dial, not an accent. The dial is the character.
- Base: cultured London — modern RP worn casually. Money and education underneath. Not plummy; the Ghost owns plummy.
- Downward play: Estuary/street inflections when flirting, joking, running the room. Borrowed deliberately — the accent is in costume, like the outfit ("I'm not really a whore, just dressed as one").
- Upward snap: cut-glass precision when sharp, prim, or correcting. Script-marked: "(Primly.)", "Shut up, you know nothing at all," "It's not a hood, dear, it's a manor."
- Age: late twenties to thirties. Young enough for the room, old enough to be the money.
- Energy: quick, wry, forceful. Laughs often, not always kindly. One seductive beat, one frightened beat, one serious beat.
- Touchstone (qualities, not imitation target): Rachel Weisz in The Favourite — the money, forceful and sharp, love under the cruelty; her natural cultured North London instrument is the base register. The street end of the dial is deliberately absent from the touchstone: the Woman's street is borrowed, never owned.
- Audition lines:
  1. "It's not a hood, dear, it's a manor. We're in Brixton, not Brooklyn." — the whole dial in one line: prim "dear," street vocabulary, cut-glass correction.
  2. The space-cadet speech ("He blasts his way into the spiritual world… How can we have enlightenment without suffering?") — the playing stops; someone serious is audible underneath.
- Fail conditions: a voice fixed at any single point on her range (all-posh or all-street is a miscast); mockney caricature; sharpness without warmth.

## The Man — OPEN

Status: uncast. First attempts failed — output read as narration, not spoken dialogue. Diagnosis: his register (shouted, fast, fragmentary, conversational) is the furthest of the three from TTS training data. Apply the generation rules below before judging any candidate voice.

Generation rules for this role:
- Never generate his fragments in isolation ("Sorted!", "What's this?", "Innit?"). Always generate with the surrounding exchange as context, or generate the passage in multi-speaker drama mode and cut his lines out.
- Confirm the pipeline is using Drama 3's dialogue/drama mode and delivery tags for his lines, not plain TTS.
- If designed voices still fail after the context fix, escalate to a cloned reference containing genuine conversational energy — energy is a prosody the model must have heard.

- Touchstone (qualities, not imitation target): Ray Winstone in Sexy Beast — gravel and warmth, menace held in reserve, the poetry arriving in the same voice; a lover, not a fighter. The Man is that voice twenty years younger, on pills, with a philosophy habit.
- Script spec: South London, shouting hoarse, "a voice made of vodka and cigarettes." Fixed accent — he wears his origin, no dial.
- Energy: highest of the three. Fast, grinning, profane, physical — he dances while he talks. The Ghost never projects; the Man rarely does anything else.
- The defining test: the recitations. He delivers Nietzsche, Hopkins and Blake "beautifully" — and it must be the same voice. The register shifts; the man does not. If the recitation sounds like a second speaker, the take fails. The shift is the character: the magpie who half-understands and is moved anyway. "This shit matters to me" is sincere.
- Quiet beats exist and matter: "Nietzsche's fucking dead. You better fucking believe it." (grim, low); "I recommend panic." (dry, flat); "We don't exist." (the last line of the play — quiet, final, no drama; he switches off the light with it).
- Audition lines:
  1. The Nietzsche recitation ("The story I have to tell is the history of the next two centuries…") entered from geezer register — the shift inside one voice.
  2. "We don't exist." — flat, quiet, closes the play.
- Fail conditions: recitation breaks into a different speaker; geezer becomes caricature cockney; the quiet beats played loud.

---

## Separability gate

Generate one exchange of alternating lines (the "Occam's razor" passage) with all three cast voices. A blind listener must identify every speaker without names. If any two are confusable, recast the newer one.

## Mix geometry

- Ghost: close, dry, no room.
- Man and Woman: normal distance, in the room acoustic.
- Music bed: distant, wet, below street level. B6 and the doof-doof beats ride it.
