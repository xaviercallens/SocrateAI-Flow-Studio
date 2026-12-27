# Continuity Architecture & Empirical Failure Modes (Google Flow)

Synthesized from MIT-licensed `ffroliva/gflow-cli` (`consistency.md`, `failure-modes.md`, `composition.md`), ISC-licensed `GTAI-1/flow-mcp` (`playbook.ts`, `CLAUDE.md`), and real multi-shot production lessons.

Tags: **`[CONSTRAINT]`** = engine refuses/drops · **`[CALIBRATED]`** = measured across multi-clip runs · **`[CONVENTION]`** = proven pattern.

---

## 1. Zero-Drift Environment Anchor Plate Chain (Free!)

**Why naive multi-angle fails `[CALIBRATED]`**: Generating N camera angles with N independent text-to-image prompts produces N *different* rooms/streets that only share vocabulary. Windows, doors, and props silently move between cuts.

**The fix (0 credits via `Nano Banana 2.1` or `flow_agent_images`)**:
1. **Anchor plate (wide, geometry only, NO people)**:
   Generate one master establishing plate (`<piece>_env_wide.png`) naming every door, window, table, and light direction left-to-right.
2. **Chain every other angle off the anchor plate (`reference_images` / `i2i`)** — never generate a second independent `t2i`:
   - `<piece>_env_reverse.png` referencing `<piece>_env_wide.png`
   - `<piece>_env_medium.png` referencing `<piece>_env_wide.png`
   - `<piece>_env_detail.png` referencing `<piece>_env_wide.png`
   - Different lighting state (night vs dawn) = new plate chained from the same anchor.
3. **One matching plate per shot** — attach only the angle whose geometry fits the shot, plus a plate for every visible sub-region (e.g., cabinet interior).
4. **Fixed verbatim geometry paragraph**: Pair the plate with a byte-identical 2–3 line spatial description repeated in every shot prompt (furniture left-to-right, main light source, who stands screen-left).
5. **Retire bad plates immediately `[CALIBRATED]`**: One mis-generated plate relocates every shot referencing it. Never try to override a bad plate with prose.
6. **Production-scoped filenames**: Always name assets `<piece>_env_window.png`, never generic `window.png`, so pickers cannot collide.

---

## 2. Character & Wardrobe Identity Ladder

- **Create per-project Flow Characters (`flow_character`)**: Characters are scoped **per project**, not account-wide. Keep a clean neutral-light portrait (`describe` or local `image`) + voice assignment.
- **Max 1 face-bearing reference per video generation `[CONSTRAINT]`**: Attaching two character entities (or an entity + a separate face portrait) triggers API/format errors.
  - **Two-person scene staging**: Entity-lock whoever carries the beat (close-up or main speaker). Carry the second person with a verbatim canon description + wardrobe token, angled in profile or partially turned away. Alternate entity locks across cuts.
- **Verbatim plain wardrobe token `[CALIBRATED]`**: Entity portraits lock faces, not clothing consistency. Repeat **one plain, unprinted garment token verbatim** in every prompt (`"the plain charcoal wool sweater"`, `"the olive canvas jacket, no logo"`). Any printed shirt/sign invents garbled text.
- **Use `outfit` parameter in `flow_generate`** when a character temporarily changes costume so the saved character look stops fighting the new outfit.
- **Avoid age-word policy triggers `[CONSTRAINT]`**: Prefer relational/adult descriptors (`"a researcher"`, `"his colleague"`, `"a veteran engineer"`) over age numerals when encountering false-positive refusals. Minors are refused outright.

---

## 3. Composited Approved Frame Pattern (Focal Props & Exact Start States)

