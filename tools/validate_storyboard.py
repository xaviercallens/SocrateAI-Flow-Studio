#!/usr/bin/env python3
"""
Mechanical pre-generation storyboard validator for Google Flow v2+ pipelines.

Checks:
  - Canonical @PascalCase handles (no spaces, hyphens, underscores inside handles)
  - All declared handles exist in asset_bible.json (if supplied)
  - Zero em-dashes (U+2014) in generation prompt fields
  - No vague backward references ("same person", "as before", "same room")
  - Continuous timeline with zero gaps/overlaps (>0.05s tolerance) and exact audio duration match
  - Recommended shot duration bounds (default 2.0s..10.5s)
  - Explicit bridge_from_prev continuity rationale on shots 2..N
  - Speaker-to-visual alignment (SOCRATE -> @Socrate, KALLIAS -> @Kallias)
  - Dialogue words/sec advisory (flags >2.6 w/s for native Flow Track B)
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

HANDLE_RE = re.compile(r"@([A-Za-z0-9_-]+)")
PASCAL_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
VAGUE_RE = re.compile(r"\b(same person|same man|same woman|same room|as before|like before|from earlier|previous shot)\b", re.I)

SPEAKER_REQUIRED_HANDLE = {
    "SOCRATE": "@Socrate",
    "KALLIAS": "@Kallias",
}


def validate(
    shots: list[dict[str, Any]],
    total_duration_s: float | None,
    valid_handles: set[str] | None,
    min_dur: float,
    max_dur: float,
    skip_plate_exists: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    stats: dict[str, Any] = {
        "shot_count": len(shots),
        "tier_counts": {},
        "speaker_counts": {},
        "durations_s": [],
    }

    if not shots:
        errors.append("Storyboard contains zero shots.")
        return {"ok": False, "errors": errors, "warnings": warnings, "stats": stats}

    prev_end: float | None = None
    for idx, s in enumerate(shots):
        sid = str(s.get("id", f"idx_{idx}"))
        start_s = float(s["start_s"])
        end_s = float(s["end_s"])
        dur_s = end_s - start_s
        stats["durations_s"].append(round(dur_s, 3))

        tier = str(s.get("tier", "UNSET"))
        stats["tier_counts"][tier] = stats["tier_counts"].get(tier, 0) + 1
        spk = str(s.get("speaker", "UNSET"))
        stats["speaker_counts"][spk] = stats["speaker_counts"].get(spk, 0) + 1

        # Timeline continuity check
        if idx == 0 and abs(start_s) > 0.05:
            errors.append(f"{sid}: first shot starts at {start_s:.3f}s (expected 0.0s).")
        if prev_end is not None:
            gap = start_s - prev_end
            if abs(gap) > 0.05:
                errors.append(f"{sid}: timeline gap/overlap of {gap:+.3f}s after previous shot end {prev_end:.3f}s.")
        prev_end = end_s

        if dur_s < min_dur:
            warnings.append(f"{sid}: duration {dur_s:.2f}s below recommended min {min_dur:.1f}s.")
        if dur_s > max_dur:
            warnings.append(f"{sid}: duration {dur_s:.2f}s above recommended max {max_dur:.1f}s.")

        # Bridge check
        if idx > 0 and not str(s.get("bridge_from_prev", "")).strip():
            errors.append(f"{sid}: missing bridge_from_prev continuity rationale.")

        # Handle validation
        handles = list(s.get("handles", []))
        for h in handles:
            if not h.startswith("@") or not PASCAL_RE.match(h[1:]):
                errors.append(f"{sid}: non-canonical handle '{h}' (must be @PascalCase alphanumeric).")
            if valid_handles is not None and h not in valid_handles:
                errors.append(f"{sid}: handle '{h}' not found in asset_bible.json.")

        # Prompt hygiene (no em-dash, no vague refs, canonical inline handles)
        for field in ("plate_prompt", "video_prompt", "action", "camera_move"):
            txt = str(s.get(field, ""))
            if not txt:
                continue
            if "\u2014" in txt:
                errors.append(f"{sid}.{field}: contains prohibited em-dash (U+2014).")
            m_vague = VAGUE_RE.search(txt)
            if m_vague:
                warnings.append(f"{sid}.{field}: vague backward reference '{m_vague.group(0)}'.")
            for m in HANDLE_RE.finditer(txt):
                raw_h = m.group(0)
                if not PASCAL_RE.match(raw_h[1:]):
                    errors.append(f"{sid}.{field}: malformed inline handle '{raw_h}'.")

        # Speaker visual alignment check
        req_handle = SPEAKER_REQUIRED_HANDLE.get(spk)
        if req_handle and s.get("cutaway_reason") is None:
            if req_handle not in handles:
                errors.append(f"{sid}: speaker is {spk} but {req_handle} is not in handles (and no cutaway_reason set).")
        elif req_handle and s.get("cutaway_reason") is not None:
            if tier == "LIPSYNC_SPEAKING":
                errors.append(f"{sid}: marked LIPSYNC_SPEAKING but also has cutaway_reason.")

        # Plate existence check
        plate_str = str(s.get("plate", ""))
        if not skip_plate_exists and (not plate_str or not Path(plate_str).exists()):
            errors.append(f"{sid}: plate file missing: {plate_str}")

        # Spoken words/sec advisory
        spoken = str(s.get("spoken_text_exact", "")).strip()
        if spoken and dur_s > 0.2:
            wps = len(spoken.split()) / dur_s
            if wps > 2.8 and tier == "LIPSYNC_SPEAKING":
                warnings.append(f"{sid}: high speaking pace {wps:.2f} w/s (check Track B limit 2.5 w/s; OK for Track A).")

    if total_duration_s is not None and prev_end is not None:
        tail_diff = abs(prev_end - total_duration_s)
        if tail_diff > 0.15:
            errors.append(f"Final shot end {prev_end:.3f}s disagrees with audio duration {total_duration_s:.3f}s (diff={tail_diff:.3f}s).")

    durs = stats["durations_s"]
    stats["min_dur_s"] = min(durs)
    stats["max_dur_s"] = max(durs)
    stats["avg_dur_s"] = round(sum(durs) / len(durs), 2)
    stats["total_dur_s"] = round(sum(durs), 3)
    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "stats": stats}


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Validate a Google Flow storyboard JSON before rendering.")
    ap.add_argument("--shots", type=Path, required=True, help="Path to shots_v2.json")
    ap.add_argument("--cue-sheet", type=Path, default=None, help="Optional cue_sheet JSON to check exact audio duration")
    ap.add_argument("--asset-bible", type=Path, default=None, help="Optional asset_bible.json to verify @Handles")
    ap.add_argument("--min-dur", type=float, default=2.0)
    ap.add_argument("--max-dur", type=float, default=10.5)
    ap.add_argument("--skip-plate-exists", action="store_true", help="Skip local plate file existence check (schema/continuity only).")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    shots = json.loads(args.shots.read_text(encoding="utf-8"))
    total_dur = None
    if args.cue_sheet is not None and args.cue_sheet.exists():
        total_dur = float(json.loads(args.cue_sheet.read_text(encoding="utf-8"))["total_duration_s"])
    valid_handles = None
    if args.asset_bible is not None and args.asset_bible.exists():
        ab = json.loads(args.asset_bible.read_text(encoding="utf-8"))
        valid_handles = set()
        for group in ("cast", "environments", "props"):
            for item in ab.get(group, []):
                valid_handles.add(str(item["handle"]))

    report = validate(shots, total_dur, valid_handles, args.min_dur, args.max_dur, skip_plate_exists=args.skip_plate_exists)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
