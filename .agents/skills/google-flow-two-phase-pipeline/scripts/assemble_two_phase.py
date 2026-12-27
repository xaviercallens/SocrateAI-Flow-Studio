#!/usr/bin/env python3
"""
Two-phase Google Flow video assembler:
  --phase draft : 0-credit 854x480 @ 24fps parallel dry run (with optional HUD + 2-line ASS subs)
  --phase final : 1920x1080 @ 24fps selective high-res final (segment-level ASS title cards,
                  zero-reencode -c:v copy concat CLEAN master, instant mov_text soft-subs,
                  optional single-pass hard-sub burn-in)

Reuses existing cached audio/cue_sheet.json, shots.json, plates/, and clips/.
Never uses drawtext (missing on static ffmpeg 7.0.2); uses libass ASS exclusively.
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

from chunk_subtitles import build_cues, format_ass_time, write_ass, write_srt

DEFAULT_FFMPEG = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or "ffmpeg"
DEFAULT_FFPROBE = os.environ.get("FFPROBE_BIN") or shutil.which("ffprobe") or "ffprobe"
FPS = 24


def probe_dur(ffprobe: str, path: Path) -> float:
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return float(out)


def find_audio_master(project: Path) -> Path:
    audio_dir = project / "audio"
    for candidate in sorted(audio_dir.glob("*master*48k.wav")) + sorted(audio_dir.glob("*.wav")):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"No mastered WAV found under {audio_dir}")


def ass_escape_path(path: Path) -> str:
    return str(path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def compute_timeline(
    cue_data: dict[str, Any],
    shots: list[dict[str, Any]],
    overrides: dict[str, float],
    min_shot_s: float,
    max_shot_s: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    total_dur = float(cue_data["total_duration_s"])
    # Explicit storyboard timestamps take precedence (zero keyword guessing!)
    if shots and all("start_s" in s and "end_s" in s for s in shots):
        schedule: list[dict[str, Any]] = []
        warnings: list[dict[str, Any]] = []
        for s in shots:
            start = float(s["start_s"])
            end = float(s["end_s"])
            dur = round(end - start, 3)
            schedule.append({**s, "start_s": round(start, 3), "end_s": round(end, 3), "dur_s": dur})
            if dur < min_shot_s:
                warnings.append({"id": s["id"], "dur_s": dur, "issue": f"TOO_SHORT (< {min_shot_s:.1f}s)"})
            elif dur > max_shot_s:
                warnings.append({"id": s["id"], "dur_s": dur, "issue": f"TOO_LONG (> {max_shot_s:.1f}s)"})
        return schedule, warnings

    events = [e for e in cue_data.get("events", []) if e.get("kind") == "SPEECH"]

    anchors: dict[str, float] = {}
    search_from = 0
    for s in shots:
        sid = str(s["id"])
        if sid in overrides:
            anchors[sid] = float(overrides[sid])
            continue
        if sid == shots[0]["id"]:
            anchors[sid] = 0.0
            continue
        found: float | None = None
        for idx in range(search_from, len(events)):
            txt = str(events[idx].get("text", "")).lower()
            if any(str(kw).lower() in txt for kw in s.get("match_keywords", [])):
                found = max(0.0, float(events[idx]["start_s"]) - 0.35)
                search_from = idx
                break
        if found is not None:
            anchors[sid] = found

    times: list[float] = []
    for i, s in enumerate(shots):
        sid = str(s["id"])
        if sid in anchors:
            t = anchors[sid]
            if sid not in overrides and times and t <= times[-1] + 4.0:
                t = times[-1] + 6.0
            times.append(min(t, total_dur - 2.0))
        else:
            prev_t = times[-1] if times else 0.0
            next_t = total_dur
            next_i = len(shots)
            for j in range(i + 1, len(shots)):
                if str(shots[j]["id"]) in anchors:
                    next_t = anchors[str(shots[j]["id"])]
                    next_i = j
                    break
            step = max(6.0, (next_t - prev_t) / (next_i - i + 1))
            times.append(min(prev_t + step, total_dur - 2.0))

    schedule: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    for i, s in enumerate(shots):
        start = times[i]
        end = times[i + 1] if i + 1 < len(shots) else total_dur
        if end - start < 2.0:
            end = min(total_dur, start + 2.0)
        dur = round(end - start, 3)
        entry = {**s, "start_s": round(start, 3), "end_s": round(end, 3), "dur_s": dur}
        schedule.append(entry)
        if dur < min_shot_s:
            warnings.append({"id": s["id"], "dur_s": dur, "issue": f"TOO_SHORT (< {min_shot_s:.1f}s)"})
        elif dur > max_shot_s:
            warnings.append({"id": s["id"], "dur_s": dur, "issue": f"TOO_LONG (> {max_shot_s:.1f}s)"})

    schedule[-1]["end_s"] = round(total_dur, 3)
    schedule[-1]["dur_s"] = round(total_dur - schedule[-1]["start_s"], 3)
    return schedule, warnings


def build_segment_ass(
    out_ass: Path,
    width: int,
    height: int,
    dur_s: float,
    is_first: bool,
    is_last: bool,
    title_main: str,
    title_sub: str,
    credit_main: str,
    credit_sub: str,
    hud_text: str | None,
) -> bool:
    events: list[str] = []
    scale = height / 1080.0
    if hud_text:
        fs = max(16, int(round(30 * scale)))
        pad = max(14, int(round(28 * scale)))
        events.append(
            f"Dialogue: 2,{format_ass_time(0.0)},{format_ass_time(dur_s)},Hud,,0,0,0,,"
            f"{{\\pos({pad},{pad})}}{hud_text}"
        )
    if is_first and title_main:
        t_end = min(dur_s - 0.2, 5.6)
        if t_end > 1.2:
            events.append(
                f"Dialogue: 1,{format_ass_time(0.6)},{format_ass_time(t_end)},TitleMain,,0,0,0,,"
                f"{{\\pos({width // 2},{int(height * 0.468)})\\fad(900,900)}}{title_main}"
            )
            if title_sub:
                events.append(
                    f"Dialogue: 1,{format_ass_time(1.0)},{format_ass_time(t_end)},TitleSub,,0,0,0,,"
                    f"{{\\pos({width // 2},{int(height * 0.542)})\\fad(900,900)}}{title_sub}"
                )
    if is_last and credit_main:
        c_st = max(0.0, dur_s - 6.0)
        c_end = max(c_st + 0.8, dur_s - 0.8)
        events.append(
            f"Dialogue: 1,{format_ass_time(c_st)},{format_ass_time(c_end)},CreditMain,,0,0,0,,"
            f"{{\\pos({width // 2},{int(height * 0.468)})\\fad(900,800)}}{credit_main}"
        )
        if credit_sub:
            events.append(
                f"Dialogue: 1,{format_ass_time(min(c_end - 0.4, c_st + 0.4))},{format_ass_time(c_end)},CreditSub,,0,0,0,,"
                f"{{\\pos({width // 2},{int(height * 0.532)})\\fad(800,800)}}{credit_sub}"
            )
    if not events:
        return False

    content = f"""[Script Info]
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
Style: CreditSub,DejaVu Serif,{max(16, int(round(34 * scale)))},&H008AC8E8,&H00FFFFFF,&H00101010,&H80000000,0,1,0,0,100,100,0,0,1,2,2,5,40,40,40,1
Style: Hud,DejaVu Sans,{max(11, int(round(20 * scale)))},&H00E8F3F8,&H00FFFFFF,&H00101010,&H88000000,0,0,0,0,100,100,0,0,3,3,0,7,8,8,8,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(events) + "\n"
    out_ass.write_text(content, encoding="utf-8")
    return True


