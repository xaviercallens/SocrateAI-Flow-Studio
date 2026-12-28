---
name: google-flow-video-gen
description: Generate photorealistic cinematic, scientific communication, and promotional videos on Google Flow (flow.google.com) leveraging a Google AI Ultra account (Veo 3.1, Omni 1.2 Flash, Nano Banana 2.1/3) via the local flow MCP server, Flow Studio, Antigravity /browser interactive mode, or the official Gemini API (gemini-omni-1.1-flash).
---

# Google Flow (Gemini Ultra) Realistic Video Generation Skill

Drive **Google Flow** (`https://flow.google.com`) using your own **Google AI Ultra** subscription credits — no third-party proxy fees, no API key required for Flow, no reCAPTCHA bypass, and no private RPC replay.

Default target workspace configured for this machine:
- **Flow Project / Chat**: `https://flow.google.com/project/<YOUR_PROJECT_UUID>`
- **Local Output Root**: `<OUTPUT_DIR>` (symlinked from `<OUTPUT_DIR>`)
- **MCP Server Repo**: `./studio` (ISC-licensed `GTAI-1/flow-mcp` with `linux-project-url` patch adding `flow_open_project` and Linux Wayland/X11 auto-detection)
- **Media Tools**: `ffmpeg` and `ffprobe` (`7.0.2-static`)

For multi-shot storyboarding, Character Bibles, anchor plates, and trial-1 gating, activate the companion skill **`google-flow-director`**.

---

## 1. Quickstart & One-Time Session Setup

### Sign in once (dedicated isolated Chrome profile)
Never automate Google sign-in or CAPTCHA. Launch the dedicated Chrome profile (`~/.flow-mcp/chrome-profile`, separate from your everyday browser) directly on your Flow project/chat URL and sign in manually:

```bash
./studio/flow-login.sh
# Or target a different Flow project/chat URL:
./studio/flow-login.sh "https://flow.google.com/project/<uuid>/chat/<chat-uuid>"
```

Leave that Chrome window open while generating. Your session persists in `~/.flow-mcp/chrome-profile`.

### Optional local Flow Studio UI (3 modes)
```bash
./studio/flow-studio.sh
```
Opens the local control panel on `http://127.0.0.1:8788`:
- **`http://127.0.0.1:8788/`** (or **`/en`**) — Pro English 8-tab studio (**Cast → Frames → Shots → Voice → Restyle → Cut → Captions → Library**).
- **`http://127.0.0.1:8788/fr`** — Pro Français 8-tab studio (full French localization).
- **`http://127.0.0.1:8788/enfant`** (or **`/kids`**) — **Mon Studio Ciné** (Mode Enfant 10 ans): joyful 4-step French studio with free unlimited images, starter hero cards, parent-gated daily/per-clip credit caps, and zero destructive buttons.

### Verify session & credits before spending
Call `flow_status` (or `flow_open_project` with a `https://flow.google.com/project/<uuid>...` URL first) to confirm:
- `signedIn: true`, `inProject: true`
- active plan badge (e.g., `ULTRA`) and `credits_remaining`
- active composer mode & prompt playbook

---

## 2. Three Sanctioned Execution Paths

| Path | When to Use | Billing | Requirements |
|---|---|---|---|
| **1. `flow` MCP Server** *(Primary)* | Programmatic control from Antigravity (`agy` CLI/App/IDE) or Claude Code using real Chrome over CDP port `9333` | Google AI Ultra Flow credits | Signed-in `~/.flow-mcp/chrome-profile` window open |
| **2. Antigravity `/browser` Interactive Mode** | Visual clicking/reviewing directly inside Antigravity App's browser pane (or when `/browser` is invoked) | Google AI Ultra Flow credits | User logged into `flow.google.com` in browser pane |
| **3. Official Gemini API Fallback** | Headless/server-side generation or pay-per-use batch jobs without a GUI browser | Pay-per-use `GEMINI_API_KEY` | See `gemini-omni-flash-api` & `gemini-api-dev` skills (`gemini-omni-1.1-flash`, `gemini-3-pro-image`, `gemini-3.8-flash-tts`) |

