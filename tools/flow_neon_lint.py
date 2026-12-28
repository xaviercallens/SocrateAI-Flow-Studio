#!/usr/bin/env python3
"""
Pre-flight linter for Gemini 4 Neon + Google Flow Agent (Dec 2026) + Veo 3.1 Realism Standards.

Checks:
  1. Buzzword ban (ERROR): rejects `photorealistic`, `hyper-realistic`, `8K`, `4K`, `masterpiece`,
     `unreal engine`, `octane render` (which cause smooth plastic AI skin).
  2. Observable physical gestures (WARNING): flags abstract emotional adverbs (`walking sadly`,
     `looking angrily`, `tristement`, etc.) and recommends observable body language.
  3. Single simple camera move (ERROR): catches stacked conflicting moves (e.g., pan + zoom + dolly).
  4. Clip duration & Veo 3.1 continuity lock (ERROR):
       - General atomic shot window: 4..8 s.
       - Veo 3.1 + Ingredients / Extend / 1080p / 4K strictly requires `duration_s == 8` (24 fps).
       - Native synced dialogue (`post_audio=false`) warns if `dialogue_dur_s > 4.0` or non-closeup.
  5. Negation-free `negative_prompt` validator (ERROR): forbids `no`, `not`, `don't`, `without`, `sans`, `pas de`.
  6. Separated audio rhythm cues (WARNING): encourages explicit `SFX:` and `Ambient noise:` sentences
     even when `no dialogue` is set for post-production replacement.
  7. Verbatim lighting lock per `scene_group` & I2V static-light redundancy warning.
  8. Split Ingredients + mandatory `no distortion, no morphing, keep identity` guard.
  9. 3-tier Flow model routing (`draft` -> Lite/360p, `adjust` -> Omni 720p/Fast, `final` -> Veo 3.1 Quality).
  10. 3-block surgical retouch validator (`Change:` -> `Preserve:` -> `Do not change:`).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

IDENTITY_GUARD = "no distortion, no morphing, keep identity"
MID_CLIP_JUMP_RE = re.compile(r"\b(at\s+\d+\s*s|after\s+\d+\s*seconds?|then\s+cuts?\s+to|puis\s+coupe\s+vers)\b", re.I)
BUZZWORD_RE = re.compile(r"\b(photorealistic|hyper[- ]?realistic|ultra[- ]?realistic|8k|4k|masterpiece|unreal\s+engine|octane\s+render)\b", re.I)
ABSTRACT_EMOTION_RE = re.compile(
    r"\b(walking\s+sadly|looks?\s+angrily|looking\s+angrily|smiling\s+happily|frowning\s+anxiously|crying\s+sadly|"
    r"marche\s+tristement|regarde\s+tristement|sourit\s+joyeusement)\b",
    re.I,
)
NEGATION_IN_NEG_RE = re.compile(r"\b(no|not|don'?t|do\s+not|without|never|sans|pas\s+de|ne\s+pas)\b", re.I)
FILM_BORDER_TRIGGER_RE = re.compile(r"\b(film\s+grain|35mm\s+film|film\s+stock)\b", re.I)
VEIL_CLOTH_TRIGGER_RE = re.compile(r"\b(white\s+veil|matte[- ]white\s+veil|voile\s+blanc)\b", re.I)
STATIC_LIGHT_RE = re.compile(r"\b(daylight|sunlight|2700k|6500k|overcast|tungsten|reflets?\s+n[eé]on|neon\s+glow|warm\s+lamp)\b", re.I)
MOVING_LIGHT_RE = re.compile(r"\b(flicker|clignot|flashing|lightning|[eé]clair|passing\s+through|travers[ea]\s+un\s+faisceau|strobe|sweeping\s+beam)\b", re.I)

CAMERA_MOVE_PATTERNS: dict[str, re.Pattern[str]] = {
    "pan": re.compile(r"\b(pan(?:ning|s)?|panoramique)\b", re.I),
    "zoom": re.compile(r"\b(zoom(?:s|ing)?|snap\s+zoom|crash\s+zoom)\b", re.I),
    "dolly": re.compile(r"\b(dolly(?:\s+in|\s+out)?|push[- ]?in|pull[- ]?back|travelling)\b", re.I),
    "orbit": re.compile(r"\b(orbit(?:ing|s)?\s*(?:360)?|arc\s+around)\b", re.I),
    "tilt": re.compile(r"\b(tilt(?:s|ing)?\s+(?:up|down))\b", re.I),
}
CLOSEUP_RE = re.compile(r"\b(close[- ]?up|medium\s+shot|medium\s+close|plan\s+rapproch[eé]|gros\s+plan)\b", re.I)

TIER_MODELS: dict[str, tuple[str, ...]] = {
    "draft": ("veo 3.1 - lite", "veo 3.1 lite", "360p"),
    "adjust": ("omni 1.2 flash", "720p", "fast"),
    "final": ("veo 3.1 quality", "veo 3.1 - quality"),
}


def lint_negative_prompt(neg: str) -> list[str]:
    errs: list[str] = []
    hits = sorted({m.group(0) for m in NEGATION_IN_NEG_RE.finditer(neg)})
    if hits:
        errs.append(
            f"negative_prompt contains negation word(s) {hits}; list excluded elements directly (e.g. 'wall, frame, airbrushed skin')"
        )
    return errs


def lint_retouch_text(text: str) -> dict[str, Any]:
    errors: list[str] = []
    for block in ("Change:", "Preserve:", "Do not change:"):
        if block.lower() not in text.lower():
            errors.append(f"Missing required retouch block '{block}'")
    for block in ("Change:", "Preserve:", "Do not change:"):
        m = re.search(rf"{re.escape(block)}\s*(.+)", text, re.I)
        if m is None or len(m.group(1).strip()) < 4:
            if f"Missing required retouch block '{block}'" not in errors:
                errors.append(f"Retouch block '{block}' is empty or too short")
    bz = sorted({m.group(0) for m in BUZZWORD_RE.finditer(text)})
    if bz:
        errors.append(f"Retouch prompt contains banned buzzword(s) {bz}")
    return {"ok": len(errors) == 0, "errors": errors}


def lint_shots(shots: list[dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    scene_lights: dict[str, tuple[str, str]] = {}

    for idx, s in enumerate(shots):
        sid = str(s.get("id") or f"S{idx+1:02d}")
        tier_kind = str(s.get("tier") or "HERO_VIDEO").upper()
        if tier_kind in ("STILL_KB", "CARD"):
            continue

        model = str(s.get("model") or "")
        model_l = model.lower()
        res = str(s.get("resolution") or "").lower()
        ingredients = s.get("ingredients") or s.get("reference_images") or []
        extend = bool(s.get("extend", False))
        dur = s.get("duration_s")

        # 1. Duration & Veo 3.1 8s @ 24fps continuity constraint
        needs_veo_8s = ("veo 3.1" in model_l) and (bool(ingredients) or extend or res in ("1080p", "4k"))
        if dur is not None:
            d = float(dur)
            if d < 4.0 or d > 8.0:
                errors.append(f"{sid}: duration_s={d} outside 4-8s atomic shot window")
            elif needs_veo_8s and abs(d - 8.0) > 1e-6:
                errors.append(
                    f"{sid}: Veo 3.1 with Ingredients/Extend/1080p/4K requires duration_s=8 (24 fps fixed), got {d}"
                )
        if s.get("fps") is not None and "veo 3.1" in model_l and int(s["fps"]) != 24:
            errors.append(f"{sid}: Veo 3.1 requires 24 fps fixed, got {s['fps']}")

        prompt = str(s.get("prompt") or "")
        if not prompt.strip():
            errors.append(f"{sid}: empty prompt")
            continue

        # 2. Buzzword ban (Google Dec 2026 realism rule)
        bz = sorted({m.group(0) for m in BUZZWORD_RE.finditer(prompt)})
        if bz:
            errors.append(
                f"{sid}: banned buzzword(s) {bz} detected; replace with concrete physical details (visible pores, uneven skin texture, side light)"
            )

        # 3. Observable physical gesture check & LL-36 empirical Veo 3.1 triggers
        emo = [m.group(0) for m in ABSTRACT_EMOTION_RE.finditer(prompt)]
        if emo:
            warnings.append(
                f"{sid}: abstract emotion phrasing {emo}; prefer observable physical gestures (e.g. 'shuffling with hunched shoulders')"
            )
        fb = [m.group(0) for m in FILM_BORDER_TRIGGER_RE.finditer(prompt)]
        if fb:
            warnings.append(
                f"{sid}: {fb} can trigger ragged film borders or mid-clip dissolves in Veo 3.1 (LL-36); use 'natural organic camera texture' instead"
            )
        vc = [m.group(0) for m in VEIL_CLOTH_TRIGGER_RE.finditer(prompt)]
        if vc:
            warnings.append(
                f"{sid}: {vc} can render a literal white fabric sheet in Veo 3.1 (LL-36); use 'smooth matte-white mist' or 'fog' instead"
            )

        # 4. Single simple camera move check (allow intentional dolly-zoom only when named 'dolly zoom')
        cam_hits = [k for k, pat in CAMERA_MOVE_PATTERNS.items() if pat.search(prompt)]
        if "dolly zoom" in prompt.lower() or "dolly-zoom" in prompt.lower():
            cam_hits = [k for k in cam_hits if k not in ("dolly", "zoom")] + ["dolly-zoom"]
        if len(cam_hits) >= 2:
            errors.append(
                f"{sid}: conflicting stacked camera moves {cam_hits}; keep ONE simple move (static eye-level, slow dolly in, orbit, or handheld follow)"
            )

        if MID_CLIP_JUMP_RE.search(prompt):
            errors.append(f"{sid}: mid-clip jump/timestamp detected; split into separate 4-8s shots")

        # 5. Post-audio vs native synced dialogue check
        post_audio = bool(s.get("post_audio", True))
        if post_audio:
            if "no dialogue" not in prompt.lower():
                errors.append(f"{sid}: missing 'no dialogue' guard (required when audio is mixed in post)")
        else:
            dlg_s = s.get("dialogue_dur_s")
            if dlg_s is not None and (float(dlg_s) < 2.0 or float(dlg_s) > 4.0):
                warnings.append(f"{sid}: native synced dialogue_dur_s={dlg_s}s; keep synced lines to 3-4s for best lip-sync")
            if not CLOSEUP_RE.search(prompt):
                warnings.append(f"{sid}: native synced dialogue works best in a static close-up or medium shot")

        # 6. Separated SFX: / Ambient noise: audio rhythm cues
        if "sfx:" not in prompt.lower() and "ambient noise:" not in prompt.lower():
            warnings.append(
                f"{sid}: add separate 'SFX:' and 'Ambient noise:' sentences to anchor physical scene rhythm even when replacing audio in post"
            )

        # 7. Negative prompt without negation words
        neg = s.get("negative_prompt")
        if isinstance(neg, str) and neg.strip():
            for nerr in lint_negative_prompt(neg):
                errors.append(f"{sid}: {nerr}")

        # 8. Ingredients vs I2V checks
        first_frame = s.get("first_frame")
        if ingredients:
            if IDENTITY_GUARD not in prompt.lower():
                errors.append(f"{sid}: Ingredients shot missing closing guard '{IDENTITY_GUARD}'")
            if isinstance(ingredients, dict):
                if "face" not in ingredients or "outfit" not in ingredients:
                    warnings.append(f"{sid}: consider splitting ingredients into separate 'face' and 'outfit' images")
            elif isinstance(ingredients, list) and len(ingredients) == 1:
                warnings.append(f"{sid}: single reference image attached; split face & outfit references for best identity lock")

        if first_frame:
            moving = bool(s.get("moving_light", False)) or bool(MOVING_LIGHT_RE.search(prompt))
            if not moving and STATIC_LIGHT_RE.search(prompt):
                warnings.append(
                    f"{sid}: I2V (first_frame) prompt re-describes static lighting; omit static light unless light moves"
                )
        else:
            group = s.get("scene_group")
            light = str(s.get("lighting_lock") or "").strip()
            if group and light:
                if group not in scene_lights:
                    scene_lights[group] = (sid, light)
                elif scene_lights[group][1] != light:
                    errors.append(
                        f"{sid}: lighting_lock differs from {scene_lights[group][0]} in scene_group '{group}' (must match verbatim)"
                    )
                if light.lower() not in prompt.lower():
                    warnings.append(f"{sid}: declared lighting_lock not found verbatim inside prompt")

        # 9. 3-tier model ladder check
        stage = str(s.get("stage") or "").lower()
        if stage in TIER_MODELS and model_l:
            if not any(tok in model_l for tok in TIER_MODELS[stage]):
                warnings.append(
                    f"{sid}: stage='{stage}' paired with model='{model}' (expected one of {TIER_MODELS[stage]})"
                )

    return {"ok": len(errors) == 0, "checked_shots": len(shots), "errors": errors, "warnings": warnings}


def main() -> None:
    ap = argparse.ArgumentParser(description="Lint Google Flow + Gemini 4 Neon + Veo 3.1 shot lists, negative prompts, and retouches.")
    ap.add_argument("--shots", type=Path, default=None)
    ap.add_argument("--retouch-file", type=Path, default=None)
    ap.add_argument("--retouch-text", type=str, default=None)
    ap.add_argument("--negative-prompt", type=str, default=None)
    args = ap.parse_args()

    if not any((args.shots, args.retouch_file, args.retouch_text, args.negative_prompt)):
        ap.error("Provide --shots, --retouch-file, --retouch-text, or --negative-prompt")

    out: dict[str, Any] = {"ok": True}
    if args.shots:
        raw = json.loads(args.shots.read_text(encoding="utf-8"))
        shots = raw["shots"] if isinstance(raw, dict) and "shots" in raw else raw
        res = lint_shots(shots)
        out["shots"] = res
        out["ok"] = out["ok"] and res["ok"]
    if args.retouch_file or args.retouch_text:
        txt = args.retouch_file.read_text(encoding="utf-8") if args.retouch_file else str(args.retouch_text)
        res_r = lint_retouch_text(txt)
        out["retouch"] = res_r
        out["ok"] = out["ok"] and res_r["ok"]
    if args.negative_prompt:
        nerrs = lint_negative_prompt(args.negative_prompt)
        out["negative_prompt"] = {"ok": len(nerrs) == 0, "errors": nerrs}
        out["ok"] = out["ok"] and (len(nerrs) == 0)

    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(0 if out["ok"] else 1)


if __name__ == "__main__":
    main()
