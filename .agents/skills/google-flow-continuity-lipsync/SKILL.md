---
name: google-flow-continuity-lipsync
description: Multi-scene continuity, canonical @PascalCase asset-first storyboarding, smooth short-shot pacing, and multilingual speaking-character lip-sync for Google Flow films. Synthesizes MuntasirMalek/google_flow_on_antigravity, jenny-gecglr (vicolink), DiegoLopez0208/google-flow-skill, agbelemi/google-flow-scripting-skill, and HassenChaaben/flow-film-director.
---

# Google Flow Continuity, Storyboarding & Multilingual Lip-Sync

Produce **smooth, coherent, cinema-grade multi-shot films** where characters stay locked, scenes flow without jarring jumps, every speaking line aligns with the right actor on screen, and subtitles never cover the image.

> Synthesized from five community references:
> 1. `MuntasirMalek/google_flow_on_antigravity` — parallel CDP automation, `flow_defaults`, `Nano Banana 3` 2K + Thinking High, circuit-breaker downloads, `/flow-stop` & `/flow-restart`.
> 2. `jenny-gecglr/script-to-google-flow-image-video-generator` (via `vicolink.cc`) — editorial `Still vs Video` planning table before spending credits, rough-cut sync, strict credit approval.
> 3. `DiegoLopez0208/google-flow-skill` — single-project ordered batch scripts, upfront credit estimate, never blind-retry uncertain paid jobs.
> 4. `agbelemi/google-flow-scripting-skill` — canonical `@PascalCase` handles, visual storyboard contact sheets (`2x1`/`3x1`/`2x2`), self-contained prompts, zero em-dashes, mechanical pre-generation validation.
> 5. `HassenChaaben/flow-film-director` — 8-phase 0-credit gated pipeline, contrastive 60–100 word character locks, `bridge_from_prev` boundary locking (`MAE 2.05–3.87`), axial cuts (no ghosting `xfade`), tail-snap trimming.

Companion skills: `google-flow-video-gen`, `google-flow-director`, `google-flow-two-phase-pipeline`, `google-drive-media-delivery`.

---

## 1. Assets-First Workflow (0 Credits Before Any Scene)

Create and inspect ALL reusable artifacts **before** building scenes:
1. **`01_assets/cast/`**: Neutral evenly lit portraits (`@Socrate`, `@Kallias`), plus **contrastive 60–100 word identity locks** (age, build, hair/beard, exact plain unprinted garment color/fabric, distinguishing contrast between characters so two-shots never blend features).
2. **`01_assets/environments/`**: Master wide **empty** establishing plate (`@AthenianCourtyard`) + reverse/close angles + **180-degree spatial map** (who sits screen-left looking right, who sits screen-right looking left, key light direction).
3. **`01_assets/props/`**: Hero objects (`@PapyrusOpen`, `@Tapestry24Fold`, `@AncientLyre`, `@PlatoPolyhedra`) that recur across acts.
4. **Canonical `@PascalCase` handles**: No spaces, no hyphens (`@Socrate`, `@Kallias`, `@AthenianCourtyard`). Use the exact handle in asset files, storyboard JSON, validation, and operator notes.
5. **No em-dashes (`—`) inside generation prompts**: Replace with colon, comma, period, or parentheses (reduces punctuation artifacts and follows `agbelemi` validator discipline).

---

## 2. Smooth Narrative & Short-Shot Continuity Rules

- **Golden Action Rule**: **One physical action + one camera move per `4–8 s` shot** (avoid `20–46 s` static holds).
- **Bridge-Locked Transitions (`bridge_from_prev`)**: Every shot declares explicitly how it connects to the previous shot:
  - `eyeline_match`: `@Socrate` (screen-left → right) cuts cleanly to `@Kallias` (screen-right → left).
  - `motivated_cutaway`: Speaker names an object (`loom`, `fountain`, `rings`, `lyre`) → cut to that object for `4–7 s` → cut back to the speaker.
  - `visual_match_cut`: Shared geometry across eras (e.g., 24-fold golden tapestry → 24D Leech quartz spheres).
  - `exact_frame_bridge`: Phase 2 `first_frame` taken from previous approved clip's end frame (`MAE 2–4` vs `15–58` unbridged!).
- **Axial Cuts Over Ghosting Dissolves**: Prefer clean hard cuts or subtle axial punch-ins across scale jumps; reserve cross-dissolves strictly for atmospheric time leaps or same-subject loops.
- **Tail-Snap Audit**: Trim the final `2–6` frames of any generative clip that snaps back toward its opening pose.
- **Run `scripts/validate_storyboard.py` before rendering** (checks `@PascalCase` handles, em-dash ban, vague backward refs like `"same person"`/`"as before"`, timeline gaps/overlaps, shot duration bounds, speaker alignment, and `words_per_sec`).

---

## 3. Multilingual Speaking-Character & Lip-Sync Protocol

Align visual cuts **100%** to who is speaking:
- `SOCRATE` speaking → `@Socrate` on screen (screen-left, looking right)
- `KALLIAS` speaking → `@Kallias` on screen (screen-right, looking left)
- `VOIX OFF` speaking → world, props, or metaphor visuals
- Long monologue turns (`> 9 s`) → split into `A` speaking shot → motivated `4–7 s` cutaway → `B` reaction/speaking shot!

Two sanctioned lip-sync tracks (choose per project):