def fmt_mmss(seconds: float) -> str:
    sec = max(0, int(round(seconds)))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def render_one_segment(
    index: int,
    total_shots: int,
    shot: dict[str, Any],
    plate: Path | None,
    clip: Path | None,
    tier: str,
    seg_out: Path,
    work_dir: Path,
    ffmpeg: str,
    ffprobe: str,
    width: int,
    height: int,
    kb_w: int,
    kb_h: int,
    preset: str,
    crf: int,
    threads: int,
    show_hud: bool,
    title_main: str,
    title_sub: str,
    credit_main: str,
    credit_sub: str,
    force: bool,
) -> tuple[str, float, str]:
    sid = str(shot["id"])
    dur_s = float(shot["dur_s"])
    frames = max(1, int(round(dur_s * FPS)))
    t0 = time.monotonic()

    use_clip = (tier == "HERO_VIDEO") and (clip is not None) and clip.exists()
    mode_label = "HERO_VIDEO" if use_clip else "STILL_KB"

    if seg_out.exists() and not force:
        return (sid, round(time.monotonic() - t0, 2), f"cached:{mode_label}")

    is_first = index == 0
    is_last = index == total_shots - 1
    if show_hud:
        spk = str(shot.get("speaker", "")).strip()
        lang = str(shot.get("language", "fr")).upper()
        handles_txt = " ".join(shot.get("handles", [])[:1])
        tag = f" {handles_txt} [{lang}]" if handles_txt else (f" {spk} [{lang}]" if spk else "")
        hud_text = f"{sid} · {fmt_mmss(shot['start_s'])}{tag} · {str(shot.get('tier', mode_label))}"
    else:
        hud_text = None

    overlay_parts: list[str] = []
    if is_first:
        overlay_parts.append("fade=t=in:st=0:d=1.2")
    if is_last:
        overlay_parts.append(f"fade=t=out:st={max(0.0, dur_s - 3.8):.2f}:d=3.4")

    with tempfile.TemporaryDirectory(dir=work_dir) as td:
        tdir = Path(td)
        ass_path = tdir / f"{sid}_overlay.ass"
        has_ass = build_segment_ass(
            ass_path, width, height, dur_s, is_first, is_last,
            title_main, title_sub, credit_main, credit_sub, hud_text,
        )
        if has_ass:
            overlay_parts.append(f"ass='{ass_escape_path(ass_path)}'")
        post_vf = ("," + ",".join(overlay_parts)) if overlay_parts else ""

        if not use_clip:
            if plate is None or not plate.exists():
                raise FileNotFoundError(f"No plate found for {sid} (required for {mode_label})")
            if index % 2 == 0:
                z_expr = f"1.0+0.075*(on/{frames})"
                x_expr = "(iw-iw/zoom)/2"
            else:
                z_expr = f"1.08-0.07*(on/{frames})"
                x_expr = f"(iw-iw/zoom)*0.45+(iw-iw/zoom)*0.1*(on/{frames})"
            vf = (
                f"scale={kb_w}:{kb_h}:force_original_aspect_ratio=increase,crop={kb_w}:{kb_h},"
                f"zoompan=z='{z_expr}':x='{x_expr}':y='(ih-ih/zoom)/2':d={frames}:s={width}x{height}:fps={FPS},"
                f"eq=contrast=1.03:saturation=1.02,format=yuv420p,setsar=1{post_vf}"
            )
            subprocess.run(
                [
                    ffmpeg, "-y", "-loglevel", "error", "-loop", "1", "-i", str(plate),
                    "-vf", vf, "-frames:v", str(frames), "-r", str(FPS),
                    "-threads", str(threads), "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                    "-pix_fmt", "yuv420p", "-an", str(seg_out),
                ],
                check=True,
            )
        else:
            assert clip is not None
            clip_dur = probe_dur(ffprobe, clip)
            if dur_s <= clip_dur * 1.18 or plate is None or not plate.exists():
                speed = max(0.84, min(1.0, clip_dur / max(0.1, dur_s))) if dur_s > clip_dur else 1.0
                pts = 1.0 / speed
                vf = (
                    f"setpts={pts:.4f}*PTS,"
                    f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
                    f"fps={FPS},eq=contrast=1.03:saturation=1.02,format=yuv420p,setsar=1{post_vf}"
                )
                subprocess.run(
                    [
                        ffmpeg, "-y", "-loglevel", "error", "-i", str(clip),
                        "-vf", vf, "-frames:v", str(frames), "-r", str(FPS),
                        "-threads", str(threads), "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                        "-pix_fmt", "yuv420p", "-an", str(seg_out),
                    ],
                    check=True,
                )
            else:
                xfade = 0.7
                kb_dur = dur_s - clip_dur + xfade
                kb_frames = max(1, int(round((kb_dur + 0.5) * FPS)))
                v_norm = tdir / "v.mp4"
                kb_norm = tdir / "kb.mp4"
                subprocess.run(
                    [
                        ffmpeg, "-y", "-loglevel", "error", "-i", str(clip),
                        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},fps={FPS},eq=contrast=1.03:saturation=1.02,format=yuv420p,setsar=1",
                        "-r", str(FPS), "-threads", str(threads), "-c:v", "libx264", "-preset", "ultrafast",
                        "-crf", "17", "-pix_fmt", "yuv420p", "-an", str(v_norm),
                    ],
                    check=True,
                )
                actual_v = probe_dur(ffprobe, v_norm)
                z_expr = f"1.0+0.06*(on/{kb_frames})" if index % 2 == 0 else f"1.07-0.06*(on/{kb_frames})"
                subprocess.run(
                    [
                        ffmpeg, "-y", "-loglevel", "error", "-loop", "1", "-i", str(plate),
                        "-vf", (
                            f"scale={kb_w}:{kb_h}:force_original_aspect_ratio=increase,crop={kb_w}:{kb_h},"
                            f"zoompan=z='{z_expr}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={kb_frames}:s={width}x{height}:fps={FPS},"
                            f"eq=contrast=1.03:saturation=1.02,format=yuv420p,setsar=1"
                        ),
                        "-frames:v", str(kb_frames), "-r", str(FPS),
                        "-threads", str(threads), "-c:v", "libx264", "-preset", "ultrafast",
                        "-crf", "17", "-pix_fmt", "yuv420p", "-an", str(kb_norm),
                    ],
                    check=True,
                )
                offset = max(0.2, actual_v - xfade)
                fc = f"[0:v][1:v]xfade=transition=fade:duration={xfade}:offset={offset:.3f},format=yuv420p{post_vf}[v]"
                subprocess.run(
                    [
                        ffmpeg, "-y", "-loglevel", "error", "-i", str(v_norm), "-i", str(kb_norm),
                        "-filter_complex", fc, "-map", "[v]", "-frames:v", str(frames), "-r", str(FPS),
                        "-threads", str(threads), "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                        "-pix_fmt", "yuv420p", "-an", str(seg_out),
                    ],
                    check=True,
                )

    return (sid, round(time.monotonic() - t0, 2), mode_label)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Two-phase parallel Google Flow assembler (480p dry-run -> 1080p final).")
    ap.add_argument("--project", type=Path, required=True, help="Project directory")
    ap.add_argument("--phase", choices=["draft", "final"], required=True, help="draft=480p 0-credit dry run; final=1080p")
    ap.add_argument("--workers", type=int, default=4, help="Parallel FFmpeg workers (default: 4)")
    ap.add_argument("--hud", action="store_true", help="Overlay subtle top-left shot ID/timing/tier HUD")
    ap.add_argument("--burn-subs", action="store_true", help="Burn 2-line ASS subtitles into output MP4")
    ap.add_argument("--soft-subs", action="store_true", help="Mux selectable mov_text subtitles (-c:v copy, ~2s)")
    ap.add_argument("--sub-bar-px", type=int, default=-1, help="Matte-black subtitle bar height below scene (-1=auto 60/120, 0=overlay)")
    ap.add_argument("--shots", type=Path, default=None, help="Explicit shots JSON path")
    ap.add_argument("--cue-sheet", type=Path, default=None, help="Explicit cue_sheet JSON path")
    ap.add_argument("--audio", type=Path, default=None, help="Explicit WAV/M4A audio master path")
    ap.add_argument("--out-dir", type=Path, default=None, help="Explicit output directory")
    ap.add_argument("--min-shot-s", type=float, default=10.0, help="Timeline audit min shot duration (s)")
    ap.add_argument("--max-shot-s", type=float, default=35.0, help="Timeline audit max shot duration (s)")
    ap.add_argument("--title-main", type=str, default="LE DIALOGUE RETROUVÉ")
    ap.add_argument("--title-sub", type=str, default="Kallias, ou de la corde tendue")
    ap.add_argument("--credit-main", type=str, default="SocrateAI Lab · Fiction à la manière de Platon")
    ap.add_argument("--credit-sub", type=str, default="Les cinquante et un zéros sont réels.")
    ap.add_argument("--force", action="store_true", help="Rebuild cached segments")
    ap.add_argument("--ffmpeg", type=str, default=DEFAULT_FFMPEG)
    ap.add_argument("--ffprobe", type=str, default=DEFAULT_FFPROBE)
    return ap.parse_args()