> **Important**: Never use `curl`, headless browsers, reCAPTCHA minters, or private `batchexecute` replay scripts against `flow.google.com`. Also avoid the obsolete Aug 2026 UseAPI.net wrapper.

---

## 3. `flow` MCP Server Tool Reference (24 Tools)

### Session & Project Navigation
| Tool | Purpose | Credits |
|---|---|---|
| `flow_status` | Check sign-in, open project, plan, credits remaining, queue state, and prompt playbook | 0 |
| `flow_open_project` | Navigate the Flow window to an existing `https://flow.google.com/project/<uuid>(/chat/<uuid>)?` URL | 0 |
| `flow_new_project` | Create and open a fresh empty Flow project (characters are per-project) | 0 |

### Characters & Free Pre-Production Images
| Tool | Purpose | Credits |
|---|---|---|
| `flow_characters` | List reusable characters in the open project (use as `'asset:<name>'`) | 0 |
| `flow_character` | Create a reusable character from `describe` (portrait drawn free) or local `image` + optional `look`, `personality`, `voice` | 0 |
| `flow_character_edit` | Restyle an existing character in place while keeping name, personality, and voice | 0 |
| `flow_agent_images` | Bulk storyboard up to 50 stills in parallel via Flow Agent mode with `references` and `scene_references`; zipped originals download | 0 |

### Video & Image Generation, Continuity & Editing
| Tool | Purpose | Credits |
|---|---|---|
| `flow_generate` | Queue 1–100 image/video scenes with live quote guard (`max_credits`), `first_frame`/`last_frame`, `reference_images` (max 3), `chain_previous`, `reference_previous`, `technique`, `outfit`, `on_screen_text` | Quoted & capped |
| `flow_extend` | Seamlessly extend an existing clip by 3–10 s in place (supports `max_credits`; 1 cr/s @ 360p, 3 cr/s @ 720p) | Quoted & capped |
| `flow_continue` | Start a new clip from the last frame of an existing clip via Agent mode (`mode: "exact"` invisible cut OR `"likeness"` character lock; requires `acknowledge_cost: true`) | Unquoted — ask first |
| `flow_edit` | Video-to-video edit (relight, weather, remove/restyle object; requires `acknowledge_cost: true`) | Unquoted — ask first |
| `flow_wait` | Poll queued job IDs or `task_id` (returns within ~40 s; call until `finished: true`) | 0 |
| `flow_retry` | Re-queue failed jobs (or only missing scenes from an agent batch) | Quoted & capped |
| `flow_cancel` | Cancel a queued job that has not started | 0 |

### Assets, Techniques & Local Post-Production
| Tool | Purpose | Credits |
|---|---|---|
| `flow_assets` | List images, videos, and scenes in the open Flow project | 0 |
| `flow_download` | Download existing media (`original` or free `upscaled` 1080p/2K) or a whole `collection` ZIP | 0 |
| `flow_trash` | Move an item to Flow's recoverable Trash (confirm with user first) | 0 |
| `flow_techniques` | List built-in camera, product, transition, and image prompt phrases | 0 |
| `flow_voices` | List available local Kokoro (28 English voices) and Google AI Studio TTS voices | 0 |
| `flow_narrate` | Record free narration `.m4a` via local Kokoro or Google AI Studio TTS | 0 |
| `flow_transcribe` | Local `whisper.cpp` word-level timestamped transcription (if installed) | 0 |
| `flow_captions` | Burn styled short-form captions + `.srt` locally via headless Chrome + ffmpeg | 0 |
| `flow_assemble` | Concatenate clips with trims, crops, B-roll inserts, music curve + ducking, voiceover/voice_lines, loudness (`-14` LUFS), end card, watermark cleanup | 0 |
| `flow_presenter` | Composite a talking presenter full-frame or corner-circle over B-roll footage | 0 |

---

## 4. Google AI Ultra Model & Credit Matrix (Dec 2026)

