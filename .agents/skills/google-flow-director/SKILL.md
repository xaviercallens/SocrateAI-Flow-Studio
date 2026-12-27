---
name: google-flow-director
description: Plan and direct photorealistic multi-shot films, promos, commercials, and scientific documentaries on Google Flow (Google AI Ultra). Handles realism physics auditing, Character Bibles, Zero-Drift Anchor Plate Chains, storyboard.md & shots.json blueprints, dialogue pacing budgets, trial-1 gating, clip_qa.py verification, and final EBU R128 mastering.
---

# Google Flow Director (Multi-Shot Photorealistic Production Orchestrator)

Turn a rough concept, script, or scientific narrative into a **cohesive, photorealistic, credit-efficient multi-shot film** on Google Flow (`flow.google.com`) using the companion **`google-flow-video-gen`** skill and `flow` MCP server.

**Core principle**: Lock identity, environment geometry, wardrobe, optics, and speech timing at **0 credits** before spending a single video credit. Trial **one** clip before running a batch. Gate every output on both signal metrics and visual 1 fps contact sheets.

---

## Phase 1: Concept & Realism Physics Audit (0 Credits)

1. **Confirm target brief**:
   - Format & aspect ratio: `16:9` (cinema/YouTube) or `9:16` (vertical Reels/Shorts).
   - Target length, tone, visual register (e.g., 35mm documentary, anamorphic sci-fi, natural-light drama, clean product film).
   - Flow project URL (default: `https://flow.google.com/project/<YOUR_PROJECT_UUID>`).
   - Output folder under `<OUTPUT_DIR>/<project_slug>/`.
2. **2-second hook rule**: Open in motion, tension, atmosphere, or an arresting visual — never on a character standing blankly waiting.
3. **Physics audit every beat** (reject & restage traps before storyboarding):
   - No turning vehicles beside a tracking camera → keep subject straight, shift surroundings across cuts.
   - No confetti/sparks/shattering crates/crowds reacting/props passed hand-to-hand.
   - No mid-clip location-change timestamps (`"at 6s the room opens to..."`) → split into separate shots or start in the target space from second 0.
4. **Check session**: Call `flow_status` (or `flow_open_project`) and note `plan` and `credits_remaining`.

---

## Phase 2: Cast Bible & Zero-Drift Anchor Plates (0 Credits)

Generate and approve all reusable visual anchors **before** any paid video call (see `google-flow-video-gen/references/continuity-and-failure-modes.md`):

1. **Cast Bible (`characters`)**:
   - Create one Flow Character per recurring lead via `flow_character` (`describe` or local `image`), saving neutral, evenly lit portraits + stock voice (`flow_voices`).
   - Record one **plain unprinted wardrobe token** per character (no logos/text on clothes), repeated verbatim in every shot.
   - Enforce **max 1 face-bearing reference per video generation**.
2. **Environment Anchor Plate Chain (`<slug>_env_*.png`)**:
   - Generate 1 wide **empty** geometry-only anchor plate (`t2i`, `Nano Banana 2.1`).
   - Chain reverse, medium, and detail plates off the anchor plate (`i2i` / `reference_images`).
   - Write one **fixed verbatim geometry paragraph** (doors, windows, furniture left-to-right, main light source, screen-left blocking).
3. **Prop / Hero Object Sheets** (if any focal object carries exact shape/text).
4. **Composited Approved Frames**: For any shot combining a character + critical staged prop/mechanism, generate the exact start-state still first (free) and inspect it pixel-by-pixel before animating via `Frames`.
5. **Fast Pre-viz Storyboard**: Use `flow_agent_images` (up to 50 stills in parallel, **0 credits**) to lock framing and rhythm across the whole film before spending video credits.

---

## Phase 3: Write `storyboard.md` & `shots.json` Blueprint

