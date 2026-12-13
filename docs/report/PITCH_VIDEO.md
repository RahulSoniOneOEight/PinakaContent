# 30-second pitch video

**Status:** separate flow on the v2.1 deck, updated 2026-12-13.
**Command:** `python tools/pipeline.py <run> pitch`
**Output:** two MP4s (Indian male and Indian female voice), one QC file.
**Source of truth:** the rendered deck and its `deck-data.json`.

## What it is

A 30-second video that sells the client's creative-benchmark pack. It shows the
deck's real slides with a voiceover, then ends on a fixed QR screen for booking a
call. The client's name is never spoken.

For the session-derived do/don't checklist, exact line templates and failure
modes, see [`PITCH_SCRIPT_RULES.md`](PITCH_SCRIPT_RULES.md).

The video is a **separate flow**, not a third workbook. It reads the same deck
that the `deck` stage produces. It does not re-analyse the ads or invent a second
set of numbers.

## Fixed vs per client

| Fixed | Changes per client |
|---|---|
| Logo intro (2.5 s) and temple bell | The slides: cover, glance, annotated ad, choices, fix/test, roadmap, annexes, offer |
| Opening: “Hi, Pinaka Studio here.” | Setup line (b1b) |
| Close: “That's Pinaka Studio, an AI plus human crew. Book your free call.” | Strength line (b2), gap line (b3) |
| QR end card (Calendly, Pinaka colours) | Pitch lines (b4, b5) from the deck |
| Timeline, voices, mix, thumbnail style | Parameter count, if a different codebook was used |

## Fixed opening

Every video uses the supplied reference
`tools/pitch_video/template/assets/pinaka-intro-2.5s.mp4`. The first **2.1 s**
is the actual logo build and handover; it fades to the client's own cover at
2.1 s. The reference's old cover is never used. The opening is identical on
every client video; only the cover that follows it changes.

Config (optional): `intro_video`, `intro_seconds` (default 2.1) and
`intro_fade` (default 0.3).

## Timeline

| Part | Line | Voice starts | Slot | On screen |
|---|---|---|---|---|
| Hook | bell | 0.44 | — | Logo builds |
| | b1a | 1.45 | 1.90 | Logo, wordmark, tagline |
| | b1b | 3.45 | 2.85 | Cover, slow push |
| Insight | b2 | 7.10 | 3.15 | At a glance |
| | b3 | 10.25 | 4.35 | Annotated ad; camera moves to the notes after the first sentence |
| Pitch | b4 | 14.40 | 5.85 | Choices → fix/test grid → roadmap |
| | b5 | 20.25 | 4.00 | Four annex flicks: scorecard, red flags, ad profile, rivals |
| Close | b6 | b5 end + 0.35 | must end by 29.0 | Offer, then the QR end card |
| | end | 30.0 | | Audio fades over the last 0.6 s |

The voice is fitted into the fixed timeline. `tts.py` speeds a line up only when
it overruns its slot, capped at 1.12×. `b6` is fitted into the remaining close
window so the fixed close is never shortened.

## Script

| Line | Text | Rule |
|---|---|---|
| b1a | Hi, Pinaka Studio here. | Fixed |
| b1b | We looked at your ads beside your rivals'. | Fixed setup |
| b2 | Your openings are stronger than theirs. | Derived: strongest stage |
| b3 | You lose people at the end: nowhere to buy, nothing to trust. | Derived: weakest stage + top two focal red flags |
| b4 | This analysis pack gives you decisions, what to fix, what to A-B test, and when. | Four comma phrases: decisions, fix, test, when |
| b5 | Backed by a sixty-nine-parameter analysis per creative. | Derived: codebook count, in words |
| b6 | That's Pinaka Studio, an AI plus human crew. Book your free call. | Fixed close |

### Placeholders

| Placeholder | Where it comes from | Foxtale |
|---|---|---|
| `<strength part>` (b2) | Strongest stage in `deck-data.json` | openings (Stop) |
| `<weak part>` (b3) | Weakest stage in `deck-data.json` | the end (Act) |
| `<gap>` (b3) | Top two focal red flags, in plain words | nowhere to buy, nothing to trust |
| `<N>` (b5) | Codebook size, in words | sixty-nine |

