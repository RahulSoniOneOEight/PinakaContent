# Pitch script playbook — rules from the 2026-12-13 runs

**Applies to:** every Pinaka Studio 30-second client pitch.
**Voice:** one voice, one colleague talking to another. No two-person dialogue.
**Source of facts:** the client deck and its `deck-data.json`. Nothing else.

The approved shape is the fixed template: b1a + b1b, b2/b3 (insight), b4/b5
(pitch), b6 (close). Only b2–b5 change per client.

## 1. Voice and naming

| Do | Don't |
|---|---|
| Use second person: “you”, “your”, “your creative”, “your ad”, “your rivals”. | Don't speak the client's name. It may appear on the slides, never in the audio. |
| Write like one colleague explaining the finding to another. | Don't write a two-person dialogue or alternate voices. |
| Use contractions and one thought per line. | Don't use announcer copy, slogans-in-a-row, or filler. |
| Keep the fixed opening and close exactly. | Don't “improve” b1a or b6. |

Fixed lines:

- b1a: “Hi, Pinaka Studio here.”
- b1b: “We looked at your ad beside your rivals'.” — singular for a one-ad pilot; “ads” for multiple focal ads.
- b6: “That's Pinaka Studio, an AI plus human crew. Book your free call.”

## 2. Line contract

| Line | Job | Limit | Approved shape |
|---|---|---:|---|
| b1a | Name Pinaka Studio | fixed | “Hi, Pinaka Studio here.” |
| b1b | Set up the comparison | ≤ 9 | “We looked at your ad beside your rivals'.” |
| b2 | One real strength | ≤ 8 | “Your ask is actually stronger than theirs.” |
| b3 | The gap, in two sentences | ≤ 13 | Blue Tokai example: “Your offer code leads. The coffee promise is behind.” Use the client's actual gap. |
| b4 | What the pack gives | ≤ 15 | “This analysis pack gives you decisions, what to fix, what to A-B test, and when.” |
| b5 | Evidence line | ≤ 8 | “Backed by a fifty-four-parameter analysis per creative.” |
| b6 | Fixed close and ask | fixed | “That's Pinaka Studio, an AI plus human crew. Book your free call.” |

Total: **55–72 words**. “Pinaka Studio” appears exactly twice, in b1a and b6.

### b2

- Use one strength that the deck actually shows.
- “Actually” is allowed when it sounds conversational and the strength is true.
- Do not turn a gap into a strength.
- Do not use a generic “quality” claim the deck does not support.

### b3

- Write **two complete sentences**.
- Use the client's actual offer or gap. For a discount code, say **“offer code”**,
  not just “code”.
- Name the contrast explicitly. Blue Tokai example: “Your offer code leads. The
  coffee promise is behind.” For another client, name their actual promise.
- Split the sentence at the full stop; the voice uses a 0.35 s gap.
- Do not use “You lose people at the promise” unless the deck explicitly says
  people drop off there. That is an inference; the GPT review rejected it.
- Do not use a colon-only construction.
- Keep it ≤ 13 words.

### b4

- Start with **“This analysis pack gives you decisions …”** or a close variant.
- Exactly **four comma phrases**:
  1. decisions / the big calls
  2. what to fix
  3. what to A-B test
  4. and when / timing
- End on a complete item. Do not end on a bare “when.”
- Do not write “The pack has …”.
- Do not write “what are the big calls” — it pushes the line to 20 words and reads
  like a question inside a statement.
- Do not force “what to fix, what to A-B test, and when” plus “In this analysis
  pack you get” and “big calls”; that combination is 17 words.

### b5

- Use the evidence-led form:
  **“Backed by a <count>-parameter analysis per creative.”**
- Keep the exact count in words: “fifty-four”, “sixty-nine”.
- Use “creative”, never “ad”.
- Prefer the 7-word form. The 8-word “on <count> parameters per creative” is
  allowed but needs more b6 room; it can push the close to the speed cap.
- Do not say “We checked every creative …”; the user prefers the “backed by
  analysis” framing.
- Do not invent a count, a proof claim, or a sample size.

## 3. Facts and claims

| Do | Don't |
|---|---|
| Use only facts from the deck: stages, flags, counts, offer, CTA, product promise. | Don't add “people drop off”, “loses sales”, or any causal claim the deck does not state. |
| Keep every spoken claim visible on the deck at that moment. | Don't invent numbers, awards, ratings, proof or an offer. |
| Call the pilot a pilot. Direction, not a market rule. | Don't turn a 1-ad pilot into a category law. |
| Say “fifty-four parameters” for Blue Tokai, “sixty-nine” for the v2.1 deck. | Don't use digits in the spoken script. |
| Use “A-B test”. | Don't use “A/B”, “AB”, or other abbreviations except “AI”. |

