# SocrateAI Flow Studio

[![CI](https://github.com/xaviercallens/SocrateAI-Flow-Studio/actions/workflows/ci.yml/badge.svg)](https://github.com/xaviercallens/SocrateAI-Flow-Studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](./pyproject.toml)
[![Node 22+](https://img.shields.io/badge/Node-22%2B-339933.svg)](./studio/package.json)

An open-source production suite, **3-mode local Web Studio (Pro EN · Pro FR · Kids Mode)**, **MCP server (`24` tools)**, **7 portable Agent Skills**, **10 Python CLI tools**, the **`fantasyrealistescience` style preset**, and **step-by-step tutorials** for producing live-action, coherent, lip-synced multi-shot films with **Google Flow** (Veo 3.1, Omni 1.2 Flash, Nano Banana 3, Lyria 4) and **Gemini 4 Neon**.

*En français* : **`SocrateAI Flow Studio`** rassemble le studio web local en 3 modes (Pro Anglais, Pro Français et **Mon Studio Ciné** sécurisé pour un enfant de 10 ans), le serveur MCP `flow-mcp` (corrigé pour les dialogues d'upload Flow déc. 2026), **7 *Agent Skills*** portables (dont `fantasyrealistescience` et le workflow Gemini 4 Neon + Veo 3.1 déc. 2026), **10 outils CLI** (linter Veo 3.1 sans buzzwords, générateur de prompts 5 blocs, validation de storyboard, sous-titres 2 lignes sous l'image, dry-run `480p` → master `1080p`, lip-sync vivant `LatentSync-1.5` + transitions caméra, estimateur de quota/coût/temps Google AI Ultra, audit de mouvement, téléversement Drive privé MD5) et des études de cas mesurées.

> **Sibling repository**: Pair with [`SocrateAI-Scientific-Communication-AudioStudio`](https://github.com/xaviercallens/SocrateAI-Scientific-Communication-AudioStudio) (`MixScienceHistoireLean`) for 3-voice narration, Lyria 3.5 scores, Lean 4 proofs, and `-14.0 LUFS` audio masters.

---

## Production Pipeline

```mermaid
flowchart LR
    A["Phase 0: Assets-First<br/>0 cr (Cast / Env / Props)"] --> B["validate_storyboard.py<br/>@PascalCase + 180° Axis"]
    B --> C["flow_quota_estimator.py<br/>Live 25,000 cr/mo Budget"]
    C --> D["Phase 1: 480p Dry Run<br/>0 cr · Lower Subtitle Bar"]
    D --> E["Human Review Gate<br/>Pacing + Shot Tiers"]
    E --> F["Phase 2: Living Veo 3.1 Lite<br/>1 ASC Camera Vector + 1fps QA"]
    F --> G["Gentle vidstab +<br/>LatentSync-1.5 on Moving Video"]
    G --> H["Camera-Motivated xfade<br/>hblur · zoomin · fadeblack"]
    H --> I["analyze_motion.py +<br/>Private MD5 Drive Delivery"]
```

---

## What's Inside

| Path | Contents |
|---|---|
| [`studio/`](./studio) | Flow MCP server (`24` tools) + local Web UI with **Pro EN (`/`)**, **Pro FR (`/fr`)**, and **Kids Mode (`/enfant`, `/kids`)**, including Dec 2026 upload rights handling and fail-fast error-tile detection. Built on `GTAI-1/flow-mcp` (ISC license preserved). |
| [`.agents/skills/`](./.agents/skills) | **7 portable Agent Skills** for Claude Code & Antigravity: `google-flow-video-gen`, `google-flow-director`, `google-flow-continuity-lipsync`, `google-flow-two-phase-pipeline`, `google-flow-fantasy-realiste-science`, `google-flow-neon-agent-workflow`, `google-drive-media-delivery`. |
| [`styles/`](./styles) | Reusable style DNA presets starting with [`fantasyrealistescience.json`](./styles/fantasyrealistescience.json) (live-action 35mm physical-defect realism, Veo 3.1 5-block cues, negation-free negative prompts, Lyria 4 cues). |
| [`tools/`](./tools) | **10 portable Python CLI tools**: `frs_prompt_builder.py`, `flow_neon_lint.py`, `flow_quota_estimator.py`, `validate_storyboard.py`, `chunk_subtitles.py`, `assemble_two_phase.py`, `assemble_living_camtrans.py`, `analyze_motion.py`, `clip_qa.py`, `upload_to_drive.py`. |
| [`examples/socrate-kallias-antiquity/`](./examples/socrate-kallias-antiquity) | Real 3-minute, 30-shot case study (*Le dialogue retrouvé*) with sanitized `asset_bible`, `shots`, `cue_sheet`, `STORYBOARD.md`, and real `v2.1 → v3` motion benchmark (`BODY_MOT` `0.356 → 5.672`, **`15.9×`**). |
| [`docs/TUTORIAL.md`](./docs/TUTORIAL.md) | Complete end-to-end production tutorial (from login to living lip-sync, camera transitions, and Drive delivery). |
| [`docs/KIDS_MODE.md`](./docs/KIDS_MODE.md) | Safe 4-step French filmmaking guide for children (**Mon Studio Ciné**). |
| [`docs/LESSONS_LEARNT.md`](./docs/LESSONS_LEARNT.md) | **20 production lessons (`LL-17`–`LL-36`)** with measured benchmarks and mechanical guardrails. |
| [`CHANGELOG.md`](./CHANGELOG.md) | Release history (`v1.0.0` → `v1.1.0`). |
| [`scripts/install_skills.sh`](./scripts/install_skills.sh) | One-command symlink/copy installer for `~/.agents-shared/skills` or `~/.claude/skills`. |

---

## Quickstart

### 1. Install Python Tools & Agent Skills
```bash
git clone https://github.com/xaviercallens/SocrateAI-Flow-Studio.git
cd SocrateAI-Flow-Studio

# Install Python CLI tools (+ optional [drive] and [dev] extras)
python3 -m pip install -e ".[dev]"

# Install portable Agent Skills (Antigravity / Claude Code)
./scripts/install_skills.sh
# Or copy directly to Claude Code:
# ./scripts/install_skills.sh --target ~/.claude/skills --copy
```

### 2. Build & Launch Flow Studio (`EN` / `FR` / `Kids`)
```bash
cd studio
npm ci
npm run build
npm test

# One-time manual Google login (dedicated isolated Chrome profile)
./flow-login.sh "https://flow.google.com/project/<YOUR_PROJECT_UUID>"

# Launch local 3-mode Flow Studio UI on http://127.0.0.1:8788
./flow-studio.sh
```
Open:
- **`http://127.0.0.1:8788/`** (or **`/en`**) — Pro English 8-tab Studio
- **`http://127.0.0.1:8788/fr`** — Pro Français 8-tab Studio
- **`http://127.0.0.1:8788/enfant`** (or **`/kids`**) — **Mon Studio Ciné** (child-safe 4-step mode)

### 3. Try the Example Right Away (0 Credits)
```bash
# Validate the 30-shot Antiquity storyboard
python3 tools/validate_storyboard.py \
  --shots examples/socrate-kallias-antiquity/shots_3min.example.json \
  --cue-sheet examples/socrate-kallias-antiquity/cue_sheet.example.json \
  --asset-bible examples/socrate-kallias-antiquity/asset_bible.example.json \
  --skip-plate-exists

# Estimate Flow credits, USD, wall-clock time & monthly Google AI Ultra quota impact
python3 tools/flow_quota_estimator.py estimate \
  --shots examples/socrate-kallias-antiquity/shots_3min.example.json \
  --new-veo 10 --reroll-buffer 3 --lipsync-sec 68.5 --res 480p --cached-tts
# Add --live-sync when Flow Studio is running to pull live credits_remaining!

# Generate broadcast <=2-line SRT & explicit PlayResY ASS subtitles
python3 tools/chunk_subtitles.py \
  --cue-sheet examples/socrate-kallias-antiquity/cue_sheet.example.json \
  --out-dir /tmp/flow_subs_demo
```

---

## Real Case Study Benchmarks

### 1. *Socrate & Kallias* (`v2.1 → v3`, 3m11s, 30 shots)

| Metric | `v2.1` (Static Portrait Lip-Sync) | `v3` (Living Flow Actors + Camera Transitions) |
|---|---:|---:|
| Speaking shots `BODY_MOT` avg | `0.3562` | **`5.6724` (`15.9×`)** |
| All 30 shots `BODY_MOT` avg | `5.2982` | **`8.2331`** |
| Living Flow clips across 30 shots | `14 / 30` | **`30 / 30` (`100%`)** |
| Flow credits spent (3m11s film) | `0 cr` (reused v1) | **`55 cr` (`0.22%` of 25,000/mo Ultra quota)** |
| Loudness / True Peak | `-14.27 LUFS / -0.72 dBTP` | **`-14.27 LUFS / -0.72 dBTP`** |
| Subtitle obstruction | `0%` (60 px lower black bar) | **`0%` (60 px lower black bar)** |

### 2. *La Chronique des Deux Échelles* (`v2` `480p` Dry Run → `1080p` Living Master, 6m09s, 30 Veo 3.1 Clips)

| Metric | `v2` Dry Run (`480p`, 0 cr) | `v2` Living Master (`1920×1200 @ 24 fps`) |
|---|---:|---:|
| Living `Veo 3.1 - Lite` `1080p` clips | `0 / 30` (2K keyframes) | **`30 / 30`** (`18` Frames-to-Video + `12` minor-free Ingredients) |
| Scene motion `BODY_MOT` avg | `2.7857` | **`8.5939` (`3.09×`)** |
| Central action / expression `MOUTH_MOT` avg | `2.8088` | **`11.5539` (`4.11×`)** |
| Duration & A/V sync drift | `369.322 s` | **`369.322 s` (`0.001 s` drift)** |
| Loudness / True Peak (Lyria 4 + FR TTS) | `-14.10 LUFS / -0.72 dBTP` | **`-14.10 LUFS / -0.72 dBTP`** |
| Flow credits / External GPU | `0 cr` / `0` GPU | **`160 cr` (`0.64%` Ultra/mo, incl. 2 QA rerolls) / `0` GPU** |

See [`examples/socrate-kallias-antiquity/README.md`](./examples/socrate-kallias-antiquity/README.md) and [`docs/TUTORIAL.md`](./docs/TUTORIAL.md) for the full walkthrough.

---

## License & Credits

- SocrateAI tools, skills, docs, and examples: **MIT License** ([`LICENSE`](./LICENSE)).
- `studio/` (`GTAI-1/flow-mcp` base): **ISC License** ([`studio/LICENSE`](./studio/LICENSE)).
- Full attributions: [`CREDITS.md`](./CREDITS.md).