### Script rules

1. Meeting voice: plain, direct, “we” and “you”, contractions, one thought per
   slide. The written deck stays second-person; the spoken pitch uses the
   approved meeting voice. A client-approved conversational variant may rewrite
   b2–b5 as one colleague talking to another; keep one voice, the fixed opening
   and close, and the same line limits.
2. Audio may use second person: “you”, “your”, “your creative”, “your ad”.
   Never speak the client's name. Say “your ads” / “your rivals” when that is
   the natural phrase.
3. No filler before slide 4. Banned: “Good news first”, “But watch the end”,
   “Here's what stood out”, “Quick one”, “So”, “Clearly”, “Let's talk”.
4. The bell strikes at 0.44 s; nothing is spoken until 1.45 s.
5. One ask: “Book your free call.” The 30-minute length is on screen, not spoken.
6. 55–72 words. Per-line limits: b1b ≤ 9, b2 ≤ 8, b3 ≤ 13, b4 ≤ 15, b5 ≤ 8.
   b3 is fitted to its 13-word limit; long flag phrases fall back to short forms.
7. b4 is exactly four comma phrases, in order: decisions, fix, test, when.
   The default wording is “This analysis pack gives you decisions, what to fix,
   what to A-B test, and when.”
8. Every spoken claim is on screen at that moment; never invent a number. b5
   must say “`<count>`-parameter analysis per creative” or “on `<count>`
   parameters”, and the count must match the codebook size (e.g. “sixty-nine”,
   not “sixty-nine million”).
9. Say “creative”, not “ad”, in b5. Write numbers in words. Write “A-B test”.
10. Showing a client's ads and scores to anyone else needs the client's consent.

## Picture

The repo's deck is Slidev markdown rendered to PNG/PDF. The pitch flow therefore
uses the **finished slide PNGs**, not the supplied HTML-slide page. The intro,
bell, end card, timeline and mix follow the supplied template.

- Cover: slow push into the headline and numbers.
- Glance: push into the five cards, then pan to the so-what band.
- Annotated ad: push into the ad, then move to the annotated notes at the
  `C.pins` cue (the b3 split). The pins are already part of the deck slide; the
  flow does not invent new pins.
- Choices: whip in, slow push.
- Fix/test: cyan rings on the Fix card, then the Test card. The slide stays wide
  so the title is never cut.
- Roadmap: slow push.
- Annexes: four quick flicks.
- Offer: wide, slow push; the contact band stays visible.
- End card: Pinaka branding and the large Calendly QR.

## Different deck orders

The template addresses logical slots: cover, glance, ad, choices, grid,
roadmap, offer, scorecard, flags, profile, rivals. A deck with a different
order supplies a slide map. Blue Tokai's 14-slide pilot uses:

```json
{
  "cover": 1, "glance": 4, "ad": 3, "choices": 5, "grid": 6,
  "roadmap": 7, "offer": 8, "scorecard": 2, "flags": 9,
  "profile": 11, "rivals": 12
}
```

Page options handle different slide shapes:

- `adMode: "wide"` — a three-ad comparison instead of one annotated ad.
- `glanceMode: "wide"` — a full-width table instead of five cards.
- `gridRings: false` — a three-card test slide instead of a 2×2 grid.

Set them in `v21_config.json` under `pitch.slide_map` and
`pitch.page_options`, or pass `--slide-map` / `--page-options` JSON files.

## Audio

| Setting | Value |
|---|---|
| Voice engine | Kokoro (free, Apache-2.0), int8 ONNX |
| Male | `hm_omega:0.7 + hm_psi:0.3` |
| Female | `hf_alpha` |
| Speed | Natural; only sped up to fit a slot, capped at 1.12× |
| b4 | Voiced phrase by phrase, 0.15 s gaps; `b4_phrases.json` stores the starts |
| b3 | Voiced in two parts; `b3_parts.json` stores the split |
| b6 | Voiced in two parts; `b6_parts.json` stores the split |
| Bell | Synthesised temple bell, strike at 0.44 s, mixed at 0.55 |
| Loudness | Voice normalised to −16 LUFS, true peak −1.5 dB |
| Ending | 0.6 s fade-out |

