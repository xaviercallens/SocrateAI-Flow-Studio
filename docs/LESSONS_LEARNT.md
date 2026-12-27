# Lessons Learnt — Google Flow Video Production (`LL-17`–`LL-33`)

Concrete engineering incidents and mechanical guardrails distilled from real multi-shot productions (*v1 → v2 → v2.1 → v3*).

| ID | Topic | Incident & Guardrail |
|---|---|---|
| **LL-17** | Cross-device `EXDEV` | `renameSync()` fails across filesystems (`/` → secondary SSD). Fixed in `studio/src/flow.ts` with `moveFile()` (`copyFileSync` + `unlinkSync` fallback). |
| **LL-18** | Local port conflict | Port `8787` can collide with unrelated local apps. Default pinned to `FLOW_MCP_PORT=8788`; `/media` requires `x-flow-token`. |
| **LL-19** | Dec 2026 UI fragility | `createCharacter` `filechooser` crashes, 90 s ref-upload stalls, and `asset:<title>` picker timeouts. Bypass cleanly with `3:4` `Nano Banana 3` portraits + rich T2V using verbatim canon prose. |
| **LL-20** | Live quote probing | Always run `max_credits: 0` quote probes before any batch. Measured Dec 2026 (8 s): **`Veo 3.1 - Lite` (`1920x1080`) = `5 cr`**, `Omni 1.2 Flash 360p` = `8 cr`, `Omni 1.2 Flash 720p` = `24 cr`. |
| **LL-21** | Timeout double-billing | Slow renders can land on Flow after a 720 s client timeout. Always call `flow_assets` (`kind: "video"`) before retrying; wait `>= 840 s`. |
| **LL-22** | Static FFmpeg lacks `drawtext` | Many static `ffmpeg 7.x` builds include `libass` (`ass=`), not `drawtext`. Render all title/credit cards via UTF-8 `.ass` (`PlayResX`/`PlayResY`, BGR `&HAABBGGRR`). |
| **LL-23** | Giant SRT scaling | Raw `.srt` with `force_style` scales against implicit `PlayResY=288`. Use `tools/chunk_subtitles.py` (`<= 2 lines`, explicit `PlayResX`/`PlayResY`). |
| **LL-24** | Timeline keyword skew | First-match keyword scanning skewed shots (`6 s` vs `46 s`). Enforce `validate_storyboard.py` / `timeline_audit.json` bounds before rendering. |
| **LL-25** | Two-phase rendering | Never encode 1080p before reviewing pacing. Always run `480p` draft (`0` cr, parallel 4-worker FFmpeg) → feedback gate → selective `1080p` final (`-c:v copy` concat CLEAN master). |
| **LL-26** | Cached TTS ledger | Cached reruns overwrite token counts with `0`. Persist chunk tokens in an append-only ledger. |
| **LL-27** | Private MD5 Drive upload | Use `tools/upload_to_drive.py` (`16 MiB` resumable, zero `anyone` ACL, remote `size` + `md5Checksum` check). |
| **LL-28** | Assets-first & `@PascalCase` | Build cast/env/prop bibles first, declare `bridge_from_prev`, ban em-dashes in prompts, cap shots at `4–9 s` (5-repo synthesis). |
| **LL-29** | Below-scene subtitle bar | Keep CLEAN master pure 16:9; put burned-in subtitles inside a matte-black lower bar (`60 px` @ `480p`, `120 px` @ `1080p`, **`0%` scene obstruction**). |
| **LL-30** | Speaker-aligned lip-sync | Cut to `@ActorA` when A speaks and `@ActorB` when B speaks. Use Track A (audio-driven lip-sync for reused audio) or Track B (Flow native dialogue `<= 2.5 w/s`). |
| **LL-31** | Zero-jitter & `LatentSync-1.5` | Replace integer-stepping `zoompan` with sub-pixel float PIL `BICUBIC` Ken Burns; run 2-pass `vidstab`; use **`LatentSync-1.5`** (`8 GB` VRAM, NOT `1.6` at `18 GB` on 15 GB GPUs); pad `xfade` handles for `0 ms` drift. |
| **LL-32** | Living actors & ASC transitions | Static JPEG lip-sync produced `BODY_MOT = 0.004–0.062`. Switch to living **`Veo 3.1 - Lite`** (1 ASC camera vector, borderless phrasing to avoid sprocket edges!) → `vidstab(smoothing=12)` → **`LatentSync-1.5`** (**`BODY_MOT 0.356 → 5.672`, `15.9×`**) + camera-motivated `xfade` (`hblur`, `zoomin`, `fadeslow`, `fadeblack`) + mandatory `tools/flow_quota_estimator.py`. |
| **LL-33** | Shared-GPU lease hygiene | Ad-hoc `nvidia-smi` free-VRAM checks are non-atomic and can saturate shared GPUs. Always acquire an exclusive GPU lease (`acquire` + `trap release EXIT`) before GPU lip-sync/ML jobs, preserve VRAM headroom for co-located services, never unload other sessions' Ollama models (`keep_alive: 0` for your own), and honor reserved compute windows (remote agents should submit queued GPU jobs via PR labels instead of accessing GPUs directly). |