| Task | Model | Resolution / Duration | Measured Flow Cost (Dec 26, 2026) | Notes |
|---|---|---|---|---|
| Bulk location plates & keyframes | `Nano Banana 2.1` | 14 aspect ratios (`16:9`, `9:16`, `21:9`, etc.) | **0 credits** (daily cap) | Use instead of `Nano Banana Pro` for volume to avoid hitting Pro caps |
| Default hero stills, cast portraits & typography | `Nano Banana 3` | 14 aspect ratios, up to 14 refs | **0 credits** (daily cap) | Default image model since Dec 2026; use `3:4` portraits when `createCharacter` hits `filechooser` timeout |
| Zero-cost blocking / timing tests | `Veo 3.1 - Lite [Lower Priority]` | `720p`, `4s` / `6s` / `8s` | **0 credits** (Ultra, check live quote) | Ideal for pacing & camera tests when available |
| **Default 1080p workhorse** | **`Veo 3.1 - Lite`** | **Native `1920x1080`**, `8s` | **`5 credits`** *(live-probed!)* | Cheaper & sharper than `Omni 360p` — preferred default for `HERO_VIDEO` shots (`LL-20`) |
| Fast low-cost continuity draft | `Omni 1.2 Flash` | `360p` (`1280x720` download), `8s` | **`8 credits`** *(live-probed!)* | Higher cost than `Veo 3.1 - Lite` at 8s; reserve for Omni-specific features |
| Hero continuity video | `Omni 1.2 Flash` | `720p` (`1920x1080` upscale), `8s` | **`24 credits`** *(live-probed!)* | Best for complex character continuity & `flow_extend` |
| Seamless shot extension | `flow_extend` (`Omni`) | `3–10s` per call | 1 cr/s (360p), 3 cr/s (720p) | Extends in place into the same clip |
| Export download tiers | Flow UI / `flow_download` | `720p original` / `1080p Upscaled` / `4K Upscaled` | **0 credits** (720p/1080p), **50 credits** (4K) | Default to `1080p Upscaled`; always confirm before 4K upscale |

### Dec 2026 Agent-First UI & Operational Notes (`LL-17`–`LL-36`)
- On Google AI Ultra accounts opted into **"Use the new Flow Agent"** (`/project/<id>/chat/<chatId>`), the prompt box uses slash commands (`/image`, `/video`, `/animate`) instead of the legacy Manual Mode toggle. `flow-mcp` handles both layouts automatically.
- **Composer mutual exclusion**: Flow accepts **either** `first_frame`/`last_frame` **or** `reference_images` (max 3), never both on the same direct video call. Use the **Composited Approved Frame** pattern (see `references/continuity-and-failure-modes.md`) or `flow_continue` when both are required.
- **Dec 2026 Upload Rights Modal & Fail-Fast (`LL-36`)**: After file selection, Google Flow shows a `"Rights to use this image"` modal (`I agree`). `flow-mcp` (`studio/src/flow.ts`) auto-accepts it in `uploadAsset()`, clears stale modals in `dismissOverlays()`, and races `waitForUpload()` against `flow-error-tile` so upload refusals surface Flow's exact reason within seconds instead of stalling 90 s.
- **Minor-Photo Upload Guardrail & Two-Pass Continuity (`LL-36`)**: Google Flow strictly declines uploading or referencing images containing close-up faces of minors (`0 cr` charged). Always respect this platform guardrail: use **`Frames-to-Video`** (`F0` / `F0+F_end`) on landscapes, creatures, props, wide scenes, and morphs, and use **`Ingredients-to-Video`** with **strictly minor-free** assets (`BG_*` clean plates, `PROP_*` hero props, adult `CHAR_*`) + verbatim Visual DNA for close-up scenes featuring young characters.
- **Unbroken-Take & Anti-Artifact Wording (`LL-36`)**: End every Veo 3.1 prompt with `"Single continuous unbroken shot from start to finish with zero cuts and zero dissolves. Natural organic camera texture..."` (avoid `"film"` / `"film grain"` border triggers and `"white veil"` literal fabric-cloth triggers — use `"mist"` / `"fog"`).
- **Retry double-billing guard**: Before retrying any timed-out video job (e.g., 720 s), call `flow_assets` (`{"kind": "video"}`) to verify no tile landed on Flow. Set caller `wait_jobs >= 840 s`.
- **Cross-device & port hygiene**: `flow-mcp` uses `moveFile()` (`EXDEV` safe for `/` → `<DATA_DISK>`), pinned to `FLOW_MCP_PORT=8788` (avoids `8787`). `/media` requires a session token (`401 Unauthorized` unauthenticated).
- **Queue pacing**: `FLOW_MCP_PAUSE_MIN_S` / `FLOW_MCP_PAUSE_MAX_S` defaults (`25–70 s`) add ~32 min across ~41 jobs; tune cautiously. Prefer `flow_agent_images` parallel batching for free plates.
- **FFmpeg static binary**: Lacks `drawtext` — use `libass` `.ass` files with explicit `PlayResX`/`PlayResY` (`google-flow-two-phase-pipeline`).
- **No separate Camera Control dropdown**: Always write framing, lens focal length, and one single camera move directly inside the prompt prose as its own sentence.
- **Anti-subtitle guard**: `flow-mcp` automatically prepends and appends `NO SUBTITLES, NO CAPTIONS, NO TEXT...` unless `on_screen_text: true`, preventing Omni's garbled auto-captions.

