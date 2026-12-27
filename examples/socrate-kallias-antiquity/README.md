# Case Study: *Le dialogue retrouvé — Kallias, ou de la corde tendue* (`3 min 11 s`)

A real 30-shot historical-science dialogue produced iteratively with **SocrateAI Flow Studio**:

| Iteration | Approach | Credits Spent | Speaking `BODY_MOT` Avg | Key Lesson |
|---|---|---:|---:|---|
| **`v1`** | 7 min 30 s full cut, 20 Flow clips | `103 cr` | — | Proved 2K plates + `Veo 3.1 - Lite` (`5 cr`) + `-14.3 LUFS` master; exposed serial CPU bottlenecks |
| **`v2`** | 3 min 11 s `480p` dry run, assets-first, lower subtitle bar | `0 cr` | — | Validated pacing, `@PascalCase` handles, and `0%` subtitle obstruction before spending credits |
| **`v2.1`** | `LatentSync-1.5` on static JPEG plates + 2-pass `vidstab` | `0 cr` | `0.3562` | Clean French lip-sync (`+0.000 s`), but frozen head/body contrasted sharply with moving cutaways |
| **`v3`** | **30/30 living Flow video** (`10` `Veo 3.1 - Lite` + `1` QA re-roll) + `LatentSync-1.5` on moving actors + camera-motivated `xfade` | **`55 cr`** (`0.22%` of 25k/mo Ultra) | **`5.6724` (`15.9×`)** | Living actors + `hblur`/`zoomin`/`fadeblack` transitions yield true documentary realism |

## Files Included (Sanitized Metadata Only)
- `asset_bible.example.json` — Reusable `@PascalCase` cast, environment, and prop locks (relative paths)
- `shots_3min.example.json` — Validated 30-shot storyboard (`start_s`/`end_s`, `bridge_from_prev`, `tier`)
- `cue_sheet.example.json` — Exact speech timings (`191.79 s`, 3 French voices, 16 turns)
- `STORYBOARD.md` — Human-readable editorial breakdown
- `v3_analysis_metrics.example.json` — Real measured `BODY_MOT`, `MOUTH_MOT`, and `CUT_MAE` (`v2.1` vs `v3`)

## Try It Locally (`0` Credits)
```bash
python3 ../../tools/validate_storyboard.py \
  --shots shots_3min.example.json \
  --cue-sheet cue_sheet.example.json \
  --asset-bible asset_bible.example.json \
  --skip-plate-exists

python3 ../../tools/flow_quota_estimator.py estimate \
  --shots shots_3min.example.json \
  --new-veo 10 --reroll-buffer 3 --lipsync-sec 68.5 --res 480p --cached-tts

python3 ../../tools/chunk_subtitles.py \
  --cue-sheet cue_sheet.example.json \
  --out-dir /tmp/kallias_subs
```