## 4. Timing and pauses

The current fixed timeline and pause values:

| Line | Start | Slot | Pause / note |
|---|---:|---:|---|
| b1a | 1.45 | 1.90 | 1 s after the 0.44 bell |
| b1b | 3.45 | 2.85 | — |
| b2 | 7.10 | 3.15 | moved later to remove the long dead air before b3 |
| b3 | 10.25 | 4.35 | 0.35 s between the two sentences |
| b4 | 14.40 | 5.85 | 0.18 s between comma phrases; 0.16 s after b3 |
| b5 | 20.25 | 4.00 | 7-word form preferred |
| b6 | b5 end + 0.35 | must end ≤ 29.0 | 0.30 s pause after “That's Pinaka Studio,” |

Rules:

- Target natural speed **1.00–1.08×**. Do not use 1.12× as a fix.
- The approved 15-word b4 currently runs **1.11×**; treat that as the ceiling.
  For a more relaxed read, drop “analysis” — “This pack gives you decisions …”
  is 14 words.
- If b4 is over 1.08×, shorten it or adjust its start/slot; do not just speed it up.
- b6 must end by 29.0 s. If b5 grows, b6 loses room; use the 7-word b5.
- Do not move b4 earlier than the b3 sentence gap allows; keep at least ~0.15 s.
- Do not leave a 1 s gap between b2 and b3; start b2 at 7.10 s.

## 5. ChatGPT finalizer

ChatGPT may **finalize style**, never invent facts.

1. Derive the deterministic candidate from `deck-data.json`.
2. Send the approved facts, the candidate and these rules to
   `openai/gpt-6.1-terra`.
3. Ask for JSON only: `b1a`–`b6`.
4. Run `qc_script`.
5. If it passes, use it; if not, keep the deterministic script and record a warning.
6. Save `script_source: chatgpt`, model, prompt/response hashes and the deck
   fingerprint.
7. Default off. Requires an API key and client-data consent.

The model must not:

- add a number, proof, offer or causal claim not in the facts;
- speak the client name;
- write a two-voice dialogue;
- end b4 on a bare “when”;
- use “code” without “offer”.

## 6. Opening and closing

- Opening: fixed reference intro `pinaka-intro-2.5s.mp4`, 0–2.1 s, fade to the
  client's own cover. Do not use the reference's old cover at 2.2 s.
- Close: fixed Pinaka Studio end card and Calendly QR.
- The 30-minute call length is on screen, not spoken.
- One ask: “Book your free call.”

## 7. QC before render

```bash
python -m pytest -q tests/test_pitch_flow.py
python tools/pipeline.py <run> pitch
```

Check:

- `pitch_qc.json` has **0 issues**;
- b3 has a full stop or colon;
- b4 has exactly four comma phrases;
- b5 has the exact count and “creative”;
- client name is absent from `script.json`;
- b6 ends by 29.0 s;
- both voices are 30.000 s, with QR and cover art;
- listen once through.

## 8. Failure modes seen in this session

| Failure | Fix |
|---|---|
| “In this analysis pack you get: big calls, fixes, A-B tests, when.” | Complete the list: “and when” or “and timing”; don't end on a bare “when”. |
| “In this analysis pack you get what are the big calls, …” | 20 words and ungrammatical; drop it. |
| “You lose people at the promise: a code, not the coffee.” | Split into two sentences; say “offer code” and “coffee promise”; remove the unsupported drop-off inference. |
| “The pack has …” | Use “This analysis pack gives you …”. |
| “We checked every creative …” | Use “Backed by a <count>-parameter analysis per creative.” |
| “We looked at your ads” for a one-ad pilot | Use “your ad”. |
| Long dead air before b3 | Start b2 at 7.10 s. |
| b4 at 1.12× | Shorten b4 or adjust its 14.40/5.85 timing; target ≤1.08×. |
| b5 pushes b6 past 29.0 s | Use the 7-word “<count>-parameter analysis per creative” form. |
| Two voices | Keep one voice; conversational, not a dialogue. |
| Client name in audio | Never speak it; visual slides may show it. |
| Reference intro's old cover | Use only 0–2.1 s, then fade to the client cover. |
