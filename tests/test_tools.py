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
