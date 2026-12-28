from __future__ import annotations

import json
import py_compile
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
EXAMPLE_DIR = REPO_ROOT / "examples" / "socrate-kallias-antiquity"

FORBIDDEN_PATTERNS = [
    r"/home/xavkal",
    r"/mnt/data",
    r"/mnt/disks",
    r"xavkal-svr2",
    r"socreateai-agora",
    r"gen-lang-client",
    r"017E36-",
    r"callensxavier",
    r"26c7f789",
    r"2f371959",
    r"0AMzlopK",
    r"1KNwgw",
    r"1H0VVO",
    r"1oBgLr",
    r"1foQ_r",
    r"1tKie6",
    r"10\.227\.",
    r"AIza[0-9A-Za-z_-]{10,}",
    r"gho_[0-9A-Za-z]{10,}",
    r"sk-[0-9A-Za-z_-]{10,}",
]


def test_all_tools_compile() -> None:
    py_files = sorted(TOOLS_DIR.glob("*.py"))
    assert len(py_files) >= 8
    for p in py_files:
        py_compile.compile(str(p), doraise=True)


def test_validate_example_storyboard() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "validate_storyboard.py"),
            "--shots", str(EXAMPLE_DIR / "shots_3min.example.json"),
            "--cue-sheet", str(EXAMPLE_DIR / "cue_sheet.example.json"),
            "--asset-bible", str(EXAMPLE_DIR / "asset_bible.example.json"),
            "--skip-plate-exists",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    assert data["ok"] is True
    assert data["errors"] == []


def test_quota_estimator_lifecycle(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.json"
    est_proc = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "flow_quota_estimator.py"),
            "--ledger", str(ledger),
            "estimate",
            "--shots", str(EXAMPLE_DIR / "shots_3min.example.json"),
            "--new-veo", "10",
            "--reroll-buffer", "3",
            "--lipsync-sec", "68.5",
            "--res", "480p",
            "--cached-tts",
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    est = json.loads(est_proc.stdout)
    assert est["credits"]["base"] == 50
    assert est["credits"]["max_with_buffer"] == 65
    assert est["credits"]["covered_by_daily_bonus"] is True
    assert est["usd"]["gemini_tts_usd"] == 0.0

    subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "flow_quota_estimator.py"),
            "--ledger", str(ledger),
            "record",
            "--project", "UnitTestFilm",
            "--credits", "55",
            "--tts-usd", "0.0",
            "--gpu-usd", "0.29",
            "--duration-min", "100.0",
            "--film-dur-s", "191.79",
            "--notes", "pytest run",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    st_proc = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "flow_quota_estimator.py"),
            "--ledger", str(ledger),
            "status",
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    st = json.loads(st_proc.stdout)
    assert st["ledger_month_summary"]["logged_credits"] == 55
    assert st["credits_remaining"] == 24945


def test_chunk_subtitles_outputs_two_line_broadcast(tmp_path: Path) -> None:
    subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "chunk_subtitles.py"),
            "--cue-sheet", str(EXAMPLE_DIR / "cue_sheet.example.json"),
            "--out-dir", str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    srt = tmp_path / "subs_broadcast.srt"
    ass_480 = tmp_path / "subs_draft_480p.ass"
    ass_1080 = tmp_path / "subs_final_1080p.ass"
    assert srt.is_file() and srt.stat().st_size > 100
    assert "PlayResY: 540" in ass_480.read_text(encoding="utf-8")
    assert "PlayResY: 1200" in ass_1080.read_text(encoding="utf-8")


def test_fantasyrealistescience_prompt_builder_and_retouch() -> None:
    style_json = REPO_ROOT / "styles" / "fantasyrealistescience.json"
    assert style_json.is_file()
    raw_style = style_json.read_text(encoding="utf-8")
    style_data = json.loads(raw_style)
    assert style_data["id"] == "fantasyrealistescience"
    assert "lyria4_prompts" in style_data["audio_dna"]
    # Verify banned buzzwords are absent from active style & Flow Studio templates
    assert "photorealistic" not in style_data["visual_dna"]["core_style"].lower()
    assert "photorealistic" not in (REPO_ROOT / "studio/studio/kids.html").read_text(encoding="utf-8").lower()
    assert "photorealistic" not in (REPO_ROOT / "studio/src/techniques.ts").read_text(encoding="utf-8").lower()
    # Verify negation-free negative_prompt in style JSON
    neg_prompt = style_data["veo_3_1_rules"]["negative_prompt"]
    assert not re.search(r"\b(no|not|don'?t|without)\b", neg_prompt, re.I)

    # 5-block Ingredients prompt includes skin defects + lighting + separated SFX/Ambient + keep identity + no dialogue
    p_ing = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "frs_prompt_builder.py"),
            "--style-file", str(style_json),
            "prompt",
            "--scale", "aldenor",
            "--mode", "ingredients",
            "--human-closeup",
            "--camera", "Static eye-level close-up, 50mm lens",
            "--subject", "12-year-old boy in green wool cloak",
            "--action", "raises both palms steadily toward the glowing crystal",
            "--context", "sunlit white-granite dome of Haute-Voute",
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    ing = json.loads(p_ing.stdout)
    assert "visible pores" in ing["prompt"].lower()
    assert "photorealistic" not in ing["prompt"].lower()
    assert "no distortion, no morphing, keep identity" in ing["prompt"].lower()
    assert "no dialogue" in ing["prompt"].lower()
    assert "sfx:" in ing["prompt"].lower() and "ambient noise:" in ing["prompt"].lower()
    assert "single continuous unbroken shot" in ing["prompt"].lower()
    assert "film grain" not in ing["prompt"].lower()
    assert ing["recommended_duration_s"] == 8 and ing["recommended_fps"] == 24

    # I2V prompt omits static lighting when moving_light is absent, keeps SFX/Ambient
    p_i2v = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "frs_prompt_builder.py"),
            "--style-file", str(style_json),
            "prompt",
            "--scale", "aldenor",
            "--mode", "i2v",
            "--camera", "Slow dolly in, 50mm lens",
            "--action", "presses the rustic wooden pencil onto cotton paper and draws a wide sweeping arc",
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    i2v = json.loads(p_i2v.stdout)
    assert "low golden alpine sunlight" not in i2v["prompt"].lower()
    assert "no dialogue" in i2v["prompt"].lower()
    assert "sfx:" in i2v["prompt"].lower()

    # Surgical 3-block retouch
    p_ret = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "frs_prompt_builder.py"),
            "--style-file", str(style_json),
            "retouch",
            "--change", "Intensifier les reflets néon cyan sur la veste",
            "--preserve", "Visage, pose et mouvement caméra",
            "--do-not-change", "Cadrage et décor arrière-plan",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Change:" in p_ret.stdout and "Preserve:" in p_ret.stdout and "Do not change:" in p_ret.stdout


