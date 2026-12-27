# Photorealistic Cinematography & Prompting Guide (Google Flow: Omni 1.2 Flash & Veo 3.1)

Synthesized from Google Flow documentation, ISC-licensed `GTAI-1/flow-mcp` (`techniques.ts` / `playbook.ts`), and MIT-licensed `crisng95/flowkit` (`fk-camera-guide.md`, `fk-sound-design.md`) and `ffroliva/gflow-cli` empirical calibrations.

---

## 1. Official 5-Block Veo 3.1 / Omni Realism Formula (Google Cloud Dec 2026)

**Golden Rule**: **Ban generic buzzwords** (`photorealistic`, `hyper-realistic`, `8K`, `4K`, `masterpiece`, `unreal engine`, `octane render`) — they trigger airbrushed, artificial plastic skin and glossy CGI sheen. Instead, describe **concrete physical imperfections** (`visible pores, fine facial hair, uneven skin texture, natural asymmetry, directional side light, subtle organic film grain`) and **observable physical gestures** (`shuffling with hunched shoulders` instead of abstract `walking sadly`).

Structure every prompt cleanly in Google's official **5 blocks** (`Cinematography + Subject + Action + Context + Style & Ambiance`) plus **separate audio sentences** (`SFX:` and `Ambient noise:`):

1. **Cinematography**: Concrete framing (`static eye-level close-up` or `medium shot` for most credible human faces), lens (`35mm`/`50mm`/`85mm`), and **ONE simple camera move** (`static eye-level`, `slow dolly in`, `orbit`, or `handheld follow` — never stack pan + zoom + dolly).
2. **Subject**: Locked identity/wardrobe (2–3 immutable cues or split face/outfit `Ingredients`) + concrete skin/material defects (`visible pores, fine facial hair, uneven skin texture, natural asymmetry`, `creased worn leather`).
3. **Action**: One observable physical gesture in the present tense suited to clip length (`8 s @ 24 fps` fixed on Veo 3.1 whenever using Ingredients, Extend, or 1080p/4K; keep synced dialogue to `3–4 s` in close-up/medium shot).
4. **Context**: Physical left-to-right environment layout, weather, and grounded background motion.
5. **Style & Ambiance**: Verbatim directional lighting locked on the same side of frame (omit static lighting in I2V unless light moves) + `no distortion, no morphing, keep identity` (Ingredients) + `no dialogue` (if mixing audio in post).
6. **Separated Audio Sentences**: Always write `SFX: ...` and `Ambient noise: ...` as standalone sentences even when replacing audio in post — Veo generates native audio by default and diegetic sound cues lock physical motion timing.

