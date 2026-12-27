#!/usr/bin/env python3
"""
Split audio/cue_sheet.json speech turns into clean broadcast-grade 2-line French subtitles.

Outputs:
  - subs_broadcast.srt       (<=2 lines, <=42 chars/line by default)
  - subs_draft_480p.ass      (explicit PlayResX=854, PlayResY=480)
  - subs_final_1080p.ass     (explicit PlayResX=1920, PlayResY=1080)

Fixes LL-23 (libass scaling raw SRT FontSize=18 against implicit PlayResY=288).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


def format_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000.0)))
    hh, rem = divmod(ms, 3_600_000)
    mm, rem = divmod(rem, 60_000)
    ss, ms = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def format_ass_time(seconds: float) -> str:
    cs = max(0, int(round(seconds * 100.0)))
    hh, rem = divmod(cs, 360_000)
    mm, rem = divmod(rem, 6_000)
    ss, cs = divmod(rem, 100)
    return f"{hh}:{mm:02d}:{ss:02d}.{cs:02d}"


def wrap_words(text: str, max_chars: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for w in words:
        add_len = len(w) if not cur else len(w) + 1
        if cur and cur_len + add_len > max_chars:
            lines.append(" ".join(cur))
            cur = [w]
            cur_len = len(w)
        else:
            cur.append(w)
            cur_len += add_len
    if cur:
        lines.append(" ".join(cur))
    return lines


def split_into_cues(text: str, max_chars: int, max_lines: int) -> list[list[str]]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    # Prefer splitting at sentence boundaries first, then clauses if a sentence is still >2 lines
    sentences = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", clean) if s.strip()]
    units: list[str] = []
    for sent in sentences:
        if len(wrap_words(sent, max_chars)) <= max_lines:
            units.append(sent)
        else:
            clauses = [c.strip() for c in re.split(r"(?<=[;:,—])\s+", sent) if c.strip()]
            buf = ""
            for cl in clauses:
                cand = f"{buf} {cl}".strip() if buf else cl
                if len(wrap_words(cand, max_chars)) <= max_lines:
                    buf = cand
                else:
                    if buf:
                        units.append(buf)
                    if len(wrap_words(cl, max_chars)) <= max_lines:
                        buf = cl
                    else:
                        # Hard-pack words into max_lines chunks
                        wlines = wrap_words(cl, max_chars)
                        for i in range(0, len(wlines), max_lines):
                            units.append(" ".join(wlines[i : i + max_lines]))
                        buf = ""
            if buf:
                units.append(buf)

    # Merge adjacent tiny cues when they fit cleanly in <= max_lines
    merged: list[list[str]] = []
    for u in units:
        if merged:
            prev_text = " ".join(merged[-1])
            combined = f"{prev_text} {u}".strip()
            if len(prev_text) < max_chars and len(wrap_words(combined, max_chars)) <= max_lines:
                merged[-1] = wrap_words(combined, max_chars)
                continue
        merged.append(wrap_words(u, max_chars))
    return merged


def escape_ass_text(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def build_cues(
    cue_data: dict[str, Any],
    max_chars: int = 42,
    max_lines: int = 2,
    include_speaker: bool = False,
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for ev in cue_data.get("events", []):
        if ev.get("kind") != "SPEECH":
            continue
        start_s = float(ev["start_s"])
        end_s = float(ev["end_s"])
        dur_s = max(0.2, end_s - start_s)
        raw_text = str(ev.get("text", "")).strip()
        speaker = str(ev.get("speaker", "")).strip()
        if include_speaker and speaker:
            raw_text = f"{speaker} : {raw_text}"
        blocks = split_into_cues(raw_text, max_chars=max_chars, max_lines=max_lines)
        if not blocks:
            continue
        weights = [max(1, len(" ".join(b))) for b in blocks]
        total_w = float(sum(weights))
        cursor = start_s
        for idx, (lines, w) in enumerate(zip(blocks, weights)):
            if idx == len(blocks) - 1:
                cue_end = end_s
            else:
                share = dur_s * (w / total_w)
                cue_end = min(end_s - 0.05, cursor + max(0.75, share))
                if cue_end <= cursor + 0.1:
                    cue_end = min(end_s, cursor + dur_s / len(blocks))
            result.append({
                "start_s": round(cursor, 3),
                "end_s": round(cue_end, 3),
                "lines": lines,
                "speaker": speaker,
            })
            cursor = cue_end
    return result


def write_srt(cues: list[dict[str, Any]], out_path: Path) -> None:
    parts: list[str] = []
    for i, c in enumerate(cues, start=1):
        body = "\n".join(c["lines"])
        parts.append(f"{i}\n{format_srt_time(c['start_s'])} --> {format_srt_time(c['end_s'])}\n{body}")
    out_path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def write_ass(
    cues: list[dict[str, Any]],
    out_path: Path,
    width: int,
    height: int,
    fontsize: int,
    outline: float,
    shadow: float,
    margin_v: int,
    margin_lr: int,
    border_style: int = 1,
    bold: int = 0,
) -> None:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,{fontsize},&H00E8F3F8,&H00FFFFFF,&H00101010,&H80000000,{bold},0,0,0,100,100,0,0,{border_style},{outline:.1f},{shadow:.1f},2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines_out: list[str] = [header]
    for c in cues:
        txt = r"\N".join(escape_ass_text(ln) for ln in c["lines"])
        lines_out.append(
            f"Dialogue: 0,{format_ass_time(c['start_s'])},{format_ass_time(c['end_s'])},Default,,0,0,0,,{txt}"
        )
    out_path.write_text("\n".join(lines_out) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Chunk cue_sheet.json into 2-line broadcast SRT & ASS subtitles.")
    ap.add_argument("--project", type=Path, default=None, help="Project folder containing audio/cue_sheet.json (optional if --cue-sheet & --out-dir given)")
    ap.add_argument("--cue-sheet", type=Path, default=None, help="Explicit cue_sheet JSON path")
    ap.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults to <project>/final)")
    ap.add_argument("--max-chars", type=int, default=52, help="Max characters per subtitle line (default: 52)")
    ap.add_argument("--max-lines", type=int, default=2, help="Max lines per subtitle cue (default: 2)")
    ap.add_argument("--sub-bar-px-480", type=int, default=60, help="Bottom matte bar height at 480p (0 = overlay on scene)")
    ap.add_argument("--sub-bar-px-1080", type=int, default=120, help="Bottom matte bar height at 1080p (0 = overlay on scene)")
    ap.add_argument("--speaker-prefix", action="store_true", help="Prefix turns with speaker name")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    if args.cue_sheet is None and args.project is None:
        raise SystemExit("Provide either --project or --cue-sheet (with --out-dir).")
    cue_path = args.cue_sheet if args.cue_sheet is not None else args.project / "audio" / "cue_sheet.json"
    if args.out_dir is None and args.project is None:
        raise SystemExit("Provide --out-dir when --project is omitted.")
    out_dir = args.out_dir if args.out_dir is not None else args.project / "final"
    out_dir.mkdir(parents=True, exist_ok=True)

    cue_data = json.loads(cue_path.read_text(encoding="utf-8"))
    cues = build_cues(
        cue_data,
        max_chars=args.max_chars,
        max_lines=args.max_lines,
        include_speaker=args.speaker_prefix,
    )
    srt_path = out_dir / "subs_broadcast.srt"
    ass_480 = out_dir / "subs_draft_480p.ass"
    ass_1080 = out_dir / "subs_final_1080p.ass"

    write_srt(cues, srt_path)
    if args.sub_bar_px_480 > 0:
        write_ass(
            cues, ass_480, width=854, height=480 + args.sub_bar_px_480,
            fontsize=15, outline=0.6, shadow=0.0, margin_v=11, margin_lr=36,
        )
    else:
        write_ass(cues, ass_480, width=854, height=480, fontsize=19, outline=1.5, shadow=1.0, margin_v=20, margin_lr=36)
    if args.sub_bar_px_1080 > 0:
        write_ass(
            cues, ass_1080, width=1920, height=1080 + args.sub_bar_px_1080,
            fontsize=30, outline=1.0, shadow=0.0, margin_v=24, margin_lr=96,
        )
    else:
        write_ass(cues, ass_1080, width=1920, height=1080, fontsize=38, outline=2.2, shadow=1.2, margin_v=46, margin_lr=110)

    max_lines_seen = max((len(c["lines"]) for c in cues), default=0)
    max_chars_seen = max((len(ln) for c in cues for ln in c["lines"]), default=0)
    print(
        json.dumps(
            {
                "cues": len(cues),
                "max_lines_seen": max_lines_seen,
                "max_chars_seen": max_chars_seen,
                "srt": str(srt_path),
                "ass_480p": str(ass_480),
                "ass_1080p": str(ass_1080),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
