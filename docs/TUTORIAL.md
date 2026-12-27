# End-to-End Tutorial: Photorealistic Multi-Shot Films with Google Flow

This guide walks through the full **SocrateAI Flow Studio** workflow proven on our 3-minute Antiquity film (*Le dialogue retrouvé — Socrate & Kallias*): **0-credit pre-production → `480p` dry run → living `Veo 3.1 - Lite` acting → `LatentSync-1.5` lip-sync on moving footage → camera-motivated transitions → quota tracking → private Drive delivery**.

---

## Prerequisites
- **Node.js 22+** and **Python 3.11+** (`pip install -e ".[dev]"`; add `[drive]` for Google Drive upload)
- **Google Chrome** and **FFmpeg / FFprobe** (`libass` enabled; note static builds often lack `drawtext`, so always use `.ass` cards)
- **Google AI Ultra** subscription (monthly `25,000` Flow credits + `50/day` bonus, no rollover — verify live quotes with `max_credits: 0`)
- Optional GPU (15 GB VRAM, e.g. Tesla T4) for audio-driven **`ByteDance/LatentSync-1.5`** (`8 GB` VRAM, `configs/unet/stage2.yaml`)

---

## Step 1 — Set Up Flow Studio & Verify Live Credits (0 Credits)
```bash
cd studio && npm ci && npm run build && npm test
./flow-login.sh "https://flow.google.com/project/<YOUR_PROJECT_UUID>"
./flow-studio.sh
```
Check your live remaining balance with the quota estimator:
```bash
python3 tools/flow_quota_estimator.py status --live-sync
```

---

## Step 2 — Phase 0: Assets-First (`0` Credits)
Before generating any scene, create and inspect reusable `@PascalCase` artifacts using free `Nano Banana 3` (`max_credits: 0`):
1. **`assets/cast/`**: Neutral portraits + **contrastive 60–100 word identity locks** (age, hair/beard, exact plain unprinted linen/garment colors).
2. **`assets/environments/`**: Wide **empty** establishing anchor plate + reverse angles + **180° spatial map** (Actor A screen-left looking right; Actor B screen-right looking left).
3. **`assets/props/`**: Hero objects recurring across acts.

---

## Step 3 — Storyboard Validation & Quota Estimate (`0` Credits)
Keep shots short (`4–9 s`, **one physical action + one camera move**), declare explicit `bridge_from_prev` connections, ban em-dashes inside prompts, and align visual cuts 100% to who speaks:
```bash
python3 tools/validate_storyboard.py \
  --shots examples/socrate-kallias-antiquity/shots_3min.example.json \
  --cue-sheet examples/socrate-kallias-antiquity/cue_sheet.example.json \
  --asset-bible examples/socrate-kallias-antiquity/asset_bible.example.json

python3 tools/flow_quota_estimator.py estimate \
  --shots examples/socrate-kallias-antiquity/shots_3min.example.json \
  --new-veo 10 --reroll-buffer 3 --lipsync-sec 68.5 --res 480p --cached-tts --live-sync
```

---

## Step 4 — Phase 1: `480p` Low-Res Dry Run (`0` Flow Credits)
Validate pacing, shot lengths, titles, and **below-scene small subtitles** before spending video credits:
```bash
python3 tools/chunk_subtitles.py \
  --cue-sheet path/to/cue_sheet.json \
  --out-dir path/to/dry_run_480p

python3 tools/assemble_two_phase.py \
  --project path/to/project --phase draft --workers 4 \
  --hud --burn-subs --sub-bar-px 60 \
  --shots path/to/shots.json --cue-sheet path/to/cue_sheet.json \
  --audio path/to/master_48k.m4a --out-dir dry_run_480p
```
The `--sub-bar-px 60` flag pads a matte-black bar **strictly below** the `854x480` image (`854x540`, `Fontsize=15`, `<= 2` lines), giving **`0%` obstruction** of the scene.

---