> **Negation-Free Negative Prompts (Google Cloud Docs Dec 2026)**: In dedicated negative-prompt fields, list excluded elements directly without negation words (`wall, frame, airbrushed skin, smooth plastic skin, glossy CGI, watermark, subtitle text` — NEVER `no walls` or `don't show walls`).
> Official refs: [Google Cloud Docs (Dec 2026)](https://docs.cloud.google.com/gemini/platform/models/video/video-gen-prompt-guide) · [Google Cloud Blog Veo 3.1 Guide](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1) · [Google DeepMind Veo 3 Guide](https://deepmind.google/models/veo/prompt-guide/).

### Example Prompt (Photorealistic Dialogue Scene)
> Medium close-up shot on an 85mm lens, shallow depth of field with soft natural bokeh. A tired marine engineer wearing a plain dark navy canvas jacket wipes rain from his brow beside the glass railing of a wet research vessel deck at blue hour. In the first second he exhales visibly into the cold air, then looks off-frame to the right and says in a steady, low voice: "The sensor array is holding." Behind him, from left to right, are a weathered orange lifeboat davit, a glowing tungsten cabin porthole, and misty dark swells under overcast slate clouds. Cold cyan twilight illuminates one side of his face while warm tungsten spill from the porthole rims his jacket shoulder and catches raindrops on his skin. Natural 35mm film grain and authentic motion blur. The camera holds a subtle handheld documentary drift with minimal reframing. Audio: steady ocean wind, rain pattering on canvas and steel deck plates, low distant diesel hull rumble. No dialogue overlap, no music.

---

## 2. Lens & Optical Physics Reference

| Lens / Optics | Use For | Natural Realism Cues |
|---|---|---|
| **18mm–24mm wide** | Establishing landscapes, tight interiors, epic scale | Deep depth of field, slight barrel perspective, strong foreground parallax |
| **35mm classic cinema** | Natural documentary, two-shots, walk-and-talks | Balanced perspective, gentle natural vignette, organic motion blur |
| **50mm standard** | Neutral human eye framing, intimate medium shots | True-to-life proportions, clean subject separation at f/2.0 |
| **85mm portrait telephoto** | Dialogue close-ups, emotional beats, product macros | Compressed background, creamy f/1.8 bokeh, sharp eyelight |
| **Anamorphic** | Widescreen cinema (`16:9`), night streets, sci-fi realism | Subtle horizontal oval bokeh, restrained practical-light streak flare |

---

## 3. Lighting & Surface Realism Checklist

Never write `"bright lighting"` or `"cinematic lighting"` alone. Specify:
- **Key light source & angle**: e.g., `overcast skylight from frame left`, `low golden-hour sun raking across brick from behind`, `sodium-vapor streetlamp casting long soft shadows`.
- **Color contrast**: e.g., `cool overcast cyan fill against warm 2700K tungsten practical lamps`.
- **Material interaction**:
  - Skin: `visible pores, fine vellus hair, natural sheen, subsurface scattering at ears` (counters AI "plastic skin").
  - Wet/hard surfaces: `specular highlights on rain-slick asphalt`, `condensation beading on brushed aluminum`.
  - Fabrics & matte materials: `diffuse light scattering across heavy woven wool`, `creased worn leather`.
  - Air: `subtle atmospheric haze`, `steam rising against backlight`, `sea spray softening distant horizon`.

---

## 4. Camera Movement Library (One Move Per Shot!)

Two conflicting camera instructions fight each other and cause warped geometry. Always put **one** move in its own sentence (also callable via `flow_generate`'s `technique` field — see `flow_techniques`):

| Category | Move / `technique` ID | Director's Instruction |
|---|---|---|
| **Static / Realism** | `static` | `Locked-off static camera on a tripod, no camera movement, no cuts, a single framing for the whole shot.` |
| **Documentary** | `handheld` | `Handheld documentary camera with subtle natural breathing shake and tiny reframing, observational feel.` |
| **Intimacy / Reveal** | Slow dolly in / `pull-back-reveal` | `The camera slowly dollies forward toward the subject.` / `The camera pulls straight back from a close-up to a wide shot, revealing the scale of the surroundings.` |
| **Parallax** | `lateral-track` | `The camera tracks sideways parallel to the subject at a steady pace, foreground elements sliding past for parallax.` |
| **Scale / Vertical** | `crane-up` / `top-down` | `The camera cranes smoothly upward from eye level to a high angle, opening the scene from above.` |
| **Drama** | `dolly-zoom` / `orbit-360` | `Dolly zoom: the camera tracks backward while zooming in so the subject stays constant while the background stretches.` |
| **Momentum** | `fpv-flythrough` / `speed-ramp` | `FPV drone shot flying fast and low in a single continuous take.` / `One continuous shot with a speed ramp: slow motion, fast burst, slow motion again.` |
| **Product** | `hero-rotation`, `levitation`, `macro-bokeh`, `turntable`, `inner-glow` | Requires 1 clean product reference image (`reference_images`). Keeps label/geometry unchanged. |

---

## 5. Native Audio Prompting & Dialogue Pacing

Veo 3.1 and Omni 1.2 Flash **always** generate audio synchronously — there is no silent generation mode. Direct the soundscape explicitly at the end of the prompt:

- **Dialogue pacing budget (`CALIBRATED`)**: Keep spoken lines at **≤ 2.5 words/second** (~18–20 words in an 8s clip, ~24–25 words in a 10s clip). Rushing past 2.5 w/s truncates final syllables.
- **Open on action, not a held face**: Starting on a static stare delays speech onset past 1.5s.
- **Match picture to spoken line**: If a character says `"Look at the harbor!"` or `"It's steep!"`, describe the harbor or steep slope **from the camera's side** at that moment — video models do not infer visual staging from dialogue text.
- **Silent montage clips**: Strip invented room tone at assembly time with `-an` (or `clip_volume: 0` in `flow_assemble`).
- **Sound strata syntax**:
  - `Ambience:` distant acoustic space (wind, rain, harbor bells, low room hum).
  - `SFX:` discrete action-bound sounds (boot crunch on gravel, ceramic cup set down, door latch click).
  - `Dialogue:` name the speaker + vocal register + exact quoted words.

---

## 6. 4-Layer Audio Architecture & EBU R128 Mastering

When assembling multi-clip realistic films locally (or via `flow_assemble`):

| Layer | Source | Target Gain / Balance |
|---|---|---|
| **1. Dialogue / Narration** | Native Veo/Omni dialogue, `flow_narrate` (Kokoro/Gemini TTS) | Center/mono clarity, foreground (`1.3–1.5`) |
| **2. Physical Foley & SFX** | Native Veo/Omni SFX | `0.6–0.8` when no speech, ducked beneath speech |
| **3. Ambience / Room Tone** | Native ambience or field bed | `0.2–0.3` under voice (match levels across cuts!) |
| **4. Score / Sub-Bass** | Music bed (`music_curve` + `duck_music: true`) | Duck `-12 dB to -15 dB` during spoken lines |

**Broadcast / YouTube / Spotify Mastering Target**:
- Integrated loudness: **`-14.0 LUFS`** (`loudness: -14` in `flow_assemble` or FFmpeg `loudnorm=I=-14:LRA=7:TP=-1.0`)
- True peak ceiling: **`-1.0 dBTP`**
- Loudness range: **`7–10 LU`**
- Audio codec: AAC `192–256 kbps`, `48 kHz`

```bash
# Quick two-stage sidechain ducking + EBU R128 loudness normalization
ffmpeg -y -i video_with_ambience.mp4 -i narration.m4a \
  -filter_complex "[0:a]volume=0.25[bg];[1:a]volume=1.35,apad[fg];[bg][fg]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-14:LRA=7:TP=-1.0[aout]" \
  -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 256k -ar 48000 mastered.mp4
```

*(Note: For avoiding plastic AI aesthetics, default negative descriptors to keep in mind when editing or using Gemini API: `cgi, 3d render, video game engine, plastic skin, morphing geometry, distorted hands, extra fingers, hyper-saturated colors, subtitles, watermark, text overlay`.)*