## Files

```text
pitch/
  script.json                 # editable script
  script_meta.json            # deck fingerprint that the script was approved for
  timeline.json               # fixed starts and slots
  script_report.json          # derived placeholders + script QC
  video.html                  # the deterministic page
  slides/                     # the 11 deck slides used in the video
  assets/                     # bell, logo, QR, fonts, fixed intro
  audio/male_blend/           # b1a…b6.wav, lengths.json, cues.json
  audio/female/
  stills/                     # check frames
  picture-male_blend.mp4      # silent picture
  picture-female.mp4
  thumbnail-1920.jpg         # cover frame, also attached as MP4 cover art
  thumbnail-1280.jpg
  Pinaka Studio pitch 30s - Indian male voice.mp4
  Pinaka Studio pitch 30s - Indian female voice.mp4
  pitch_qc.json
  pitch_status.json            # running / planning / complete / issues / failed
  pitch_plan.json              # plan/no-film run, never delivery QC
  stale/                       # prior deliverables moved aside on a rerun
```

## Run it

```bash
# the deck must already exist
python tools/pipeline.py runs/<run> deck

# plan only: script + timeline + page, no voice
python tools/pitch_flow.py runs/<run> --plan-only

# both voices, full render and QC
python tools/pipeline.py runs/<run> pitch

# one voice
python tools/pitch_flow.py runs/<run> --voice female

# replace an existing pitch/script.json with a fresh derived script
python tools/pitch_flow.py runs/<run> --rederive
```

If `pitch/script.json` already exists, it is reused only when
`script_meta.json` records the current deck fingerprint (stages, rivals, flags,
focal IDs and parameter count). Edit the script and rerun; the edit is preserved.
If those deck facts change, the run stops and asks for
`--script path/to/approved.json` (human approval) or `--rederive` (replace with a
fresh derived script). A legacy script with no fingerprint is adopted only if it
is identical to the fresh derived script.

`--plan-only` and `--no-film` write planning artifacts but never replace the
delivery QC; they mark `pitch_status.json` as `planning`. A full rerun moves
prior MP4s and thumbnails to `pitch/stale/`, removes the old `pitch_qc.json`, and
writes `running` → `complete`/`issues`/`failed`. A preflight failure (missing
slide, malformed script, changed deck) also marks the project failed and moves
the prior delivery aside.

First use downloads the Kokoro model (about 120 MB) and installs `kokoro-onnx`
and `soundfile`. A full run takes about 3 minutes per voice.

## QC

`pitch_qc.json` records the deck fingerprint and, per voice:

- 30.000 s; H.264 1920 × 1080 at 30/1 fps; AAC 48 kHz stereo;
- a 1920 × 1080 MJPEG cover stream attached as `attached_pic`;
- 1920 × 1080 and 1280 × 720 thumbnails;
- every line inside its slot, b6 ending by 29.0 s;
- QR decoded from a frame extracted from the **final MP4** at 29.5 s, compared
  to the exact `https://calendly.com/rs-pinakaintelligence/30min` URL;
- no page errors;
- the script rules above, including b3's word budget and b5's codebook count.

The Foxtale run passes with 0 issues for both voices:

```text
male_blend  30.000 s  QR ok  issues []
female      30.000 s  QR ok  issues []
```

## Checks before sending

1. The script is 55–72 words and every line is within its limit.
2. There is no filler before slide 4.
3. “Pinaka Studio” is said exactly twice.
4. b4 has four comma phrases.
5. b5's number matches the codebook size.
6. The voice ends by 29.0 s.
7. The file is exactly 30.0 s.
8. The page logged no errors.
9. The QR scans from the final MP4 at 29.5 s.
10. The client has agreed to their ads being shown.

The voice is AI. This flow can check duration, levels, cues and the QR, but it
cannot judge how the voice sounds; listen once through before sending.