def test_flow_neon_linter_passes_valid_and_catches_violations(tmp_path: Path) -> None:
    good = [
        {
            "id": "S01",
            "duration_s": 8,
            "fps": 24,
            "scene_group": "alley_night",
            "lighting_lock": "reflets néon cyan à gauche et magenta à droite sur le bitume",
            "ingredients": {"face": "char_face.jpg", "outfit": "char_outfit.jpg"},
            "stage": "draft",
            "model": "Veo 3.1 - Lite",
            "negative_prompt": "airbrushed skin, wall, frame, watermark",
            "prompt": "Slow dolly in, 50mm lens. Détective au visage marqué (visible pores, uneven skin texture, natural asymmetry) en imperméable sombre qui s'arrête net, épaules légèrement rentrées sous la pluie, reflets néon cyan à gauche et magenta à droite sur le bitume, no distortion, no morphing, keep identity, no dialogue. SFX: semelles mouillées sur le bitume. Ambient noise: pluie nocturne, léger bourdonnement néon.",
        },
        {
            "id": "S02",
            "duration_s": 8,
            "fps": 24,
            "first_frame": "S02_f0.jpg",
            "stage": "final",
            "model": "Veo 3.1 Quality",
            "resolution": "1080p",
            "prompt": "Static eye-level close-up, 50mm lens. Le détective lève le menton vers l'enseigne qui clignote, no dialogue. SFX: tissu mouillé qui frotte. Ambient noise: pluie nocturne régulière.",
        },
    ]
    good_p = tmp_path / "good.json"
    good_p.write_text(json.dumps(good), encoding="utf-8")
    r_ok = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "flow_neon_lint.py"),
            "--shots", str(good_p),
            "--retouch-text", "Change: add rain\nPreserve: face and pose\nDo not change: framing",
            "--negative-prompt", "airbrushed skin, plastic sheen, wall, frame",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    d_ok = json.loads(r_ok.stdout)
    assert d_ok["ok"] is True
    assert d_ok["shots"]["errors"] == []
    assert d_ok["shots"]["warnings"] == []

    bad = [
        {
            "id": "B01",
            "duration_s": 6,
            "model": "Veo 3.1 - Lite",
            "resolution": "1080p",
            "ingredients": ["single.jpg"],
            "negative_prompt": "no walls, don't show frames",
            "prompt": "Photorealistic 8K panning and zooming dolly in with film grain as a white veil sweeps while he is walking sadly then cuts to rooftop at 7s.",
        }
    ]
    bad_p = tmp_path / "bad.json"
    bad_p.write_text(json.dumps(bad), encoding="utf-8")
    r_bad = subprocess.run(
        [sys.executable, str(TOOLS_DIR / "flow_neon_lint.py"), "--shots", str(bad_p)],
        capture_output=True,
        text=True,
    )
    assert r_bad.returncode == 1
    d_bad = json.loads(r_bad.stdout)
    assert d_bad["ok"] is False
    errs = " | ".join(d_bad["shots"]["errors"])
    warns = " | ".join(d_bad["shots"]["warnings"])
    assert "duration_s=8" in errs
    assert "banned buzzword" in errs.lower()
    assert "conflicting stacked camera moves" in errs.lower()
    assert "negation word" in errs.lower()
    assert "abstract emotion" in warns.lower()
    assert "sfx:" in warns.lower()
    assert "film borders" in warns.lower()
    assert "white fabric sheet" in warns.lower()


def test_privacy_hygiene_zero_leaks() -> None:
    compiled = [re.compile(pat) for pat in FORBIDDEN_PATTERNS]
    skip_dirs = {".git", "node_modules", "dist", "__pycache__", ".pytest_cache"}
    text_exts = {".py", ".md", ".json", ".yml", ".yaml", ".sh", ".ts", ".mjs", ".js", ".html", ".toml", ".txt", ".cmd", ".command"}
    offenders: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path == Path(__file__).resolve():
            continue
        if path.suffix.lower() not in text_exts and path.name not in {"LICENSE", ".gitignore"}:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        for pat in compiled:
            if pat.search(content):
                offenders.append(f"{path.relative_to(REPO_ROOT)} matched {pat.pattern}")
    assert offenders == [], "Forbidden private/secret strings found:\n" + "\n".join(offenders)