def main() -> None:
    t_start = time.monotonic()
    args = parse_args()
    proj = args.project.resolve()
    slug = proj.name

    cue_path = args.cue_sheet if args.cue_sheet is not None else proj / "audio" / "cue_sheet.json"
    shots_path = args.shots if args.shots is not None else proj / "shots.json"
    if not cue_path.is_absolute():
        cue_path = proj / cue_path
    if not shots_path.is_absolute():
        shots_path = proj / shots_path
    cue_data = json.loads(cue_path.read_text(encoding="utf-8"))
    shots = json.loads(shots_path.read_text(encoding="utf-8"))
    state = json.loads((proj / "pipeline_state.json").read_text(encoding="utf-8")) if (proj / "pipeline_state.json").exists() else {"plates": {}, "clips": {}}
    overrides_p = proj / "timeline_overrides.json"
    overrides = {str(k): float(v) for k, v in json.loads(overrides_p.read_text(encoding="utf-8")).items()} if overrides_p.exists() else {}
    tiers_p = proj / "shot_tiers.json"
    shot_tiers = {str(k): str(v) for k, v in json.loads(tiers_p.read_text(encoding="utf-8")).items()} if tiers_p.exists() else {}
    if args.audio is not None:
        audio_wav = args.audio if args.audio.is_absolute() else proj / args.audio
    else:
        audio_wav = find_audio_master(proj)

    schedule, warnings = compute_timeline(cue_data, shots, overrides, args.min_shot_s, args.max_shot_s)

    if args.phase == "draft":
        default_out = proj / "dry_run_480p"
        out_dir = (args.out_dir if args.out_dir.is_absolute() else proj / args.out_dir) if args.out_dir else default_out
        seg_dir = out_dir / "segs"
        width, height, kb_w, kb_h = 854, 480, 1280, 720
        sub_bar_px = 60 if args.sub_bar_px < 0 else args.sub_bar_px
        preset, crf, ab = "ultrafast", 24, "128k"
        clean_mp4 = out_dir / f"{slug}_DRAFT_480p_CLEAN.mp4"
        sub_mp4 = out_dir / f"{slug}_DRAFT_480p.mp4"
        soft_mp4 = out_dir / f"{slug}_DRAFT_480p_SOFTSUB.mp4"
        sheet_png = out_dir / "draft_overview_sheet.png"
    else:
        default_out = proj / "final_v2"
        out_dir = (args.out_dir if args.out_dir.is_absolute() else proj / args.out_dir) if args.out_dir else default_out
        seg_dir = proj / "segments_1080p_v2"
        width, height, kb_w, kb_h = 1920, 1080, 2560, 1440
        sub_bar_px = 120 if args.sub_bar_px < 0 else args.sub_bar_px
        preset, crf, ab = "fast", 18, "256k"
        clean_mp4 = out_dir / f"{slug}_1080p_CLEAN.mp4"
        sub_mp4 = out_dir / f"{slug}_1080p_SUB_FR.mp4"
        soft_mp4 = out_dir / f"{slug}_1080p_SOFTSUB.mp4"
        sheet_png = out_dir / "final_overview_sheet.png"

    out_dir.mkdir(parents=True, exist_ok=True)
    seg_dir.mkdir(parents=True, exist_ok=True)

    # Always write fresh 2-line broadcast subtitles into out_dir (small text BELOW the scene when sub_bar_px > 0)
    cues = build_cues(cue_data, max_chars=52 if sub_bar_px > 0 else 42, max_lines=2)
    srt_path = out_dir / "subs_broadcast.srt"
    ass_path = out_dir / ("subs_draft_480p.ass" if args.phase == "draft" else "subs_final_1080p.ass")
    write_srt(cues, srt_path)
    if args.phase == "draft":
        if sub_bar_px > 0:
            write_ass(cues, ass_path, width=width, height=height + sub_bar_px, fontsize=15, outline=0.6, shadow=0.0, margin_v=11, margin_lr=36)
        else:
            write_ass(cues, ass_path, width=width, height=height, fontsize=19, outline=1.5, shadow=1.0, margin_v=20, margin_lr=36)
    else:
        if sub_bar_px > 0:
            write_ass(cues, ass_path, width=width, height=height + sub_bar_px, fontsize=30, outline=1.0, shadow=0.0, margin_v=24, margin_lr=96)
        else:
            write_ass(cues, ass_path, width=width, height=height, fontsize=38, outline=2.2, shadow=1.2, margin_v=46, margin_lr=110)

    # Timeline Balance Gate audit
    audit = {
        "phase": args.phase,
        "total_duration_s": round(float(cue_data["total_duration_s"]), 3),
        "shot_count": len(schedule),
        "min_shot_s_threshold": args.min_shot_s,
        "max_shot_s_threshold": args.max_shot_s,
        "warnings": warnings,
        "timeline": [{"id": s["id"], "start_s": s["start_s"], "end_s": s["end_s"], "dur_s": s["dur_s"], "title": s.get("title", "")} for s in schedule],
    }
    audit_path = out_dir / "timeline_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if warnings:
        print(f"[TIMELINE AUDIT] {len(warnings)} warning(s):", flush=True)
        for w in warnings:
            print(f"  - {w['id']}: {w['dur_s']:.2f}s ({w['issue']})", flush=True)
    else:
        print("[TIMELINE AUDIT] OK — all shots balanced.", flush=True)

    # Phase 1 draft uses STILL_KB plates by default (0 Flow video credits!)
    def resolve_tier(sid: str) -> str:
        if sid in shot_tiers:
            return shot_tiers[sid]
        if args.phase == "draft":
            return "STILL_KB"
        return "HERO_VIDEO" if sid in state.get("clips", {}) else "STILL_KB"

    threads_per_worker = max(1, 8 // max(1, args.workers))
    tasks = []
    seg_files: list[Path] = []
    for i, s in enumerate(schedule):
        sid = str(s["id"])
        plate_str = str(s.get("plate") or state.get("plates", {}).get(sid, ""))
        plate_p = Path(plate_str) if plate_str else None
        if plate_p is not None and not plate_p.is_absolute():
            plate_p = proj / plate_p
        if plate_p is None or not plate_p.exists():
            guess = proj / "plates" / f"{sid}.jpeg"
            plate_p = guess if guess.exists() else None
        clip_info = state.get("clips", {}).get(sid)
        clip_p = Path(clip_info["path"]) if clip_info else None
        seg_out = seg_dir / f"{sid}.mp4"
        seg_files.append(seg_out)
        tasks.append((i, s, plate_p, clip_p, resolve_tier(sid), seg_out))

    print(f"[{args.phase.upper()}] Rendering {len(tasks)} segments ({width}x{height} @ {FPS}fps, workers={args.workers}, preset={preset})...", flush=True)
    t_seg = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = [
            pool.submit(
                render_one_segment,
                idx, len(tasks), shot, plate_p, clip_p, tier, seg_out, seg_dir,
                args.ffmpeg, args.ffprobe, width, height, kb_w, kb_h,
                preset, crf, threads_per_worker, args.hud,
                args.title_main, args.title_sub, args.credit_main, args.credit_sub,
                args.force,
            )
            for idx, shot, plate_p, clip_p, tier, seg_out in tasks
        ]
        for fut in concurrent.futures.as_completed(futs):
            sid, secs, mode = fut.result()
            print(f"  [SEG] {sid} ({mode}) done in {secs:.2f}s", flush=True)
    seg_elapsed = time.monotonic() - t_seg

    # Zero-reencode CLEAN master concat!
    concat_txt = seg_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p}'" for p in seg_files) + "\n", encoding="utf-8")
    t_mux = time.monotonic()
    audio_codec_args = (
        ["-c:a", "copy"]
        if audio_wav.suffix.lower() == ".m4a"
        else ["-c:a", "aac", "-b:a", ab, "-ar", "48000", "-ac", "2"]
    )
    subprocess.run(
        [
            args.ffmpeg, "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(audio_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            *audio_codec_args,
            "-movflags", "+faststart", "-shortest",
            str(clean_mp4),
        ],
        check=True,
    )
    clean_mux_s = time.monotonic() - t_mux

    outputs: dict[str, str] = {"clean_mp4": str(clean_mp4)}
    preview_src = clean_mp4

    if args.soft_subs:
        subprocess.run(
            [
                args.ffmpeg, "-y", "-loglevel", "error",
                "-i", str(clean_mp4), "-i", str(srt_path),
                "-map", "0:v:0", "-map", "0:a:0", "-map", "1:0",
                "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
                "-metadata:s:s:0", "language=fra",
                "-movflags", "+faststart",
                str(soft_mp4),
            ],
            check=True,
        )
        outputs["softsub_mp4"] = str(soft_mp4)

    burn_s = 0.0
    if args.burn_subs:
        t_burn = time.monotonic()
        burn_preset = "ultrafast" if args.phase == "draft" else "fast"
        burn_crf = 24 if args.phase == "draft" else 19
        sub_vf = (
            f"pad={width}:{height + sub_bar_px}:0:0:black,ass='{ass_escape_path(ass_path)}'"
            if sub_bar_px > 0
            else f"ass='{ass_escape_path(ass_path)}'"
        )
        subprocess.run(
            [
                args.ffmpeg, "-y", "-loglevel", "error",
                "-i", str(clean_mp4),
                "-vf", sub_vf,
                "-c:v", "libx264", "-preset", burn_preset, "-crf", str(burn_crf), "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-movflags", "+faststart",
                str(sub_mp4),
            ],
            check=True,
        )
        burn_s = time.monotonic() - t_burn
        outputs["burned_sub_mp4"] = str(sub_mp4)
        preview_src = sub_mp4

    # 24-frame 6x4 overview sheet
    final_dur = probe_dur(args.ffprobe, preview_src)
    fps_sheet = 24.0 / max(1.0, final_dur)
    subprocess.run(
        [
            args.ffmpeg, "-y", "-loglevel", "error",
            "-i", str(preview_src),
            "-vf", f"fps={fps_sheet:.5f},scale=384:-1,tile=6x4",
            "-frames:v", "1", str(sheet_png),
        ],
        check=True,
    )

    total_elapsed = time.monotonic() - t_start
    summary = {
        "phase": args.phase,
        "scene_resolution": f"{width}x{height}",
        "sub_bar_px": sub_bar_px if args.burn_subs else 0,
        "output_resolution": f"{width}x{height + (sub_bar_px if args.burn_subs else 0)}",
        "duration_s": round(final_dur, 3),
        "segments_elapsed_s": round(seg_elapsed, 2),
        "clean_concat_copy_s": round(clean_mux_s, 2),
        "burn_subs_s": round(burn_s, 2),
        "total_elapsed_s": round(total_elapsed, 2),
        "warnings_count": len(warnings),
        "audit_json": str(audit_path),
        "overview_sheet": str(sheet_png),
        "outputs": outputs,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