| Track | When to Use | How It Works | Language Support | Cost & Drift |
|---|---|---|---|---|
| **Track A (v3 Living) — Moving Flow Actor + Lip-Sync** *(Best realism when reusing finalized TTS / multi-voice audio)* | You already love the recorded voices AND want natural head nods, eye blinks, breathing, gestures, swaying foliage, and gentle camera push-ins | Generate silent living `Veo 3.1 - Lite` (`5 cr`, 8s, 1080p) speaking close-ups with **1 ASC camera vector**, face clearly visible in front/3-quarter view, hands strictly below chest, `NO DIALOGUE` → gentle 2-pass `vidstab` (`smoothing=12`) → **`ByteDance/LatentSync-1.5`** (`stage2.yaml`, 8 GB VRAM) on top of the moving video. *(Static `-loop 1` JPEGs cause `BODY_MOT = 0.001` uncanny freeze; avoid them outside quick drafts!)* | **Language-agnostic** (French, English, Spanish, Arabic, etc.) | `~40 cr` for 8 reusable speaking takes + **`~$0.17` equiv** on Spot T4, **`0 ms` drift** vs audio master |
| **Track A (0-cr local alt)** | Zero Flow credits available for speaking base clips | Drive a portrait with **`KwaiVGI/LivePortrait`** for gentle head/eye motion before running **`TMElyralab/MuseTalk`** or **`bytedance/LatentSync`** (`ComfyUI-LatentSyncWrapper` also supported) | **Language-agnostic** | `0` Flow credits, Spot T4 compute only |
| **Track B — Flow Native Dialogue** | Fresh concept generated end-to-end inside Flow without pre-recorded audio | Write exact quoted dialogue in the target language inside `Omni 1.2 Flash` / `Veo 3.1` prompt (`<= 2.5 words/sec`, open on motion/breath), gate with `clip_qa.py` (`speech_onset_s <= 1.6`, `face_motion_p10 > 0.15`, `sync_lag_s` in `[-0.045, +0.125] s`) | English strongest; French/others viable with explicit language & accent cue | Included in clip credits; check voice drift across cuts |

*(Optional per-character voice lock for Track B / hybrid: `HassenChaaben` selective `--map` interval clamping ensures voice conversion touches ONLY the target speaker's timestamps without overwriting co-stars.)*

---

## 3.5 ASC Single-Vector Camera Prompting & Motivated Transitions (`LL-32`)

Synthesizing **`Rylaispirit/cinematic-video-prompt-skill`** (700+ ASC camera/lens terms) and **`BRPLia/google-flow-skill-v1`**:
- **One Primary Camera Vector per 4–8 s Clip**: e.g., `Slow creeping dolly push-in on 85mm lens`, `Slow gentle lateral arc slightly rightward on 85mm lens`, or `Slow serene dolly pull-back on 35mm lens`. Never stack conflicting moves (`dolly + pan + zoom`).
- **Vector Continuity Across Cuts**: Match the exit camera energy of Shot A to the entry energy of Shot B so cuts feel directed rather than teleported.
- **Camera-Motivated FFmpeg `xfade` Mapping** (exact frame-locked handles, zero cumulative A/V drift):
  - 180° Dialogue Shot/Reverse-Shot (`SOCRATE ↔ KALLIAS`) → **`hblur` (`5f` / `0.208 s`)** optical focus-pull / micro whip-pan bridge
  - Memory plunge cutaways & geometric match-cuts (`Tapestry → Leech 24D`) → **`zoomin` (`8f–12f` / `0.33–0.50 s`)**
  - Workshop cutaway glides & speaking returns → **`hblur` (`6f–7f`)**
  - Calm openings / epilogue bridges → **`fadeslow` (`10f` / `0.417 s`)**
  - Act boundaries → **`fadeblack` (`20f` / `0.833 s`)**
- Always enforce the **Pre-Flight Visual Strip Gate**: inspect `1 fps` 8-frame contact strips (`*_1fps.png`) of every generated speaking clip before uploading to `LatentSync-1.5` so no obstructed face wastes T4 compute.
- **Shared-T4 GPU Lease (`LL-33`)**: Before running ANY `LatentSync-1.5` / `LivePortrait` / `MuseTalk` job on the shared VM GPU, ALWAYS acquire `<GPU_LEASE_SCRIPT>` (`--holder latentsync-video --ttl 3600 --pid $$ --wait --timeout 7200` + `trap 'release' EXIT`), maintain **`>= 4,300 MiB` free VRAM** (`14 GB` jobs need explicit approval + slot), never touch another session's Ollama model (`keep_alive: 0` for your own), and honor reserved windows (Dec 26–27 loop 2 & Dec 27 `07:00–16:00` micro-probes). Remote sessions without local lock access should submit queued GPU jobs rather than accessing shared GPUs directly.

---

## 4. Below-Scene Small Cinema Subtitle Bar (`LL-29`)

Never burn large subtitles inside the 16:9 image frame. Use `assemble_two_phase.py --sub-bar-px 60` (`480p` → `854x540`) or `--sub-bar-px 120` (`1080p` → `1920x1200`):
- **CLEAN master** stays pure 16:9 (`854x480` / `1920x1080`, zero bar).
- **Subtitled master / Draft** pads a sleek matte-black cinema bar **below** the image with small crisp text (`Fontsize=15` @ `480p`, `Fontsize=30` @ `1080p`, `<= 2` lines, `<= 52` chars/line) → **0% obstruction of the scene**.

---

## 5. Pre-Generation Validation Script

```bash
python3 tools/validate_storyboard.py \
  --shots <OUTPUT_DIR>/<project>/03_storyboard/shots_v2.json \
  --cue-sheet <OUTPUT_DIR>/<project>/02_audio/cue_sheet_v2.json \
  --asset-bible <OUTPUT_DIR>/<project>/01_assets/asset_bible.json
```
