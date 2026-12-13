# GPT-6.1 Terra QC — 30-second pitch flow

**Reviewer:** OpenAI GPT-6.1 Terra, read-only implementation passes
**Scope:** `tools/pitch_flow.py`, the `pitch` stage, the vendored pitch toolkit, tests, docs and the delivered MP4s.

## Pass 1 — `4da18d4`

**Verdict: FAIL.** Eight findings; all fixed in `d545321`.

| Severity | Finding | Disposition |
|---|---|---|
| P1 | Edited `pitch/script.json` was overwritten on rerun | Existing script reused; `--rederive` / `--script` explicit |
| P1 | Client-name check was case-sensitive; b5 accepted a fabricated count | Case handling and complete count-phrase check added |
| P1 | b3 could exceed its 13-word limit with long flags | Word budget and short flag forms added |
| P1 | Stale MP4s/QC survived a failed rerun | Preflight invalidation, `stale/`, `pitch_status.json` |
| P2 | Relative project paths broke subprocesses | All paths resolved absolute |
| P2 | Media/QR QC was too shallow | Codec, size, fps, audio, cover, thumbnails, final-MP4 QR |
| P2 | Ad camera ignored the `pins` cue | Camera now uses `C.pins` |
| P2 | Toolkit JSON reads omitted UTF-8 | UTF-8 on all JSON reads/writes |

## Pass 2 — `d545321`

**Verdict: FAIL.** Four remaining findings; all fixed in `6d317d3`.

| Severity | Finding | Disposition |
|---|---|---|
| P1 | Case-sensitive b2/b3 missed lowercase names; “sixty-nine million” passed | Whole-script name check and complete `on <count> parameters` match |
| P1 | Preflight failures happened before invalidation | `_begin_run` before deck/script loading; failed status |
| P1 | Reused scripts had no deck fingerprint | `script_meta.json`; changed deck requires `--script`/`--rederive` |
| P2 | Plan/no-film could leave stale complete evidence | Planning status; no-film writes `pitch_plan.json`, not QC |

## Pass 3 — `6d317d3`

**Verdict: FAIL.** Two remaining findings; fixed in `b35a85d`.

| Severity | Finding | Disposition |
|---|---|---|
| P1 | Fingerprint omitted `meta.focal_ids`, which drive b3 | Focal IDs added to the fingerprint; changed-ID regression test |
| P1 | Generic-name exception was removed from the whole script, so “The Brand looked…” passed | Exception narrowed to b2/b3 only; non-stage lines checked without exceptions |

## Pass 4 — `b35a85d`

**Verdict: FAIL.** One remaining finding; fixed in `2fa7377`.

| Severity | Finding | Disposition |
|---|---|---|
| P1 | For a client named `Brand`, an edited b3 “the Brand” was removed as a stage phrase and passed | Generic stage-word removal now applies only when b2/b3 exactly match the derived stage lines; edited lines are checked raw. Regression test added. |

## Pass 5 — `2fa7377`

**Verdict: PASS.** The edited-generic-name finding is closed; no new blocking
findings were identified.

Verified: `31` targeted tests and `327` full-suite tests passed; canonical QC and
script metadata both record fingerprint `0e5eced805c324f0`; status is `complete`
with two voices and no issues.

## Verification after fixes

```text
31 pitch tests passed
full suite: 327 passed
canonical pitch: 0 issues, both voices 30.000 s
media: H.264 1920x1080 30/1, AAC 48 kHz stereo, MJPEG 1920x1080 cover
QR: exact https://calendly.com/rs-pinakaintelligence/30min from final MP4 at 29.5 s
status: complete, 2 voices, 0 issues
script metadata: deck fingerprint 0e5eced805c324f0
3-ad / 20-ad / non-mask plan builds: pass
```

## Residual risks

- The voice is AI and was not listened to; perceptual quality still needs one human listen.
- The spoken pitch uses “we” twice by the supplied meeting-voice template; the written deck remains second-person.
- The 3-ad, 20-ad and non-mask fixtures are plan-only builds; they do not render full MP4s.
- Camera timing is cue-driven; a human should still watch one full cut for pacing.
- Generic stage words remain inherently ambiguous when they also sound like a
  client name; the exception relies on exact agreement with the derived text.

## Final confirmation

**PASS** — GPT-6.1 Terra, fifth pass on `2fa7377`. The prior edited-generic-name
finding is closed, with no new blocking findings.
