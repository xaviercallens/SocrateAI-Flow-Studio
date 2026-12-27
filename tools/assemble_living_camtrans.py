#!/usr/bin/env python3
"""
Portable assembler for 100% Living Google Flow Motion + Camera-Motivated xfade Transitions.

Expects:
  - --shots <shots.json>        Storyboard array with id, start_s, end_s, speaker, tier
  - --cue-sheet <cue_sheet.json> Exact cue timings (incl. total_duration_s)
  - --audio <master.m4a|.wav>   Finalized broadcast audio master (stream-copied if .m4a)
  - --lipsync-dir <dir>         Per-shot lip-synced living MP4s named <shot_id>.mp4
  - --clips-dir <dir>           Directory of stabilized Flow clips mapped via --clip-map JSON
  - --clip-map <json>           Optional JSON mapping shot_id -> {"file": "path.mp4", "reverse": false}
  - --out-dir <dir>             Output directory

Transitions (exact frame-locked hierarchical 2-stage xfade, 0.000s cumulative drift):
  - act_breaks (JSON / default empty): fadeblack 20f (0.833s)
  - match_cuts: zoomin 12f (0.500s)
  - cutaway entry (speaking -> non-speaking): zoomin 8f (0.333s)
  - dialogue shot/reverse-shot (speaking -> speaking): hblur 5f (0.208s)
  - cutaway glide / return: hblur 6f-7f
  - calm VO bridges: fadeslow 10f (0.417s)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

try:
    from .chunk_subtitles import build_cues, format_ass_time, write_ass, write_srt
except ImportError:
    from chunk_subtitles import build_cues, format_ass_time, write_ass, write_srt  # type: ignore[no-redef]

FPS = 24


def find_bin(env_var: str, fallback: str) -> str:
    return os.environ.get(env_var) or shutil.which(fallback) or fallback


FFMPEG = find_bin("FFMPEG_BIN", "ffmpeg")
FFPROBE = find_bin("FFPROBE_BIN", "ffprobe")


def probe_dur(path: Path) -> float:
    return float(
        subprocess.check_output(
            [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            text=True,
        ).strip()
    )


def ass_escape_path(path: Path) -> str:
    return str(path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def choose_transition(
    curr_shot: dict[str, Any],
    next_shot: dict[str, Any],
    act_breaks: set[str],
    match_cuts: set[str],
) -> tuple[str, int]:
    cid = str(curr_shot["id"])
    nid = str(next_shot["id"])
    if cid in act_breaks:
        return ("fadeblack", 20)
    if f"{cid}->{nid}" in match_cuts:
        return ("zoomin", 12)
    c_spk = curr_shot.get("tier") == "LIPSYNC_SPEAKING"
    n_spk = next_shot.get("tier") == "LIPSYNC_SPEAKING"
    if c_spk and n_spk:
        return ("hblur", 5)
    if c_spk and not n_spk:
        return ("zoomin", 8)
    if not c_spk and n_spk:
        return ("hblur", 6)
    if curr_shot.get("speaker") == next_shot.get("speaker") and str(curr_shot.get("speaker")) != "VOIX OFF":
        return ("hblur", 7)
    return ("fadeslow", 10)


def render_clip_exact_frames(
    src_mp4: Path,
    out_mp4: Path,
    n_frames: int,
    width: int,
    height: int,
    preset: str,
    crf: int,
    threads: int,
    allow_slowmo: bool = True,
    reverse: bool = False,
) -> None:
    target_s = n_frames / FPS
    src_dur = probe_dur(src_mp4)
    rev_prefix = "reverse," if reverse else ""

    if src_dur >= target_s - 0.04:
        vf = (
            f"{rev_prefix}scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
            f"fps={FPS},format=yuv420p,setsar=1"
        )
    elif allow_slowmo and src_dur * 1.45 >= target_s:
        pts = (target_s + 0.08) / max(0.1, src_dur)
        vf = (
            f"{rev_prefix}setpts={pts:.5f}*PTS,"
            f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
            f"fps={FPS},format=yuv420p,setsar=1"
        )
    else:
        pad_s = max(0.1, target_s - src_dur + 0.25)
        vf = (
            f"{rev_prefix}scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
            f"fps={FPS},tpad=stop_mode=clone:stop_duration={pad_s:.3f},format=yuv420p,setsar=1"
        )

    subprocess.run(
        [
            FFMPEG, "-y", "-loglevel", "error", "-i", str(src_mp4),
            "-vf", vf, "-frames:v", str(n_frames), "-r", str(FPS),
            "-threads", str(threads), "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-an", str(out_mp4),
        ],
        check=True,
    )


def render_one_shot(
    shot: dict[str, Any],
    n_frames: int,
    seg_out: Path,
    width: int,
    height: int,
    preset: str,
    crf: int,
    threads: int,
    lipsync_dir: Path | None,
    clips_dir: Path,
    clip_map: dict[str, dict[str, Any]],
) -> tuple[str, float, str]:
    t0 = time.monotonic()
    sid = str(shot["id"])
    lip_mp4 = (lipsync_dir / f"{sid}.mp4") if lipsync_dir else None
    if shot.get("tier") == "LIPSYNC_SPEAKING" and lip_mp4 is not None and lip_mp4.is_file():
        render_clip_exact_frames(lip_mp4, seg_out, n_frames, width, height, preset, crf, threads, allow_slowmo=False)
        return (sid, round(time.monotonic() - t0, 2), "LIVING_LIPSYNC")

    spec = clip_map.get(sid)
    if spec:
        src = Path(spec["file"])
        if not src.is_absolute():
            src = clips_dir / src
        rev = bool(spec.get("reverse", False))
        if not src.is_file():
            raise FileNotFoundError(f"Clip not found for {sid}: {src}")
        render_clip_exact_frames(src, seg_out, n_frames, width, height, preset, crf, threads, allow_slowmo=True, reverse=rev)
        return (sid, round(time.monotonic() - t0, 2), f"{'REV' if rev else 'CLIP'}:{src.name}")

    candidate = clips_dir / f"{sid}.mp4"
    if candidate.is_file():
        render_clip_exact_frames(candidate, seg_out, n_frames, width, height, preset, crf, threads, allow_slowmo=True)
        return (sid, round(time.monotonic() - t0, 2), f"CLIP:{candidate.name}")
    raise FileNotFoundError(f"No video source mapped for shot {sid} in {clips_dir} or --clip-map.")


def xfade_chain(
    seg_paths: list[Path],
    base_frames: list[int],
    transitions: list[tuple[str, int]],
    out_mp4: Path,
    preset: str,
    crf: int,
) -> None:
    if len(seg_paths) == 1:
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(seg_paths[0]), "-c", "copy", str(out_mp4)], check=True)
        return
    inputs: list[str] = []
    for p in seg_paths:
        inputs += ["-i", str(p)]
    fc_parts: list[str] = []
    prev_lbl = "[0:v]"
    cum_frames = base_frames[0]
    for idx, (kind, d_frames) in enumerate(transitions):
        offset_s = cum_frames / FPS
        dur_s = d_frames / FPS
        out_lbl = f"[vx{idx}]" if idx < len(transitions) - 1 else "[vout]"
        fc_parts.append(
            f"{prev_lbl}[{idx + 1}:v]xfade=transition={kind}:duration={dur_s:.6f}:offset={offset_s:.6f}{out_lbl}"
        )
        prev_lbl = out_lbl
        cum_frames += base_frames[idx + 1]
    subprocess.run(
        [
            FFMPEG, "-y", "-loglevel", "error",
            *inputs,
            "-filter_complex", ";".join(fc_parts), "-map", "[vout]",
            "-r", str(FPS), "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-an", str(out_mp4),
        ],
        check=True,
    )


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Assemble living Flow clips with camera-motivated xfade transitions.")
    ap.add_argument("--shots", type=Path, required=True)
    ap.add_argument("--cue-sheet", type=Path, required=True)
    ap.add_argument("--audio", type=Path, required=True)
    ap.add_argument("--clips-dir", type=Path, required=True)
    ap.add_argument("--lipsync-dir", type=Path, default=None)
    ap.add_argument("--clip-map", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--out-name", type=str, default=None)
    ap.add_argument("--title", type=str, default="")
    ap.add_argument("--subtitle", type=str, default="")
    ap.add_argument("--credit", type=str, default="")
    ap.add_argument("--act-breaks", nargs="*", default=[])
    ap.add_argument("--match-cuts", nargs="*", default=[], help="Pairs like V2-23->V2-24")
    ap.add_argument("--res", choices=["480p", "1080p"], default="480p")
    ap.add_argument("--workers", type=int, default=4)
    return ap


def main() -> None:
    t_all = time.monotonic()
    args = build_parser().parse_args()
    width, height, sub_bar, sub_fs, sub_mv, preset, crf = (
        (854, 480, 60, 15, 11, "fast", 19)
        if args.res == "480p"
        else (1920, 1080, 120, 30, 24, "fast", 18)
    )
    out_name = args.out_name or f"living_camtrans_{args.res}.mp4"
    raw_shots = json.loads(args.shots.read_text(encoding="utf-8"))
    shots: list[dict[str, Any]] = raw_shots["shots"] if isinstance(raw_shots, dict) and "shots" in raw_shots else raw_shots
    cue_data = json.loads(args.cue_sheet.read_text(encoding="utf-8"))
    clip_map: dict[str, dict[str, Any]] = json.loads(args.clip_map.read_text(encoding="utf-8")) if args.clip_map else {}

    args.out_dir.mkdir(parents=True, exist_ok=True)
    seg_dir = args.out_dir / f"segs_{args.res}"
    seg_dir.mkdir(parents=True, exist_ok=True)

    total_dur = float(cue_data["total_duration_s"])
    n_shots = len(shots)
    boundaries = [0] + [int(round(float(shots[i]["start_s"]) * FPS)) for i in range(1, n_shots)] + [int(round(total_dur * FPS))]
    act_breaks = set(args.act_breaks)
    match_cuts = set(args.match_cuts)
    transitions = [choose_transition(shots[i], shots[i + 1], act_breaks, match_cuts) for i in range(n_shots - 1)]
    base_frames = [boundaries[i + 1] - boundaries[i] for i in range(n_shots)]
    render_frames = [base_frames[i] + (transitions[i][1] if i < n_shots - 1 else 0) for i in range(n_shots)]

    threads_w = max(1, (os.cpu_count() or 4) // max(1, args.workers))
    seg_paths = [seg_dir / f"{shots[i]['id']}.mp4" for i in range(n_shots)]
    modes: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [
            pool.submit(
                render_one_shot, shots[i], render_frames[i], seg_paths[i],
                width, height, preset, crf, threads_w, args.lipsync_dir, args.clips_dir, clip_map,
            )
            for i in range(n_shots)
        ]
        for fut in concurrent.futures.as_completed(futs):
            sid, secs, mode = fut.result()
            modes[sid] = mode
            print(f"  [SEG] {sid} ({mode}) -> {secs:.2f}s", flush=True)

    with tempfile.TemporaryDirectory(dir=args.out_dir) as td:
        tdir = Path(td)
        group_size = 5
        grp_paths: list[Path] = []
        grp_base_frames: list[int] = []
        grp_trans: list[tuple[str, int]] = []
        for g_idx, start_i in enumerate(range(0, n_shots, group_size)):
            end_i = min(n_shots, start_i + group_size)
            g_out = tdir / f"grp_{g_idx:02d}.mp4"
            xfade_chain(seg_paths[start_i:end_i], base_frames[start_i:end_i], transitions[start_i : end_i - 1], g_out, "fast", 16)
            grp_paths.append(g_out)
            grp_base_frames.append(sum(base_frames[start_i:end_i]))
            if end_i < n_shots:
                grp_trans.append(transitions[end_i - 1])

        joined_mp4 = tdir / "joined_xfade.mp4"
        xfade_chain(grp_paths, grp_base_frames, grp_trans, joined_mp4, "fast", 16)

        cues = build_cues(cue_data, max_chars=52, max_lines=2)
        write_srt(cues, args.out_dir / "subs_broadcast.srt")
        sub_ass = args.out_dir / f"subs_{args.res}.ass"
        write_ass(
            cues, sub_ass, width=width, height=height + sub_bar, fontsize=sub_fs,
            outline=0.6 if args.res == "480p" else 1.0, shadow=0.0,
            margin_v=sub_mv, margin_lr=36 if args.res == "480p" else 96,
        )

        vf_parts = [f"fade=t=in:st=0:d=1.0,fade=t=out:st={max(0.0, total_dur - 3.6):.2f}:d=3.2"]
        if args.title or args.credit:
            titles_ass = args.out_dir / f"titles_{args.res}.ass"
            scale = height / 1080.0
            c_st = max(0.0, total_dur - 6.0)
            c_end = max(c_st + 0.8, total_dur - 0.8)
            events = []
            if args.title:
                events.append(f"Dialogue: 1,{format_ass_time(0.5)},{format_ass_time(5.2)},TitleMain,,0,0,0,,{{\\pos({width // 2},{int(height * 0.468)})\\fad(800,800)}}{args.title}")
            if args.subtitle:
                events.append(f"Dialogue: 1,{format_ass_time(0.9)},{format_ass_time(5.2)},TitleSub,,0,0,0,,{{\\pos({width // 2},{int(height * 0.542)})\\fad(800,800)}}{args.subtitle}")
            if args.credit:
                events.append(f"Dialogue: 1,{format_ass_time(c_st)},{format_ass_time(c_end)},CreditMain,,0,0,0,,{{\\pos({width // 2},{int(height * 0.48)})\\fad(900,800)}}{args.credit}")
            titles_ass.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TitleMain,DejaVu Serif,{max(28, int(round(74 * scale)))},&H00C8E6F5,&H00FFFFFF,&H00101010,&H80000000,1,0,0,0,100,100,3,0,1,2,3,5,40,40,40,1
Style: TitleSub,DejaVu Serif,{max(18, int(round(40 * scale)))},&H008AC8E8,&H00FFFFFF,&H00101010,&H80000000,0,1,0,0,100,100,1,0,1,2,2,5,40,40,40,1
Style: CreditMain,DejaVu Serif,{max(20, int(round(44 * scale)))},&H00C8E6F5,&H00FFFFFF,&H00101010,&H80000000,1,0,0,0,100,100,1,0,1,2,2,5,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(events) + "\n", encoding="utf-8")
            vf_parts.append(f"ass='{ass_escape_path(titles_ass)}'")

        vf_parts.append(f"pad={width}:{height + sub_bar}:0:0:black")
        vf_parts.append(f"ass='{ass_escape_path(sub_ass)}'")

        final_mp4 = args.out_dir / out_name
        audio_args = ["-c:a", "copy"] if args.audio.suffix.lower() == ".m4a" else ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        subprocess.run(
            [
                FFMPEG, "-y", "-loglevel", "error",
                "-i", str(joined_mp4), "-i", str(args.audio),
                "-vf", ",".join(vf_parts),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-preset", "fast", "-crf", str(crf), "-pix_fmt", "yuv420p",
                *audio_args, "-movflags", "+faststart", "-shortest",
                str(final_mp4),
            ],
            check=True,
        )

    final_dur = probe_dur(final_mp4)
    receipt = {
        "final_mp4": str(final_mp4),
        "resolution": f"{width}x{height + sub_bar}",
        "duration_s": round(final_dur, 3),
        "audio_duration_s": total_dur,
        "size_mb": round(final_mp4.stat().st_size / 1e6, 2),
        "elapsed_s": round(time.monotonic() - t_all, 2),
        "shot_modes": modes,
        "transitions": {f"{shots[i]['id']}->{shots[i+1]['id']}": f"{transitions[i][0]}:{transitions[i][1]}f" for i in range(n_shots - 1)},
    }
    (args.out_dir / f"build_receipt_{args.res}.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