Use whenever a shot needs **both** a specific character **and** a specific staged object/mechanism (Flow's direct composer allows `Frames` **OR** `Ingredients`, never both on the same video generation):

1. **Compose the approved still (0 credits)**: Use `flow_generate` with `type: "image"` (`Nano Banana 2.1` or `3`), passing `reference_images` for the character + location plate + prop sheet (up to 3 refs in `flow_generate`, or up to 10 via `flow_agent_images`).
2. **Human eye gate on the still**: Inspect the prop, hands, contacts, and text closely. A prop touching a table it is supposed to float above will animate *glued* to that table.
3. **Animate the approved still via `Frames` (`first_frame`)**: Set `type: "video"`, `first_frame: "<approved_still.png>"`, and **no** `reference_images` — the identity and prop geometry are already baked into the pixels.

---

## 4. Long-Take & Cut Continuity Matrix

| Goal | Tool / Parameter | Trade-off |
|---|---|---|
| One unbroken shot > 10s (up to 30–40s) | `flow_extend` (3–10s per step) | Seamless continuation inside the same tile; quoted & capped (`1 cr/s` 360p, `3 cr/s` 720p). Trim each extension carefully at joins if needed. |
| Invisible cut between separate clips | `chain_previous: true` or `first_frame: "<prev.mp4>"` | Opens on actual last frame of previous clip (`exact` I2V). Likeness comes from pixels, not entity tag. |
| Redo a middle shot cleanly | `first_frame: "<prev.mp4>"` + `last_frame: "<next.mp4>"` | Interpolates between adjacent clip boundaries so both cuts stay invisible. |
| Controlled transition between two planned moments | Generate both stills free → `first_frame` + `last_frame` | Predictable blocking and smooth morph/motion between stills. |
| Continue clip while keeping character avatar attached | `flow_continue` (`mode: "likeness"` or `"exact"`) | Agent-mode route; unquoted (`acknowledge_cost: true`). `"exact"` ignores attached entities; `"likeness"` gives approximate opening frame. |
| Color/sharpness mismatch on chained cut | `flow_assemble` `trims`: `soften_in: 1`, `saturation: X` | Smooths the sharpness pop and palette drift between last-frame I2V joins. |

---

## 5. Physics & Storytelling Traps to Avoid (Empirical)

Video models render some motions photorealistically and break others consistently:

- **Reliable motions (build scenes around these)**: Walking, running, riding straight; talking, looking, reaching, picking up a steady object, opening a door; weather/lighting transitions; slow camera moves.
- **High-defect beats (restage or cut)**:
  - Many small independent moving pieces (confetti, sparks, crashing crates, heavy splashes, flying debris).
  - Large crowds reacting simultaneously.
  - Thrown, falling, caught, or hand-to-hand passed props.
  - Vehicles executing sharp **turns** while the camera tracks ahead/beside (reads as sideways sliding — keep subject moving straight and change the *environment* around them instead!).
  - **Mid-clip location-change timestamps** (`"at 7s the alley opens onto the bay"`) → produces a **hard jump cut**! Name the destination environment from second 0 without a mid-clip timestamp, or make it two separate shots.
  - Readable background text/logos unless explicitly designed with `on_screen_text: true` and `Nano Banana 3` keyframes.

---

## 6. Empirical Failure Modes — Symptom → Root Cause → Fix

| Symptom | Root Cause | Fix |
|---|---|---|
| Hard jump cut mid-clip | Mid-clip timestamp introducing a new location | Describe the destination from second 0 with no transition time, or split into 2 shots |
| Reference silently ignored | Model selected **after** attaching refs (manual UI) | Always choose model first, then attach refs |
| Garbled burned-in subtitles | Omni auto-captions speech | Keep `flow-mcp`'s default `on_screen_text: false` (adds opening + closing no-text guard) |
| Rushed/cut-off spoken line | > ~2.5 spoken words/second `[CALIBRATED]` | Split dialogue across two clips; never truncate lines to cram into 8s |
| Speech delayed after cut | Beat opens on a static held face | Open on physical action or breath before the first syllable |
| A/V drift across assembled film | Clips concatenated at mixed FPS via ffmpeg concat **demuxer** | Always use `flow_assemble` or ffmpeg concat **filter** at constant FPS; verify video & audio lengths match within `0.1s` |
| Room tone under silent montage | Veo/Omni always generate audio `[CONSTRAINT]` | Strip with `-an` or set `clip_volume: 0` in `flow_assemble` |
| Background object morphs/grows mid-shot | Signal metrics cannot detect semantic morphing | **Always** generate and visually inspect the 1 fps contact sheet (`clip_qa.py --strip`) |
| Repeat failure across 3+ clips | Bad shared reference plate or broken prompt template | **Diff inputs** before rewriting prose; trial 1 clip first; cap re-rolls at **2** then restage |
| `flow_assets` missing titles or clicking fails | Flow `"What's new"` modal or non-English UI | Use `?hl=en` (`flow-mcp` enforces this automatically) and dismiss overlays (`closeWhatsNew`) |
| Two processes spend credits twice | Two `flow-mcp` instances racing on one Chrome tab | Keep one owner on port `8788` (`flow-mcp` auto-defers siblings to `RemoteCore`) |
| Locked-off talking head flagged "frozen" | Whole-frame motion median is too low for static framing | Gate talking heads on `speech_onset_s <= 1.6` and `face_motion_p10 > 0.15` via `clip_qa.py` |
| Best motion score is the hallucinated take | Invented/vanishing objects *increase* frame delta | Never trust motion score alone — always inspect contact sheet frames in order |
| `EXDEV: cross-device link not permitted` | `~/.flow-mcp/downloads` (`/`) → `FLOW_MCP_OUTPUT` (`<DATA_DISK>`) `renameSync` | Use `moveFile()` (`renameSync` + `EXDEV` `copyFileSync`/`unlinkSync` fallback) in `flow-mcp/src/flow.ts` (`LL-17`) |
| `createCharacter` crashes Flow Studio | Playwright `filechooser` 10 s timeout on Dec 2026 UI | Generate 0-credit `3:4` `Nano Banana 3` portraits directly under `_cast/` (`LL-19`) |
| Local `reference_images` upload stalls > 90 s | Dec 2026 Flow upload processing hang | Fall back to rich T2V with byte-identical geometry + character + wardrobe prose (`LL-19`) |
| `asset:<title>` picker timeout | `Asset list` listbox selector drift in Dec 2026 Flow UI | Use rich T2V fallback or verify updated selector before batching (`LL-19`) |
| Timeout at 720 s risks double-billing | Slow video finishes on Flow after client timeout | Query `flow_assets` (`kind: "video"`) before retrying; set `wait_jobs >= 840 s` (`LL-21`) |
| `No such filter: 'drawtext'` | Static `ffmpeg 7.0.2` omits `drawtext` (has `libass`) | Render title/credit cards & HUD via UTF-8 `.ass` (`PlayResX/Y`, BGR `&HAABBGGRR`) (`LL-22`) |
| Giant 4–8 line burned-in SRT subtitles | `libass` scales raw SRT `FontSize=18` vs implicit `PlayResY=288` + full-turn cues | Run `chunk_subtitles.py` (`<= 2` lines, `<= 42` chars/line, explicit `PlayResY=1080` `.ass`) (`LL-23`) |
