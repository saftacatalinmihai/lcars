# Automatic voice language — design

Status: built on eng/laforge-c34, off by default (see "Measured"). The
captain's order of 2026-11-07. Hearing only: no schema change, nothing writes
an entry, and no audio goes anywhere it did not go before.

## What Automatic sends

Automatic is a per-device setting in `lcars.voice` (`auto`, `hints`), offered
when the engine is Deepgram. Under it `dgUrl`, `pttUrl` and the conversation's
socket open with `model=nova-3&language=multi`, plus one `language_hint` each
for English, the device's language and any ticked in the voice panel.
Deepgram's documented 55 languages are `DG_MULTI`, by base code. Hints only bias
detection, and a hint outside the list has the socket refused with a 400, so
`dgHints` filters every one through that table. Hints are fixed for a socket's
life, so a tick replaces the microphone's socket; a press or a conversation
takes the setting with its next socket.

With the engine set to browser `vAuto()` is false, so hold to talk and the
conversation, which use Deepgram anyway, stay on their fixed language.

`POST /transcribe` asks with `language=multi` and no hints (the server knows no
device); pre-recorded takes multi as streaming does, so `detect_language` is not
needed. Its answer gains `language`: `languages[0]`, else the first word's, else
null.

## What is heard

`pttHeardLang` reads a final's `languages[0]`, else the words' most common
`language`, else nothing, and nothing leaves the last mark. `vx.heardLang` is
the mark on the read-out; `vx.typedLang` is the language of the last words
typed. An entry's browser voice takes `typedLang`, because the order that reads
it ("computer, read aloud") is itself English and would otherwise always win.
The page's own sentences stay in the microphone's locale. `POST /say` is
unchanged.

**The label lags.** On a live socket, English then Spanish came back with the
Spanish words right and `languages: ["en"]`, words labelled `en` too; Spanish
on a fresh socket was `es`. So the mark and the reading voice can be wrong just
after a change of language, while the text is right.

## What the browser engine cannot do

It has no detection and needs a locale before the first word. The picker stays
as it was, with one line saying Automatic needs Deepgram (Config), and
"detect my language" is refused with the same words.

## Measured

2026-11-07, real Deepgram, 16 kHz PCM paced in real time. **Synthetic speech**:
two Aura-2 English voices (thalia, arcas), not a person. 14 orders, each as one
line and with 600 ms after "computer": 28 clips per row and form.

| Socket | Orders exact | With the pause | Splits per order | End of speech to final (p50) |
| --- | --- | --- | --- | --- |
| nova-3 en, endpointing 300 | 27/28 | 26/28 | 1.04 | 624 ms |
| multi en+ro, endpointing 300 | 25/28 | 24/28 | 1.04 | 643 ms |
| multi en+ro, endpointing 100 | 24/28 | 23/28 | 1.43 | 444 ms |

So 53/56 against 49/56 and 47/56. Thalia held (28/28 against 27/28); arcas fell
from 25 to 22, and one miss lost the wake word ("birugutan is it"). That is a
small sample, but it points the wrong way, and the order says to keep Automatic
off in that case: `VOICE_AUTO_DEFAULT` is false. Setting it true makes Automatic
the default for a device that never picked, read as one whose kept `lang` is
what it would start on anyway (`vSave` has always written `lang`, so a kept one
proves no pick). That reading would move a device that deliberately picked its
own default.

Not measured: Romanian speech (no Romanian voice was to hand) and the captain's
own voice.

## The default, the captain's to set

Automatic stays off by default until the captain has tried it (his word,
2026-11-08). What to try, with the Deepgram engine on, Automatic picked in the
voice panel ("computer, detect my language") and Romanian ticked:

1. A few orders in English, straight and with a pause after "computer":
   "computer, new entry", "computer, start dictation", "computer, pause
   dictation", "computer, open tasks". Each should run as said, once.
2. Dictation in Romanian, diacritics included ("și apoi am mers la piață"):
   the words written as said, the read-out's mark showing RO.
3. Mixed: a Romanian sentence, then "computer, pause dictation" in English
   in the same breath. The order should run and the Romanian be typed.
4. Hold to talk in a chat, in each language.

If the orders hold up as well as on a fixed English, Automatic can be the
default. The switch is one line, `const VOICE_AUTO_DEFAULT = false;` in
`lcars-ui/index.html` (in `vcfg`'s block), set to `true`: one commit with a
`minor` fragment. It reaches only devices that never picked (see Measured: a
device that picked its own default on purpose moves too), and a pick on any
device, Automatic or a language, is kept as `auto` and wins over it.

The real socket was checked on 2026-11-08 (`test/ptt.py --real`): a press on
nova-3 en and one on nova-3 multi with the en and ro hints both opened and
closed cleanly (1000), a few seconds of audio, under a cent.

## Endpointing

300 stays under multi, against Deepgram's 100 for code-switching. `dgFlush`
dispatches on `speech_final`, and at 100 an order split 1.43 times against 1.04,
sending part of it alone, to save about 200 ms. The conversation keeps its 500.

## Price

Secondary sources, not Deepgram's own page, and they disagree on the base rate:
streaming nova-3 at $0.0077 a minute against $0.0092 for multilingual, or
$0.0048 against $0.0058. Either way multi is about 20% dearer, English included.
Check deepgram.com/pricing.
