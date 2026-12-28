---
name: google-flow-two-phase-pipeline
description: Two-phase cost- and time-optimized Google Flow video production pipeline. Phase 1 runs a 0-credit 480p low-resolution dry run (parallel 4-worker FFmpeg, 2-line broadcast ASS subtitles, shot HUD, timeline balance gate) for human feedback; Phase 2 renders selective 1080p high-res (hybrid HERO_VIDEO + STILL_KB 2K Ken Burns, segment-level ASS title cards, zero-reencode concat CLEAN master, instant soft-subs). Use when producing multi-shot Flow films or cutting credits and CPU render time.
---

# Google Flow Two-Phase Pipeline (Low-Res Dry Run → High-Res Final)

Never spend video credits or wait 45+ minutes for a 1080p CPU encode before reviewing pacing, shot durations, title cards, and subtitles. This skill enforces **Phase 1 (0-credit 480p dry run) → Human Feedback Gate → Phase 2 (selective 1080p final)**.

> Companion skills: `google-flow-video-gen`, `google-flow-director`, `google-drive-media-delivery`.
> Lessons ledger: `docs/LESSONS_LEARNT.md` (`LL-17`–`LL-27`) and `docs/LESSONS_LEARNT.md`.

---

## Scripts Included

| Script | Purpose |
|---|---|
| `scripts/chunk_subtitles.py` | Splits `audio/cue_sheet.json` into broadcast-grade `<= 2 lines` / `<= 42 chars/line` `.srt`, `PlayResY=480` `.ass`, and `PlayResY=1080` `.ass` (fixes `LL-23` oversized SRT walls). |
| `scripts/assemble_two_phase.py` | Parallel 4-worker FFmpeg assembler supporting `--phase draft` (`854x480`, `0` Flow credits, optional HUD, `timeline_audit.json`) and `--phase final` (`1920x1080`, segment-level ASS cards, `-c:v copy` concat CLEAN master, instant `mov_text` soft-subs, optional `--burn-subs`). |
| `scripts/upload_to_drive.py` | Private resumable 16 MiB Google Drive uploader with idempotent MD5 + byte-size verification and receipt update (never prints or mutates OAuth tokens). |
| `scripts/flow_quota_estimator.py` | Time, cost & monthly **Google AI Ultra** quota tracker (`25,000 cr/mo` @ `$199.99/mo` + `50/day` bonus, no rollover). Syncs live `credits_remaining` via local Flow Studio `/api/status`, estimates credits/USD/wall-clock minutes, and appends completed runs to `~/.flow-mcp/quota_ledger.json` (`0600`). |

### Mandatory FinOps Pre-Flight & Post-Flight Gate (`flow_quota_estimator.py`)
```bash
# 1. Pre-flight estimate + live Google AI Ultra balance
python3 tools/flow_quota_estimator.py estimate \
  --shots <shots.json> --new-veo 10 --reroll-buffer 3 --lipsync-sec 68.5 --res 480p --cached-tts --live-sync

# 2. Post-flight record & monthly burn check
python3 tools/flow_quota_estimator.py record \
  --project <slug> --credits 50 --tts-usd 0 --gpu-usd 0.17 --duration-min 90 --film-dur-s 191.79 --notes "..." --live-sync
python3 tools/flow_quota_estimator.py status --live-sync
```

---

## Phase 1 — Low-Res Dry Run (`480p`, `0` Flow Credits)

1. **Audio master & free 2K plates first** (`0` Flow credits):
   - Keep `audio/kallias_master_48k.wav` (or `<master>.wav`), `audio/cue_sheet.json`, `shots.json`, and free `Nano Banana 3` plates (`plates/S01.jpeg`..`SNN.jpeg`, batched via `flow_agent_images` whenever possible).
   - Optional: log per-chunk TTS token counts into `audio/tts_cost_ledger.json` (`LL-26`).
2. **Generate broadcast 2-line subtitles** (`0` credits):
   ```bash
   python3 tools/chunk_subtitles.py \
     --project <OUTPUT_DIR>/<project_slug> \
     --out-dir <OUTPUT_DIR>/<project_slug>/dry_run_480p
   ```
