---
name: pinaka-pitch-video
description: "Make the 30-second Pinaka Studio pitch video from a creative-benchmark deck: script, AI voiceover (free Indian or other voices), logo intro with temple bell, the deck's slides animated to the voice, mixed and rendered to MP4. Use when asked for the pitch video, a new voice or script version, or the video for a new client deck."
---

# 30-second pitch video: script, voice, picture, sound

The video sells the deck itself. It shows the deck's real slides, in the deck's order, while a voice says what the viewer gets from each one. Long holds on the slides that make people want it (cover, at a glance, the annotated ad), fast cuts on the rest, and the Pinaka Studio name at the start and the end.

> **Repo adapter:** in `ContentBenchmark`, use `tools/pitch_flow.py`. It drives
> this toolkit from the deck's rendered PNGs (`deck/out/slide-*.png`) and the
> fixed 30-second timeline. The `build_page.py` HTML-slide path below remains
> for decks that keep an HTML `project/` folder.

Everything runs here: Kokoro speaks the script (free, Apache-2.0, commercial use allowed), Chromium films an HTML page of the slides frame by frame, ffmpeg mixes and encodes. A full run takes about 3 minutes per voice.

## What you need

| Input | Where it comes from |
|---|---|
| The deck's slide files | The Slides artifact's `project/` folder: `deck.css` and `slides/<id>.html`. Read them with `read_file` (paths) and save under one folder, keeping `slides/`. The deck must be in the house format (slide ids `answer`, `glance`, `ad`, `choices`, `grid`, `roadmap`, `offer`, `a-scorecard`, `a-flags`, `rivals`, one `ad-…` profile), as made by the creative-deck skills |
| The slides' uploads | Every `/_blob/<id>` the slides use (ad frames, client logo, QR). Fetch each with `read_asset` and save as `<id>.<ext>` in one folder. Pinaka Studio logo uploads listed in `template/brand-blobs.json` are swapped for the high-resolution logos in `template/assets/` |
| The script | `template/script.json` holds the approved script; edit the words per project (rules below) |
| A voice | `hm_omega:0.7+hm_psi:0.3` with `--name male_blend` (Indian male, current default), `hf_alpha` (Indian female); also `hm_omega`, `hm_psi`, `hf_beta`, `am_michael` (US male) |

Tools: Python Playwright with Chromium, ffmpeg, numpy, scipy. `tts.py` installs `kokoro-onnx` and downloads its model (about 120 MB) from GitHub on first use.

## Run it

```bash
S=<this skill>/scripts
python $S/build_page.py proj --deck <deck folder> --uploads <uploads folder>   # video.html: intro + slides
python $S/tts.py   proj --voice hm_omega                                         # one WAV per line, fitted to its slot
python $S/cues.py  proj --voice hm_omega                                         # animation cues from the pauses in the voice
python $S/film.py  proj --voice hm_omega --stills 1,4.5,7.5,12.3,15,17.5,19.3,21,23.5,26,29   # look before the full render
python $S/film.py  proj --voice hm_omega                                         # 900 frames -> picture
python $S/mix.py   proj --voice hm_omega --out "Pinaka Studio pitch 30s - Indian male voice.mp4"
```

Repeat `tts`, `cues`, `film`, `mix` for each extra voice; `build_page` runs once. Fix anything a step prints under `MISSING`, `problems` or `warnings` before going on. Open the stills and look: pins beside the right ad elements, nothing cut off in the zooms, the end card's QR fully in frame. The QR points to https://calendly.com/rs-pinakaintelligence/30min; to change the link, regenerate `template/assets/qr-calendly.png` (Python `qrcode`, error correction Q) and check it decodes. Then deliver the MP4 and say plainly that the voice is AI and that you could not listen to it.

## The timeline (fixed; the voice fits into it)

