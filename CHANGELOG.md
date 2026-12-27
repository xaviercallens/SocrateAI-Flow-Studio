# Changelog

All notable changes to **SocrateAI Flow Studio** are documented in this file.

## [1.1.0] — 2026-12-27

### Added
- **`fantasyrealistescience` style preset** (`styles/fantasyrealistescience.json`) and dedicated Agent Skill (`.agents/skills/google-flow-fantasy-realiste-science/`): live-action 35mm physical-defect realism, dual-scale Earth × Aldenor photography, 24-facet frustrated crystal lattice ("parfait frustré") visual vocabulary, calm blank-white smoothing erasure (zero rubble), and bespoke `lyria-4` score cues.
- **Gemini 4 Neon + Google Flow Agent (Dec 2026) & Veo 3.1 Physical Realism skill** (`.agents/skills/google-flow-neon-agent-workflow/`): role separation (Neon scripting ↔ Flow Agent rendering), split Ingredients, `Start`/`End` Frames-to-Video locking, 3-block surgical retouches (`Change → Preserve → Do not change`), I2V static-light rule, 3-tier credit ladder, and Dec 2026 Veo 3.1 realism checklist.
- **2 new Python CLI tools** (`tools/frs_prompt_builder.py` / `flow-frs-prompt` and `tools/flow_neon_lint.py` / `flow-neon-lint`): official 5-block Veo 3.1 prompt builder, buzzword ban (`photorealistic`, `hyper-realistic`, `8K`, `masterpiece`), single-camera-move check, observable gesture check, `8 s @ 24 fps` continuity validation, separated `SFX:` / `Ambient noise:` check, and negation-free `negative_prompt` enforcement.
- **Flow Studio UI & techniques upgrades** (`studio/src/techniques.ts`, `studio/studio/index.html`, `studio/studio/kids.html`): added `fantasyrealistescience` preset, Veo 3.1 physical-realism camera/retouch techniques, and zero-buzzword templates across Pro EN, Pro FR, and Kids modes.
- **Production lessons `LL-34`–`LL-36`** (`docs/LESSONS_LEARNT.md`) and full `1080p` living master benchmark (*La Chronique des Deux Échelles v2*: `30/30` clips `1920×1200 @ 24 fps`, `BODY_MOT ×3.09`, `MOUTH_MOT ×4.11`, `0.001 s` drift, `160 cr`, `0` GPU).

### Fixed
- **`flow-mcp` Dec 2026 upload modal (`studio/src/flow.ts`)**: auto-accepts Google Flow's post-selection `"Rights to use this image"` confirmation dialog (`I agree`) in `uploadAsset()` and clears stale modals with `Cancel` in `dismissOverlays()`.
- **Fail-fast upload refusal detection (`studio/src/flow.ts`)**: `waitForUpload()` now races `flow-error-tile` against `[data-media-id]`, surfacing Flow upload refusals within seconds instead of stalling for 90 s.
- **CI Node version**: aligned GitHub Actions CI with Node 22 matching `studio/package.json` `engines`.

## [1.0.0] — 2026-12-27

### Added
- Initial public release of **SocrateAI Flow Studio**: 3-mode local Web UI (`Pro EN`, `Pro FR`, `Kids Mode`), `24`-tool Flow MCP server, 5 portable Agent Skills, 8 Python CLI tools, tutorials, *Socrate & Kallias* 3-minute 30-shot case study (`BODY_MOT ×15.9`), and lessons `LL-17`–`LL-33`.