3. **Render the `480p` animatic dry run** (`0` Flow credits, ~1–2 min on 8 CPU threads):
   ```bash
   python3 tools/assemble_two_phase.py \
     --project <OUTPUT_DIR>/<project_slug> \
     --phase draft --workers 4 --hud --burn-subs --sub-bar-px 60 \
     --shots 03_storyboard/shots_v2.json --cue-sheet 02_audio/cue_sheet_v2.json \
     --audio 02_audio/kallias_v2_3min_48k.m4a --out-dir 04_dry_run_480p
   ```
   Outputs inside `<out-dir>` (never touches `final/`):
   - `<project_slug>_DRAFT_480p.mp4` (`854x540 @ 24 fps` = `480p` scene + `60 px` matte-black bar BELOW frame with small `Fontsize=15` 2-line ASS subs, 0% scene obstruction, subtle shot/speaker/lang HUD)
   - `timeline_audit.json` (supports explicit `start_s`/`end_s` storyboards from `validate_storyboard.py`!)
   - `draft_overview_sheet.png` (24-frame 6×4 sheet)

---

## Human Feedback Gate (0 Credits)

Share `<project_slug>_DRAFT_480p.mp4`, `timeline_audit.json`, and `draft_overview_sheet.png` with the user. Based on feedback, create or edit two optional JSON overrides before spending video credits:

- **`timeline_overrides.json`** — pin exact shot start times (seconds) or fix keyword-order skew (`LL-24`):
  ```json
  { "S15": 293.0, "S20": 420.0 }
  ```
- **`shot_tiers.json`** — decide which shots deserve paid Flow video vs free 2K Ken Burns (cuts credits **40–60%**):
  ```json
  {
    "S01": "HERO_VIDEO",
    "S02": "HERO_VIDEO",
    "S04": "STILL_KB",
    "S08": "HERO_VIDEO",
    "S18": "STILL_KB"
  }
  ```
  - **`HERO_VIDEO`**: Characters speaking/acting, water/fire/loom/lyre motion, key reveals (`Veo 3.1 - Lite` `8 s` `1920x1080` = **`5 cr`** measured Dec 2026; verify live quote with `max_credits: 0` first).
  - **`STILL_KB`**: Wide architecture, macro stills, contemplative pauses, long VO exposition (free 2K `Nano Banana 3` plate + smooth `2560x1440` supersampled Ken Burns = **`0 cr`**).

---

## Phase 2 — Selective High-Res Final (`1080p`)

1. Generate **only** the `HERO_VIDEO` clips in Flow (`max_credits` guard, `flow_assets` check before retrying any timed-out job).
2. Run the parallel `1080p` final assembler:
   ```bash
   python3 tools/assemble_two_phase.py \
     --project <OUTPUT_DIR>/<project_slug> \
     --phase final --workers 4 --soft-subs
   # Add --burn-subs only if burned-in 1080p hard subtitles are requested (single fast pass)
   ```
   - Renders only uncached/changed segments (`--force` to rebuild all).
   - Bakes opening fade + title ASS card **only** on `S01` and closing fade + credit ASS card **only** on the last shot, so the **CLEAN 1080p master uses `-c:v copy` concat (~3 s instead of 24 min!)**.
   - Adds instant selectable subtitles (`-c:v copy -c:s mov_text`, ~2 s) with `--soft-subs`.
3. Inspect QA overview sheet + title cards via `read_file`, run `ffprobe` + `loudnorm`, then deliver privately to Google Drive via `scripts/upload_to_drive.py` (see `google-drive-media-delivery`).

---

## Guardrails

- **No `drawtext`**: Always use `libass` `.ass` files with explicit `PlayResX`/`PlayResY` and BGR `&HAABBGGRR` colors (`LL-22`).
- **Exact `24 fps` `xfade` & Living-Clip Retiming (`LL-36`)**:
  - Always pass `-r 24` when rendering retimed living segments (FFmpeg `setpts` + `trim` otherwise defaults to `25/1 fps`, shortening clips by 4 % and truncating `xfade`).
  - Normalize every `xfade` input with `setpts=N/(24*TB),fps=24,format=yuv420p` (`fps=24` **after** `setpts` so both framerate `24/1` and timebase `1/24` match identically).
  - For smooth cinematic slow-motion (`1.25×–2.10×`) with zero freeze-frames, use `minterpolate=fps=24:mi_mode=blend`.
  - Keep `SKIP_VIDSTAB` on sweeping-wing aerial shots and `F0→F_end` morphs, and use output-side `trim=start=...:end=...,setpts=PTS-STARTPTS` ONLY (never `-ss` before `-i`).
- **Disk hygiene**: Keep all projects, `dry_run_480p/`, and `segments_1080p/` on `<OUTPUT_DIR>/`.
- **Credit safety**: Never run Phase 2 paid video clips before Phase 1 `draft` passes timeline audit & user review (unless user explicitly opts into `auto` mode).