## Step 5 — Phase 2: Living `Veo 3.1 - Lite` Takes + Visual Strip QA Gate
Do **not** run lip-sync on frozen JPEG loops (`BODY_MOT ≈ 0.004` feels robotic next to Flow motion cutaways). Generate silent living **`Veo 3.1 - Lite` (`1920x1080`, `8 s`, `5 cr`)** speaking close-ups:
- **ASC Single Camera Vector**: One clear move per clip (`"Slow creeping dolly push-in on 85mm lens"`, `"Slow gentle lateral arc slightly rightward on 85mm lens"`, `"Slow serene dolly pull-back on 35mm lens"`).
- **Avoid `"35mm film stock"` wording** if you want borderless frames (it can induce sprocket holes / edge frame digits). Say `"borderless full-frame 16:9 image, no film borders, no edge timestamps"`.
- **LatentSync-Safe Face Rule**: `"face stays clearly visible in front three-quarter view throughout the entire shot, hands stay strictly below chest level, natural blinking, breathing, subtle head nods, NO DIALOGUE, NO TEXT, NO SUBTITLES"`.
- **Always inspect `1 fps` contact strips before GPU lip-sync**:
  ```bash
  python3 tools/clip_qa.py --strip path/to/clip.mp4
  ```
- **Double-bill guard**: On any timeout, query `flow_assets` (`kind: "video"`) before retrying.

---

## Step 6 — Gentle `vidstab` + Audio-Driven Lip-Sync on Moving Video
1. Gently stabilize living clips (`smoothing=12`, preserving smooth Veo push-ins while killing micro-wobble):
   ```bash
   ffmpeg -i clip.mp4 -vf "vidstabdetect=shakiness=5:accuracy=15:result=clip.trf" -f null -
   ffmpeg -i clip.mp4 -vf "vidstabtransform=input=clip.trf:smoothing=12:optzoom=1:interpol=bicubic,unsharp=5:5:0.3:3:3:0.0,fps=24,format=yuv420p" -c:v libx264 -crf 17 -an clip_stab.mp4
   ```
2. Run **`ByteDance/LatentSync-1.5`** (`configs/unet/stage2.yaml`, `8 GB` VRAM — avoid `1.6` on 15 GB GPUs!) on the moving clips paired with exact `16 kHz` mono WAV slices (`+0.45 s` tail handle for transitions).
   - **Shared-GPU Hygiene**: When running on any shared GPU host, **always acquire a shared lease/lock** before launching GPU work, keep sufficient free VRAM headroom for co-located services, never unload another session's local LLM/Ollama models, and release the lock in a `trap EXIT` handler (or submit a queued GPU job PR when working remotely).
   - Zero-Flow-credit local alternative: drive portraits with **`KwaiVGI/LivePortrait`** before **`TMElyralab/MuseTalk`** or **`LatentSync`**.

---

## Step 7 — Assemble with Camera-Motivated `xfade` Transitions & Measure Motion
```bash
python3 tools/assemble_living_camtrans.py \
  --shots path/to/shots.json \
  --cue-sheet path/to/cue_sheet.json \
  --audio path/to/master_48k.m4a \
  --clips-dir path/to/stabilized_clips \
  --lipsync-dir path/to/lipsync_outputs \
  --out-dir path/to/master_480p \
  --act-breaks V2-21 V2-22 V2-25 \
  --match-cuts "V2-23->V2-24" \
  --res 480p --workers 4

# Prove actors are alive relative to an earlier draft:
python3 tools/analyze_motion.py \
  --shots path/to/shots.json \
  --baseline path/to/v2_1.mp4 \
  --candidate path/to/v3.mp4 \
  --out path/to/analysis.json
```
Once approved in `480p`, re-run with `--res 1080p` (`1920x1200`, `0` extra Flow credits!).

---

## Step 8 — Log Quota & Deliver Privately to Google Drive
```bash
python3 tools/flow_quota_estimator.py record \
  --project my_film_v3 --credits 55 --tts-usd 0 --gpu-usd 0.29 \
  --duration-min 170 --film-dur-s 191.79 --notes "30/30 living Flow + LatentSync-1.5" --live-sync

# Set GOOGLE_DRIVE_TOKEN and optional GOOGLE_DRIVE_PARENT_ID in your env
python3 tools/upload_to_drive.py \
  --folder-name "My Film v3 — Private Review" \
  --receipt path/to/delivery_receipt.json \
  path/to/master_480p.mp4 path/to/overview_sheet.png
```
`upload_to_drive.py` uses `16 MiB` resumable uploads, keeps files strictly **private** (never sets `anyone` ACL), and verifies exact remote `size` and `md5Checksum`.
