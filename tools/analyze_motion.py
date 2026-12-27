#!/usr/bin/env python3
"""
Quantitative motion & cut-boundary analyzer comparing two renders of the same storyboard.
Computes per-shot BODY_MOT (outer frame/background motion), MOUTH_MOT (central face motion),
and cut-boundary CUT_MAE using FFmpeg grayscale frames @ 4 fps (excluding lower subtitle bar).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

FFMPEG = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or "ffmpeg"
SAMPLE_W = 160
SAMPLE_H = 90
SAMPLE_FPS = 4


def decode_scene_gray(mp4: Path, scene_h: int = 480) -> list[bytes]:
    cmd = [
        FFMPEG, "-v", "error", "-i", str(mp4),
        "-vf", f"crop=iw:{scene_h}:0:0,fps={SAMPLE_FPS},scale={SAMPLE_W}:{SAMPLE_H},format=gray",
        "-f", "rawvideo", "-pix_fmt", "gray", "-",
    ]
    raw = subprocess.check_output(cmd)
    frame_sz = SAMPLE_W * SAMPLE_H
    n = len(raw) // frame_sz
    return [raw[i * frame_sz : (i + 1) * frame_sz] for i in range(n)]


def mean_abs_diff(f1: bytes, f2: bytes, x0: int, y0: int, x1: int, y1: int) -> float:
    total = 0
    cnt = 0
    for y in range(y0, y1):
        row = y * SAMPLE_W
        for x in range(x0, x1):
            total += abs(f1[row + x] - f2[row + x])
            cnt += 1
    return total / max(1, cnt)


def measure_video(mp4: Path, shots: list[dict[str, Any]], scene_h: int = 480) -> dict[str, dict[str, float]]:
    frames = decode_scene_gray(mp4, scene_h=scene_h)
    n_tot = len(frames)
    results: dict[str, dict[str, float]] = {}
    for idx, s in enumerate(shots):
        sid = str(s["id"])
        st_f = max(0, int(round(float(s["start_s"]) * SAMPLE_FPS)))
        en_f = min(n_tot - 1, int(round(float(s["end_s"]) * SAMPLE_FPS)))
        i0 = min(en_f, st_f + 1)
        i1 = max(i0, en_f - 1)
        body_diffs: list[float] = []
        mouth_diffs: list[float] = []
        for k in range(i0, i1):
            fa, fb = frames[k], frames[k + 1]
            mx0, my0, mx1, my1 = 56, 36, 104, 68
            m_sum = m_cnt = b_sum = b_cnt = 0
            for y in range(SAMPLE_H):
                row = y * SAMPLE_W
                in_y = my0 <= y < my1
                for x in range(SAMPLE_W):
                    d = abs(fa[row + x] - fb[row + x])
                    if in_y and mx0 <= x < mx1:
                        m_sum += d
                        m_cnt += 1
                    else:
                        b_sum += d
                        b_cnt += 1
            body_diffs.append(b_sum / max(1, b_cnt))
            mouth_diffs.append(m_sum / max(1, m_cnt))

        cut_mae = mean_abs_diff(frames[st_f - 1], frames[st_f], 0, 0, SAMPLE_W, SAMPLE_H) if idx > 0 and 0 < st_f < n_tot else 0.0
        results[sid] = {
            "body_mot": round(sum(body_diffs) / max(1, len(body_diffs)), 4),
            "mouth_mot": round(sum(mouth_diffs) / max(1, len(mouth_diffs)), 4),
            "cut_mae": round(cut_mae, 2),
        }
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description="Compare BODY_MOT, MOUTH_MOT, and CUT_MAE across two video renders.")
    ap.add_argument("--shots", type=Path, required=True)
    ap.add_argument("--baseline", type=Path, required=True)
    ap.add_argument("--candidate", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--scene-h", type=int, default=480)
    args = ap.parse_args()

    raw_shots = json.loads(args.shots.read_text(encoding="utf-8"))
    shots: list[dict[str, Any]] = raw_shots["shots"] if isinstance(raw_shots, dict) and "shots" in raw_shots else raw_shots
    m_base = measure_video(args.baseline, shots, scene_h=args.scene_h)
    m_cand = measure_video(args.candidate, shots, scene_h=args.scene_h)

    speaking_ids = [str(s["id"]) for s in shots if s.get("tier") == "LIPSYNC_SPEAKING"]
    spk_ids = speaking_ids or [str(s["id"]) for s in shots]
    base_body = sum(m_base[i]["body_mot"] for i in spk_ids) / len(spk_ids)
    cand_body = sum(m_cand[i]["body_mot"] for i in spk_ids) / len(spk_ids)

    report = {
        "baseline": args.baseline.name,
        "candidate": args.candidate.name,
        "summary": {
            "speaking_avg_body_mot_baseline": round(base_body, 4),
            "speaking_avg_body_mot_candidate": round(cand_body, 4),
            "speaking_body_mot_gain_x": round(cand_body / max(1e-4, base_body), 1),
            "all_shots_avg_body_mot_baseline": round(sum(v["body_mot"] for v in m_base.values()) / len(m_base), 4),
            "all_shots_avg_body_mot_candidate": round(sum(v["body_mot"] for v in m_cand.values()) / len(m_cand), 4),
            "max_cut_mae_baseline": round(max(v["cut_mae"] for v in m_base.values()), 2),
            "max_cut_mae_candidate": round(max(v["cut_mae"] for v in m_cand.values()), 2),
        },
        "per_shot": {
            str(s["id"]): {
                "speaker": s.get("speaker"),
                "tier": s.get("tier"),
                "baseline": m_base[str(s["id"])],
                "candidate": m_cand[str(s["id"])],
            }
            for s in shots
        },
    }
    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