---

## 5. Spending Guards, Autonomy & Safety Rules

1. **Always pass `max_credits`** on `flow_generate` and `flow_extend` (use `max_credits: 0` to dry-run and read Flow's live quote without spending).
2. **Trial 1 before batching**: Never queue 10 paid shots before generating 1 trial clip and gating it with `scripts/clip_qa.py`.
3. **Checkpoint vs. Auto Mode**:
   - Default to **checkpoint mode**: confirm with the user before spending credits on unquoted calls (`flow_edit`, `flow_continue`), large video batches, or `4K Upscaled · 50 credits` exports.
   - Switch to **auto mode** only when explicitly requested (`"auto mode"`, `"full-auto"`, `"run unattended"`).
4. **Hard pauses (both modes)**: Always pause and hand control to the user on Google Sign-In, CAPTCHA / anti-bot verification, or credit/payment walls.
5. **Disk hygiene**: Keep outputs under `<OUTPUT_DIR>` (`FLOW_MCP_OUTPUT`). Never store duplicate large MP4 caches on `/`.

---

## 6. Reference Guides & QA Tooling

- **[references/cinematography-and-prompting.md](./references/cinematography-and-prompting.md)** — Photorealistic 6-part prompt formula, lens & lighting physics, camera technique library, native audio cues, dialogue pacing budget, and FFmpeg EBU R128 mastering.
- **[references/continuity-and-failure-modes.md](./references/continuity-and-failure-modes.md)** — Zero-Drift Anchor Plate Chain, Character & Wardrobe Identity Ladder, Composited Approved Frame pattern, long-take continuity, and empirical failure-mode fixes.
- **Companion skills**: `google-flow-director` (storyboarding & continuity), `google-flow-continuity-lipsync` (7-repo synthesis incl. `Rylaispirit/cinematic-video-prompt-skill`, `BRPLia/google-flow-skill-v1`, Living Flow + `LatentSync-1.5` / `LivePortrait` / `MuseTalk`, ASC single-vector camera grammar & `hblur`/`zoomin` transitions), `google-flow-two-phase-pipeline` (0-credit 480p dry run, below-scene small subtitle bar, and **`scripts/flow_quota_estimator.py`** monthly Google AI Ultra quota/cost/time ledger), `google-drive-media-delivery` (private resumable Drive upload + MD5 check).
- **[scripts/clip_qa.py](./scripts/clip_qa.py)** — Standalone `ffmpeg` + `ffprobe` QA gate (MIT-licensed, adapted from `ffroliva/gflow-cli`): writes 1 fps contact sheets (`--strip`) plus motion, cut-spike, speech-onset, and ITU-R BT.1359 lip-sync metrics.

```bash
# Run QA + write 1 fps contact sheet on generated clips
python3 tools/clip_qa.py <OUTPUT_DIR>/<project>/

# Contact sheet only (mandatory visual eye gate for mid-shot morphs/growth!)
python3 tools/clip_qa.py --strip <OUTPUT_DIR>/<project>/scene-01.mp4
```