Save both files in `<OUTPUT_DIR>/<project_slug>/` (or the user's active project folder).

For every shot (`S01`, `S02`, ...), specify:
- **Stable Shot ID** (never renumber after approved renders)
- **Video Route**: `Ingredients` (T2V / single-entity R2V) vs `Frames` (`first_frame`, `last_frame`, `chain_previous`) vs `flow_extend` vs `flow_continue`
- **Model, Resolution & Duration**:
  - Blocking test: `Veo 3.1 - Lite [Lower Priority]` (0 cr on Ultra) or `Omni 1.2 Flash` `360p` (~1 cr/s)
  - Final hero: `Omni 1.2 Flash` `720p` (~3 cr/s ≤10s)
- **`max_credits` Cap**: Exact expected quote (default test with `0` for quote-only check)
- **Optical Lens, Lighting, Material Physics & Single Camera Move** (standalone sentence!)
- **Verbatim Wardrobe + Fixed Geometry Paragraph**
- **Dialogue Word Budget Check**: Verify `spoken_words / duration_s <= 2.5` for every talking shot.
- **Audio Strata**: `Ambience`, `SFX`, `Dialogue`, and whether montage clips should be stripped (`clip_volume: 0`) under voiceover/music.

Print a concise **Credit Budget Table** using `google-flow-two-phase-pipeline/scripts/flow_quota_estimator.py estimate --live-sync` (total estimated Flow credits, `%` of `25,000`/mo Ultra quota, remaining films/mo, USD API/GPU cost, and empirical wall-clock minutes vs `credits_remaining`) and confirm with the user unless `auto` mode was explicitly requested. Apply **`Rylaispirit/cinematic-video-prompt-skill`** single-vector ASC camera grammar (one clear move per 4–8 s clip; for living Track A lip-sync, follow `google-flow-continuity-lipsync` §3 & §3.5: living `Veo 3.1 - Lite` → `vidstab(smoothing=12)` → `LatentSync-1.5` + `hblur`/`zoomin` motivated `xfade`).

---

## Phase 3.5: Mandatory Two-Phase Dry Run (`480p`, `0` Flow Credits) → Feedback Gate

Before spending video credits or launching a long 1080p CPU encode, activate **`google-flow-continuity-lipsync`** + **`google-flow-two-phase-pipeline`**:
1. Build reusable `@PascalCase` assets first (`01_assets/cast/`, `environments/`, `props/`, contrastive identity locks, 180-degree map).
2. Author short bridge-locked shots (`4–9 s`, 1 action + 1 camera move, speaker-aligned cuts) and run `validate_storyboard.py` (`0` errors).
3. Run `assemble_two_phase.py --phase draft --workers 4 --hud --burn-subs --sub-bar-px 60` (`854x540 @ 24 fps`, `-preset ultrafast`, `1280x720` Ken Burns, **small subtitles strictly BELOW the scene in a matte-black bar**).
4. Collect user feedback on pacing, text, and shot tiers (`timeline_overrides.json` + `shot_tiers.json`: **`LIPSYNC_SPEAKING`**, **`HERO_MOTION`**, **`STILL_KB`**).

---

## Phase 4: Trial-1 Gate → Selective High-Res Production → QA → Master & Drive Delivery

1. **Trial 1 clip first**:
   - Queue ONLY `S01` (or the hardest hero/dialogue shot) with `flow_generate` and explicit `max_credits`. Probe live quotes with `max_credits: 0` first (`Veo 3.1 - Lite` 8 s native 1080p = **`5 cr`**, measured Dec 26, 2026).
   - Wait via `flow_wait` until `finished: true` (always check `flow_assets` before retrying any timed-out job).
   - Download `upscaled` (1080p, 0 credits) or `original` (720p draft).
2. **Run Mandatory `clip_qa.py` Gate**:
   ```bash
   python3 tools/clip_qa.py \
     <OUTPUT_DIR>/<project_slug>/scene-01.mp4
   ```
   - Inspect the generated `*_1fps.png` contact sheet directly (using `read_file` on the PNG!) to catch morphing backgrounds, growing props, extra fingers, or burned-in text.
   - Check metrics:
     - `speech_onset_s <= 1.6`
     - `face_motion_p10 > 0.15` (talking heads)
     - `sync_lag_s` within `[-0.045, +0.125]` when `sync_r >= 0.3`
     - Video vs audio duration within `0.1 s`
   - Fix any template issue **before** generating remaining shots.
3. **Selective Batch Production (`HERO_VIDEO` shots only)**:
   - Generate remaining `HERO_VIDEO` shots in small foreground pairs (2–3 shots at a time); keep `STILL_KB` shots on free 2K plates to cut credits **40–60%**.
   - Cap re-rolls at **2 per shot**; change **one** variable per re-roll. If it fails twice for the same reason, restage the beat or build a Composited Approved Frame.
   - Run `clip_qa.py` on every clip and visually inspect every contact sheet PNG.
4. **Assemble & Master (0 Credits) + Private Drive Delivery**:
   - Use `google-flow-two-phase-pipeline/scripts/assemble_two_phase.py --phase final --workers 4 --soft-subs` (segment-level `libass` ASS title cards + zero-reencode `-c:v copy` concat CLEAN master in ~3 s; never use `drawtext`). Add `--burn-subs` only when burned-in 1080p hard subtitles are requested.
   - Inspect the final overview sheet + opening/closing card PNGs via `read_file`, verify `ffprobe` + `loudnorm` (`-14.0 LUFS`), and upload privately via **`google-drive-media-delivery`** (`upload_to_drive.py`, MD5-verified).
   - Optional 4K export: **Always pause and ask** before clicking `4K Upscaled · 50 credits` per clip in Flow!

---

## Quick Deliverable Checklist

Before declaring a film complete, confirm:
- [ ] All clips pass `clip_qa.py` stream-length, onset, and contact-sheet visual review
- [ ] Zero unintended text/subtitles, wardrobe drift, or room-geometry jumps
- [ ] Dialogue pacing natural (≤ 2.5 w/s, no cut-off endings)
- [ ] Final master normalized to `-14.0 LUFS` / `-1.0 dBTP` (or matching delivery spec)
- [ ] Outputs saved under `<OUTPUT_DIR>/<project_slug>/` with clickable `file://` links
- [ ] Exact credit spend reported against starting balance