| Time | Slide | On screen | Line | Words |
|---|---|---|---|---|
| 0–3.3 s | Logo intro → 1 Cover | Ice tile pops, two chevrons fly in, **temple bell** as the arrow lands (0.44 s), rings, "Pinaka Studio", "AI + Human crew", logo glides into the cover's brand bar, cover appears last | b1a "Hi, Pinaka Studio here." (starts 1.45 s: a full 1 s after the bell) | 4 |
| 3.3–6.3 s | 1 Cover | Slow push into the headline and numbers | b1b "We looked at your ads beside your rivals'." | 8 |
| 6.3–10.1 s | 2 At a glance | Five cards land one by one, zoom to the big numbers, settle on the so-what band | b2 "Your openings are stronger than theirs." | 6 |
| 10.1–14.7 s | 3 Annotated ad | Zoom into the ad, pins drop 1→5 after "at the end:", pan to the buy-step note, pull out | b3 "You lose people at the end: nowhere to buy, nothing to trust." | 12 |
| 14.7–~16.5 s | 4 Choices | Whips in, cards flash | b4 "In the pack: the big calls, | 6 |
| ~16.5–~19.2 s | 5 Do / fix / test / stop | Fix lights on "fix", Test on "test", the other two just before the cut | what to fix, what to A-B test, | 7 |
| ~19.2–20.2 s | 6 Roadmap | Bars draw in one sweep | and when." | 2 |
| 20.2–~24 s | Annexes | Scorecard, red flags, ad profile, rivals, about 0.9 s each | b5 "We checked every creative on sixty-nine parameters." | 7 |
| ~23.6–25.2 s | 7 Offer | The offer slide, wide, under "That's Pinaka Studio," | b6 "That's Pinaka Studio, | 3 |
| ~25.2–30 s | End card | Pinaka Studio logo and wordmark, "Book your free 30-min call", and a large Calendly QR (`assets/qr-calendly.png`) that pops in and holds about 5 s | an AI plus human crew. Book your free call." | 9 |

Line starts and slots live in `timeline.json`. `tts.py` speeds a line up (to at most 1.12×) only if it overruns its slot; `cues.py` reads the pauses between words so the slide animations land on the right word for any voice.

## Script rules (when you edit `script.json`)

1. Keep the seven line ids and their jobs. b1a names Pinaka Studio over the logo; b6 names it again and makes the one ask.
2. Shape: insight-led for the first half (what we saw: strength, then the gap on their own ad), then pitch mode (what they get). Opening greeting is fixed: "Hi, Pinaka Studio here." The client's name is never spoken.
2a. **Sound like a person in a meeting:** plain, direct, "we" and "you", contractions; say findings the way you would across the table ("You lose people at the end"). **No filler in the first 15 s.** Every line up to slide 4 carries a fact. Not allowed: "Good news first", "But watch the end", "Here's what stood out", "That part's working", "Quick one", "So", "Clearly", "Let's talk".
3. Close is fixed: "That's Pinaka Studio, an AI plus human crew. Book your free call." The 30-minute length is on screen, not spoken.
4. b4 has four phrases split by commas, in this order: slide 4 (the big calls), a fix phrase, a test phrase, a when/plan phrase. `tts.py` voices b4 phrase by phrase with a 0.15 s pause and records where each starts, so the slide 4 → 5 → 6 cuts and the Fix and Test boxes land exactly on their phrases. Write "A-B test", not "A/B", so the voice reads it.
5. b5 states the parameter count from the codebook the deck was scored with (Parameter Guide v2.1: sixty-nine). Numbers in words.
6. The screen shows numbers; the voice says what they mean. No framework names, no abbreviations except "AI".
7. About 69 words in total. If `tts.py` reports a problem, cut words; never shorten the opening or the close.
8. Product version (for any prospect): speak no client data. If the video shows a real client's ads and scores, confirm the client has agreed before it goes to anyone else.

## Changing the look or sound

- **Intro**: the logo animation lives in `template/page.html` (its first script; `KNOTS` sets the 2.5 s timing). Logo layers are `tile-ice.png`, `chev-back.png`, `chev-front.png`, cut from the 4096 px ice tile.
- **Slide motion**: `template/master.js` (`renderAll`). Camera moves are `cam(slide, scale, x, y)`; reveal timings read `window.CUES`.
- **Bell**: `template/assets/bell.wav`, a synthesised temple bell (single strike at 0.44 s, ring shortened 20%). To use a recorded bell, replace the file with a 2.5 s WAV that strikes at 0.44 s.
- **Your own voice**: record the seven lines as `b1a.wav` … `b6.wav` into `proj/audio/<name>/`, then run `cues.py`, `film.py`, `mix.py` with `--voice <name>`.
- **Icons**: the deck's `<x-icon>` names are drawn with Tabler stand-ins (`template/icons.js`), close to but not identical to the Slides type's own set.

## Files

| Path | Purpose |
|---|---|
| `scripts/build_page.py` | Deck files + uploads → `video.html` (rebuilds the cover for the logo hand-over) |
| `scripts/tts.py` | Script → one WAV per line, fitted to the timeline |
| `scripts/cues.py` | Pauses in the voice → `cues.json` (pins, boxes, roadmap, annexes, call button) |
| `scripts/film.py` | Films the page at 1920 × 1080, 30 fps; `--stills` for checking |
| `scripts/mix.py` | Voice + bell → loudness-levelled mix → final MP4 |
| `template/` | Page, motion script, icons, script, timeline, logos, fonts, bell |
| `example/` | Foxtale cues for both Indian voices |
