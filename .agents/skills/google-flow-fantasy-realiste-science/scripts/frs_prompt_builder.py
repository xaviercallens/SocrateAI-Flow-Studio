#!/usr/bin/env python3
"""
5-Block Veo 3.1 / Omni 1.2 Flash prompt builder & surgical retouch helper for `fantasyrealistescience`.

Follows Google Cloud Docs (Dec 2026), Google Cloud Blog Veo 3.1 5-block guide, and DeepMind Veo 3 guide:
  1. Bans plastic-skin buzzwords (`photorealistic`, `hyper-realistic`, `8K`) and injects concrete
     physical texture defects (`visible pores, fine facial hair, uneven skin texture, natural asymmetry`).
  2. Outputs the official 5-block structure:
     [Cinematography] + [Subject] + [Action (observable physical gesture)] + [Context] + [Style & Ambiance]
  3. Places audio cues in SEPARATE sentences (`SFX:` and `Ambient noise:`) to lock physical motion rhythm
     even when `no dialogue` is set for post-production replacement.
  4. Omits static lighting automatically in I2V (`--mode i2v`) unless `--moving-light` is supplied.
  5. Returns a negation-free `negative_prompt` field (nouns only, zero `no`/`don't`).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

STYLE_PATH = Path(__file__).resolve().parent.parent / "styles" / "fantasyrealistescience.json"
BANNED_RE = re.compile(r"\b(photorealistic|hyper[- ]?realistic|ultra[- ]?realistic|8k|4k|masterpiece|unreal\s+engine|octane\s+render)\b", re.I)


def load_style(path: Path | None = None) -> dict[str, Any]:
    target = path or STYLE_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def assert_no_buzzwords(*texts: str | None) -> None:
    for t in texts:
        if not t:
            continue
        m = BANNED_RE.search(t)
        if m:
            raise ValueError(
                f"Banned buzzword {m.group(0)!r} detected (causes artificial smooth skin). "
                "Describe concrete physical texture instead (e.g. visible pores, uneven skin texture, side light)."
            )


def build_prompt(
    *,
    scale: str,
    camera: str,
    subject: str = "",
    action: str,
    context: str = "",
    mode: str = "ingredients",
    human_closeup: bool = False,
    creature_detail: bool = False,
    lighting: str | None = None,
    moving_light: str | None = None,
    sfx: str | None = None,
    ambient: str | None = None,
    post_audio: bool = True,
    style: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = style or load_style()
    scales = cfg["visual_dna"]["scales"]
    if scale not in scales:
        raise ValueError(f"Unknown scale {scale!r}; choose from {sorted(scales)}")
    assert_no_buzzwords(camera, subject, action, context, lighting, moving_light, sfx, ambient)
    scale_cfg = scales[scale]

    # Block 1: Cinematography (single simple move + lens)
    b_cine = camera.strip().rstrip(".")

    # Block 2: Subject (with concrete physical/skin/creature cues instead of buzzwords)
    subj_bits: list[str] = []
    if subject.strip():
        subj_bits.append(subject.strip().rstrip("."))
    if human_closeup:
        subj_bits.append(cfg["visual_dna"]["skin_realism_cue"])
    if creature_detail:
        subj_bits.append(cfg["visual_dna"]["creature_realism_cue"])
    b_subj = ", ".join(subj_bits)

    # Block 3: Observable physical Action + Block 4: Context
    b_act_ctx = ". ".join(p.strip().rstrip(".") for p in (action, context) if p.strip())

    # Block 5: Style & Ambiance (I2V omits static lighting unless light moves)
    style_bits: list[str] = []
    if mode == "i2v":
        if moving_light:
            style_bits.append(moving_light.strip().rstrip("."))
    else:
        light_line = (lighting or scale_cfg["lighting_lock"]).strip().rstrip(".")
        style_bits.append(light_line)
        style_bits.append(cfg["visual_dna"]["core_style"].strip().rstrip("."))

    guards = cfg["prompt_guards"]
    if mode in ("ingredients", "image"):
        style_bits.append(guards["ingredients_suffix"])
    if post_audio and mode != "image":
        style_bits.append(guards["audio_suffix"])

    sentences: list[str] = [b_cine]
    if b_subj:
        sentences.append(b_subj)
    if b_act_ctx:
        sentences.append(b_act_ctx)
    if style_bits:
        sentences.append(", ".join(style_bits))

    # Separate audio sentences (Google Cloud Docs Dec 2026: lock physical motion rhythm!)
    if mode != "image":
        sfx_line = (sfx or scale_cfg["default_sfx"]).strip().rstrip(".")
        amb_line = (ambient or scale_cfg["default_ambient"]).strip().rstrip(".")
        sentences.append(f"SFX: {sfx_line}")
        sentences.append(f"Ambient noise: {amb_line}")
        if guards.get("unbroken_shot_suffix"):
            sentences.append(guards["unbroken_shot_suffix"])

    prompt = ". ".join(s.rstrip(".") for s in sentences if s.strip()) + "."
    assert_no_buzzwords(prompt)

    veo_rules = cfg["veo_3_1_rules"]
    return {
        "style": cfg["id"],
        "scale": scale,
        "mode": mode,
        "recommended_lens": scale_cfg["lens"],
        "recommended_duration_s": veo_rules["continuity_clip_duration_s"] if mode in ("ingredients", "i2v") else None,
        "recommended_fps": veo_rules["continuity_fps"] if mode != "image" else None,
        "prompt": prompt,
        "negative_prompt": veo_rules["negative_prompt"],
    }


def build_retouch(change: str, preserve: str, do_not_change: str) -> str:
    assert_no_buzzwords(change, preserve, do_not_change)
    return (
        f"Change: {change.strip()}\n"
        f"Preserve: {preserve.strip()}\n"
        f"Do not change: {do_not_change.strip()}\n"
        "no distortion, no morphing, keep identity"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="5-Block FantasyRealisteScience Veo 3.1 / Flow prompt & retouch builder.")
    ap.add_argument("--style-file", type=Path, default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_p = sub.add_parser("prompt", help="Build a 5-block Flow/Veo 3.1 prompt with separate SFX/Ambient sentences.")
    p_p.add_argument("--scale", required=True, choices=["real_rain", "real_attic", "aldenor", "lissage", "neon_science"])
    p_p.add_argument("--mode", default="ingredients", choices=["ingredients", "i2v", "image"])
    p_p.add_argument("--camera", required=True, help="Single simple camera move + lens (e.g. 'Static eye-level close-up, 50mm lens')")
    p_p.add_argument("--subject", default="", help="Subject description (2-3 immutable visual cues)")
    p_p.add_argument("--action", required=True, help="Observable physical gesture in present tense")
    p_p.add_argument("--context", default="", help="Physical environment anchor")
    p_p.add_argument("--human-closeup", action="store_true", help="Inject concrete skin defects (pores, fine facial hair, natural asymmetry)")
    p_p.add_argument("--creature-detail", action="store_true", help="Inject concrete fur/feather/claw organic cues")
    p_p.add_argument("--lighting", default=None, help="Verbatim scene lighting lock (non-I2V)")
    p_p.add_argument("--moving-light", default=None, help="Moving light only (used in I2V)")
    p_p.add_argument("--sfx", default=None, help="Override separate SFX: sentence")
    p_p.add_argument("--ambient", default=None, help="Override separate Ambient noise: sentence")
    p_p.add_argument("--keep-flow-dialogue", action="store_true", help="Omit 'no dialogue' guard")
    p_p.add_argument("--json", action="store_true")

    p_r = sub.add_parser("retouch", help="Build a 3-block Change -> Preserve -> Do not change retouch prompt.")
    p_r.add_argument("--change", required=True)
    p_r.add_argument("--preserve", required=True)
    p_r.add_argument("--do-not-change", required=True)

    sub.add_parser("show-style", help="Print the fantasyrealistescience JSON preset.")

    args = ap.parse_args()
    cfg = load_style(args.style_file)
    if args.cmd == "show-style":
        print(json.dumps(cfg, indent=2, ensure_ascii=False))
    elif args.cmd == "retouch":
        print(build_retouch(args.change, args.preserve, args.do_not_change))
    else:
        res = build_prompt(
            scale=args.scale,
            camera=args.camera,
            subject=args.subject,
            action=args.action,
            context=args.context,
            mode=args.mode,
            human_closeup=args.human_closeup,
            creature_detail=args.creature_detail,
            lighting=args.lighting,
            moving_light=args.moving_light,
            sfx=args.sfx,
            ambient=args.ambient,
            post_audio=not args.keep_flow_dialogue,
            style=cfg,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else f"{res['prompt']}\n\nNegative prompt: {res['negative_prompt']}")


if __name__ == "__main__":
    main()
