#!/usr/bin/env python3
"""
Time, Cost & Monthly Google AI Ultra Quota Estimator / Ledger for Google Flow.

Tracks:
  - Flow credits per model (Google AI Ultra: 25,000 cr/mo @ $199.99/mo + 50/day bonus, no rollover)
  - Pro-rata plan value USD + external API/GPU USD (Gemini TTS + GCP Spot T4 equivalent)
  - Empirical wall-clock time breakdown per pipeline phase
  - Live remaining quota sync via local Flow Studio API (POST /api/status, x-flow-token never printed)
  - Append-only monthly ledger at ~/.flow-mcp/quota_ledger.json (0600 permissions)

Usage:
  flow_quota_estimator.py init-history
  flow_quota_estimator.py status --live-sync
  flow_quota_estimator.py estimate --shots shots_v2.json --new-veo 10 --reroll-buffer 3 --lipsync-sec 68.5 --res 480p --cached-tts --live-sync
  flow_quota_estimator.py record --project Socrate_Kallias_v3 --credits 50 --tts-usd 0 --gpu-usd 0.17 --duration-min 95 --film-dur-s 191.79 --notes "..." --live-sync
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import json
import math
import os
import stat
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_LEDGER = Path.home() / ".flow-mcp" / "quota_ledger.json"
DEFAULT_TOKEN = Path.home() / ".flow-mcp" / "token"
DEFAULT_FLOW_URL = "http://127.0.0.1:8788"

PLAN_CONFIG: dict[str, Any] = {
    "plan_name": "Google AI Ultra",
    "monthly_credits": 25000,
    "monthly_price_usd": 199.99,
    "daily_bonus_credits": 50,
    "rollover": False,
}

MODEL_CREDITS: dict[str, int] = {
    "nano_banana_3": 0,
    "veo_3_1_lite_8s": 5,
    "omni_1_2_flash_360p_8s": 8,
    "omni_1_2_flash_720p_8s": 24,
    "veo_3_1_fast_8s": 20,
    "veo_3_1_quality_8s": 100,
}

EXTERNAL_RATES: dict[str, float] = {
    "gemini_tts_per_min_usd": 0.05,
    "gcp_t4_spot_per_hr_usd": 0.16,
}

# Empirical timings measured on Flow Dec 2026 UI + Tesla T4 LatentSync-1.5
TIME_RATES: dict[str, float] = {
    "plate_min": 0.45,
    "veo_lite_min": 1.80,
    "omni_360p_min": 2.10,
    "omni_720p_min": 2.60,
    "veo_fast_min": 2.40,
    "veo_quality_min": 4.00,
    "vidstab_per_clip_min": 0.18,
    "latentsync_min_per_sec": 0.95,  # ~57s compute per 1s of speaking video on T4
    "assemble_480p_min_per_film_min": 0.40,
    "assemble_1080p_min_per_film_min": 1.25,
    "drive_upload_480p_min": 0.25,
    "drive_upload_1080p_min": 1.20,
}

MODEL_TIME_KEY: dict[str, str] = {
    "nano_banana_3": "plate_min",
    "veo_3_1_lite_8s": "veo_lite_min",
    "omni_1_2_flash_360p_8s": "omni_360p_min",
    "omni_1_2_flash_720p_8s": "omni_720p_min",
    "veo_3_1_fast_8s": "veo_fast_min",
    "veo_3_1_quality_8s": "veo_quality_min",
}


def current_month_key() -> str:
    return dt.datetime.now().strftime("%Y-%m")


def days_remaining_in_month(month_key: str) -> int:
    year, month = (int(p) for p in month_key.split("-"))
    last_day = calendar.monthrange(year, month)[1]
    now = dt.datetime.now()
    if now.year == year and now.month == month:
        return max(1, last_day - now.day + 1)
    if (year, month) < (now.year, now.month):
        return 0
    return last_day


def fetch_live_flow_status(
    base_url: str = DEFAULT_FLOW_URL,
    token_path: Path = DEFAULT_TOKEN,
    timeout_s: int = 15,
) -> dict[str, Any] | None:
    """Query local Flow Studio /api/status silently without ever exposing the bearer token."""
    if not token_path.is_file():
        return None
    try:
        tok = token_path.read_text(encoding="utf-8").strip()
        if not tok:
            return None
        req = urllib.request.Request(
            f"{base_url.rstrip('/')}/api/status",
            data=b"{}",
            headers={"content-type": "application/json", "x-flow-token": tok},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        flow = payload.get("flow") or {}
        cr = flow.get("credits_remaining")
        return {
            "signed_in": bool(flow.get("signedIn")),
            "in_project": bool(flow.get("inProject")),
            "credits_remaining": int(cr) if isinstance(cr, (int, float)) else None,
            "composer": str(flow.get("composer") or ""),
            "checked_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        }
    except (OSError, ValueError, urllib.error.URLError, urllib.error.HTTPError):
        return None


def load_ledger(ledger_path: Path) -> dict[str, Any]:
    if not ledger_path.is_file():
        return {
            "schema_version": 1,
            "plan": dict(PLAN_CONFIG),
            "months": {},
            "last_live_status": None,
        }
    data = json.loads(ledger_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid ledger JSON at {ledger_path}")
    data.setdefault("schema_version", 1)
    data.setdefault("plan", dict(PLAN_CONFIG))
    data.setdefault("months", {})
    data.setdefault("last_live_status", None)
    return data


def save_ledger(ledger_path: Path, data: dict[str, Any]) -> None:
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = ledger_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(tmp_path, stat.S_IRUSR | stat.S_IWUSR)
    tmp_path.replace(ledger_path)
    os.chmod(ledger_path, stat.S_IRUSR | stat.S_IWUSR)


def load_shots_summary(shots_path: Path | None) -> dict[str, Any]:
    if shots_path is None:
        return {"shot_count": 0, "film_dur_s": 0.0, "speaking_shots": 0, "speaking_dur_s": 0.0}
    raw = json.loads(shots_path.read_text(encoding="utf-8"))
    shots: list[dict[str, Any]] = raw["shots"] if isinstance(raw, dict) and "shots" in raw else raw
    film_dur_s = 0.0
    speaking_shots = 0
    speaking_dur_s = 0.0
    for s in shots:
        st = float(s.get("start_s", 0.0))
        en = float(s.get("end_s", st))
        dur = max(0.0, en - st)
        film_dur_s = max(film_dur_s, en)
        if str(s.get("tier") or "") == "LIPSYNC_SPEAKING":
            speaking_shots += 1
            speaking_dur_s += dur
    if film_dur_s <= 0.0:
        film_dur_s = sum(float(s.get("duration_s", 0.0)) for s in shots)
    return {
        "shot_count": len(shots),
        "film_dur_s": round(film_dur_s, 3),
        "speaking_shots": speaking_shots,
        "speaking_dur_s": round(speaking_dur_s, 3),
    }


def compute_estimate(
    shots_info: dict[str, Any],
    new_veo: int,
    new_plates: int,
    model: str,
    lipsync_sec: float | None,
    res: str,
    cached_tts: bool,
    reroll_buffer: int,
    live_status: dict[str, Any] | None,
    ledger: dict[str, Any],
    month_key: str,
) -> dict[str, Any]:
    if model not in MODEL_CREDITS:
        raise ValueError(f"Unsupported model '{model}'. Choices: {sorted(MODEL_CREDITS)}")
    unit_cr = MODEL_CREDITS[model]
    base_credits = new_veo * unit_cr
    buffer_credits = reroll_buffer * unit_cr
    max_credits = base_credits + buffer_credits

    monthly_cap = int(PLAN_CONFIG["monthly_credits"])
    monthly_price = float(PLAN_CONFIG["monthly_price_usd"])
    daily_bonus = int(PLAN_CONFIG["daily_bonus_credits"])

    month_runs = ledger.get("months", {}).get(month_key, [])
    logged_spent = sum(int(r.get("credits", 0)) for r in month_runs)
    if live_status and live_status.get("credits_remaining") is not None:
        credits_remaining_now = int(live_status["credits_remaining"])
        balance_source = "live_api"
    else:
        credits_remaining_now = max(0, monthly_cap - logged_spent)
        balance_source = "ledger_estimate"

    pct_base = (base_credits / monthly_cap) * 100.0
    pct_max = (max_credits / monthly_cap) * 100.0
    pro_rata_base_usd = (base_credits / monthly_cap) * monthly_price
    pro_rata_max_usd = (max_credits / monthly_cap) * monthly_price

    film_dur_s = float(shots_info["film_dur_s"])
    film_dur_min = film_dur_s / 60.0
    eff_lipsync_sec = (
        float(lipsync_sec) if lipsync_sec is not None else float(shots_info["speaking_dur_s"])
    )

    tts_usd = 0.0 if cached_tts else round(film_dur_min * EXTERNAL_RATES["gemini_tts_per_min_usd"], 4)
    t4_compute_min = eff_lipsync_sec * TIME_RATES["latentsync_min_per_sec"]
    gpu_spot_equiv_usd = round((t4_compute_min / 60.0) * EXTERNAL_RATES["gcp_t4_spot_per_hr_usd"], 4)
    gpu_marginal_usd = 0.0

    # Empirical wall-clock breakdown (minutes)
    gen_unit_min = TIME_RATES[MODEL_TIME_KEY[model]]
    phase_times: dict[str, float] = {
        "plates_generation_min": round(new_plates * TIME_RATES["plate_min"], 2),
        "flow_video_generation_min": round(new_veo * gen_unit_min, 2),
        "flow_reroll_buffer_min": round(reroll_buffer * gen_unit_min, 2),
        "vidstab_stabilization_min": round((new_veo + 1) * TIME_RATES["vidstab_per_clip_min"], 2),
        "latentsync_t4_min": round(t4_compute_min, 2),
        "assembly_encode_min": round(
            max(0.5, film_dur_min * TIME_RATES[f"assemble_{res}_min_per_film_min"]), 2
        ),
        "drive_upload_min": round(TIME_RATES[f"drive_upload_{res}_min"], 2),
    }
    total_base_min = round(
        sum(v for k, v in phase_times.items() if k != "flow_reroll_buffer_min"), 2
    )
    total_max_min = round(total_base_min + phase_times["flow_reroll_buffer_min"], 2)

    rem_after_base = credits_remaining_now - base_credits
    rem_after_max = credits_remaining_now - max_credits
    films_left_base = math.floor(rem_after_base / base_credits) if base_credits > 0 and rem_after_base >= 0 else None
    films_left_max = math.floor(rem_after_max / max_credits) if max_credits > 0 and rem_after_max >= 0 else None

    return {
        "month": month_key,
        "plan": PLAN_CONFIG["plan_name"],
        "monthly_quota_credits": monthly_cap,
        "daily_bonus_credits": daily_bonus,
        "balance_source": balance_source,
        "credits_remaining_now": credits_remaining_now,
        "model": model,
        "unit_credits": unit_cr,
        "shots_info": shots_info,
        "new_plates": new_plates,
        "new_veo_clips": new_veo,
        "reroll_buffer_clips": reroll_buffer,
        "lipsync_sec": round(eff_lipsync_sec, 2),
        "resolution": res,
        "cached_tts": cached_tts,
        "credits": {
            "base": base_credits,
            "buffer": buffer_credits,
            "max_with_buffer": max_credits,
            "pct_monthly_base": round(pct_base, 3),
            "pct_monthly_max": round(pct_max, 3),
            "remaining_after_base": rem_after_base,
            "remaining_after_max": rem_after_max,
            "films_remaining_at_base_cost": films_left_base,
            "films_remaining_at_max_cost": films_left_max,
            "covered_by_daily_bonus": base_credits <= daily_bonus,
        },
        "usd": {
            "plan_pro_rata_base_usd": round(pro_rata_base_usd, 3),
            "plan_pro_rata_max_usd": round(pro_rata_max_usd, 3),
            "gemini_tts_usd": round(tts_usd, 4),
            "gcp_t4_marginal_usd": round(gpu_marginal_usd, 4),
            "gcp_t4_spot_equiv_usd": round(gpu_spot_equiv_usd, 4),
            "total_external_marginal_usd": round(tts_usd + gpu_marginal_usd, 4),
            "total_external_spot_equiv_usd": round(tts_usd + gpu_spot_equiv_usd, 4),
        },
        "time_minutes": {
            "breakdown": phase_times,
            "total_base_min": total_base_min,
            "total_max_with_buffer_min": total_max_min,
        },
    }


def compute_status(
    ledger: dict[str, Any],
    month_key: str,
    live_status: dict[str, Any] | None,
) -> dict[str, Any]:
    monthly_cap = int(PLAN_CONFIG["monthly_credits"])
    monthly_price = float(PLAN_CONFIG["monthly_price_usd"])
    runs: list[dict[str, Any]] = ledger.get("months", {}).get(month_key, [])
    logged_credits = sum(int(r.get("credits", 0)) for r in runs)
    logged_tts_usd = round(sum(float(r.get("tts_usd", 0.0)) for r in runs), 4)
    logged_gpu_usd = round(sum(float(r.get("gpu_usd", 0.0)) for r in runs), 4)
    logged_min = round(sum(float(r.get("duration_min", 0.0)) for r in runs), 2)

    if live_status and live_status.get("credits_remaining") is not None:
        rem = int(live_status["credits_remaining"])
        source = "live_api"
        checked_at = live_status.get("checked_at")
    elif ledger.get("last_live_status") and ledger["last_live_status"].get("credits_remaining") is not None:
        rem = int(ledger["last_live_status"]["credits_remaining"])
        source = "cached_live_status"
        checked_at = ledger["last_live_status"].get("checked_at")
    else:
        rem = max(0, monthly_cap - logged_credits)
        source = "ledger_estimate"
        checked_at = None

    days_left = days_remaining_in_month(month_key)
    sustainable_per_day = round(rem / days_left, 1) if days_left > 0 else float(rem)
    return {
        "month": month_key,
        "plan": PLAN_CONFIG["plan_name"],
        "monthly_price_usd": monthly_price,
        "monthly_credits": monthly_cap,
        "daily_bonus_credits": int(PLAN_CONFIG["daily_bonus_credits"]),
        "balance_source": source,
        "checked_at": checked_at,
        "credits_remaining": rem,
        "pct_remaining": round((rem / monthly_cap) * 100.0, 2),
        "credits_delta_from_cap": monthly_cap - rem,
        "pct_used_from_cap": round(((monthly_cap - rem) / monthly_cap) * 100.0, 2),
        "days_remaining_in_month": days_left,
        "sustainable_credits_per_day": sustainable_per_day,
        "estimated_films_remaining": {
            "v3_3min_living_50cr": rem // 50,
            "v3_3min_max_buffer_65cr": rem // 65,
            "full_5min_100cr": rem // 100,
        },
        "ledger_month_summary": {
            "run_count": len(runs),
            "logged_credits": logged_credits,
            "logged_tts_usd": logged_tts_usd,
            "logged_gpu_usd": logged_gpu_usd,
            "logged_duration_min": logged_min,
        },
        "runs": runs,
    }


def format_estimate_md(est: dict[str, Any]) -> str:
    cr = est["credits"]
    usd = est["usd"]
    tm = est["time_minutes"]
    bd = tm["breakdown"]
    si = est["shots_info"]
    lines = [
        f"### Flow Quota & Cost Estimate ({est['plan']} · {est['month']})",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Film / Storyboard | {si['shot_count']} shots · {si['film_dur_s']:.2f} s ({si['speaking_shots']} speaking, {est['lipsync_sec']:.2f} s lip-sync) |",
        f"| Model & Output | `{est['model']}` (`{est['unit_credits']}` cr/clip) · `{est['resolution']}` · TTS cached=`{est['cached_tts']}` |",
        f"| Live Balance (`{est['balance_source']}`) | **{est['credits_remaining_now']:,}** / {est['monthly_quota_credits']:,} cr (+{est['daily_bonus_credits']}/day bonus) |",
        f"| Run Cost (Base / Max Buffer) | **{cr['base']} cr** ({cr['pct_monthly_base']:.2f}%) / **{cr['max_with_buffer']} cr** ({cr['pct_monthly_max']:.2f}%) |",
        f"| Covered by Daily Free Bonus (50 cr) | `{cr['covered_by_daily_bonus']}` |",
        f"| Remaining After Run (Base / Max) | **{cr['remaining_after_base']:,} cr** / **{cr['remaining_after_max']:,} cr** |",
        f"| Similar Films Remaining This Month | **{cr['films_remaining_at_base_cost']}** (base) / **{cr['films_remaining_at_max_cost']}** (max) |",
        f"| Pro-Rata Plan Value (Base / Max) | `${usd['plan_pro_rata_base_usd']:.2f}` / `${usd['plan_pro_rata_max_usd']:.2f}` |",
        f"| External API + GPU (Marginal / Spot Equiv) | `${usd['total_external_marginal_usd']:.4f}` / `${usd['total_external_spot_equiv_usd']:.4f}` (TTS `${usd['gemini_tts_usd']:.4f}`, T4 equiv `${usd['gcp_t4_spot_equiv_usd']:.4f}`) |",
        f"| Est. Wall-Clock Time (Base / Max) | **{tm['total_base_min']:.1f} min** / **{tm['total_max_with_buffer_min']:.1f} min** |",
        "",
        "**Time Breakdown (min):** "
        f"plates `{bd['plates_generation_min']}` · "
        f"flow_video `{bd['flow_video_generation_min']}` (+buffer `{bd['flow_reroll_buffer_min']}`) · "
        f"vidstab `{bd['vidstab_stabilization_min']}` · "
        f"latentsync_t4 `{bd['latentsync_t4_min']}` · "
        f"assemble `{bd['assembly_encode_min']}` · "
        f"drive_upload `{bd['drive_upload_min']}`",
    ]
    return "\n".join(lines)


def format_status_md(st: dict[str, Any]) -> str:
    lm = st["ledger_month_summary"]
    rem_f = st["estimated_films_remaining"]
    lines = [
        f"### Google AI Ultra Monthly Quota Status ({st['month']})",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Plan | {st['plan']} (`${st['monthly_price_usd']:.2f}/mo`, {st['monthly_credits']:,} cr/mo, +{st['daily_bonus_credits']}/day bonus, no rollover) |",
        f"| Credits Remaining (`{st['balance_source']}`) | **{st['credits_remaining']:,}** / {st['monthly_credits']:,} (**{st['pct_remaining']:.2f}%** left) |",
        f"| Net Used vs Monthly Cap | **{st['credits_delta_from_cap']:,} cr** ({st['pct_used_from_cap']:.2f}%) |",
        f"| Logged Runs ({st['month']}) | {lm['run_count']} runs · `{lm['logged_credits']}` cr · TTS `${lm['logged_tts_usd']:.2f}` · T4 equiv `${lm['logged_gpu_usd']:.2f}` · `{lm['logged_duration_min']:.1f}` min |",
        f"| Days Left & Sustainable Pace | {st['days_remaining_in_month']} days · **{st['sustainable_credits_per_day']:.1f} cr/day** |",
        f"| Remaining Films This Month | `{rem_f['v3_3min_living_50cr']}` × 3-min v3 (50 cr) · `{rem_f['v3_3min_max_buffer_65cr']}` × v3 max (65 cr) · `{rem_f['full_5min_100cr']}` × 5-min (100 cr) |",
    ]
    if st["runs"]:
        lines += ["", "| Timestamp | Project | Credits | TTS USD | GPU USD | Wall Min | Film s | Notes |", "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |"]
        for r in st["runs"]:
            lines.append(
                f"| {r['timestamp']} | `{r['project']}` | {r['credits']} | ${r['tts_usd']:.2f} | ${r['gpu_usd']:.2f} | {r['duration_min']:.1f} | {r.get('film_dur_s', 0.0):.1f} | {r.get('notes', '')} |"
            )
    return "\n".join(lines)


def cmd_init_history(args: argparse.Namespace) -> None:
    ledger = load_ledger(args.ledger)
    month_key = "2026-12"
    runs = ledger["months"].setdefault(month_key, [])
    existing_projects = {r.get("project") for r in runs}
    seeds = [
        {
            "timestamp": "2026-12-26T16:30:00+01:00",
            "project": "Socrate_Kallias_Antiquite_v1",
            "credits": 103,
            "tts_usd": 0.38,
            "gpu_usd": 0.0,
            "duration_min": 235.0,
            "film_dur_s": 450.625,
            "notes": "v1 7m30s 1080p master (20 Flow clips, 103 cr; note daily bonus absorbed ~50 cr net)",
        },
        {
            "timestamp": "2026-12-26T19:15:00+01:00",
            "project": "Socrate_Kallias_v2_3min_draft",
            "credits": 0,
            "tts_usd": 0.0,
            "gpu_usd": 0.0,
            "duration_min": 6.0,
            "film_dur_s": 191.79,
            "notes": "v2 480p dry run (0 cr Nano Banana 3 plates + cached TTS + reused v1 clips)",
        },
        {
            "timestamp": "2026-12-26T21:40:00+01:00",
            "project": "Socrate_Kallias_v2_1_lipsync_stab",
            "credits": 0,
            "tts_usd": 0.0,
            "gpu_usd": 0.16,
            "duration_min": 72.0,
            "film_dur_s": 191.79,
            "notes": "v2.1 480p LatentSync-1.5 on static JPEG plates (13/13) + 2-pass vidstab + xfade",
        },
    ]
    added = 0
    for s in seeds:
        if s["project"] not in existing_projects:
            runs.append(s)
            added += 1
    if args.live_sync:
        live = fetch_live_flow_status(args.flow_url)
        if live:
            ledger["last_live_status"] = live
    save_ledger(args.ledger, ledger)
    print(f"Ledger initialized at {args.ledger} (added {added} historical entries for {month_key}).")


def cmd_estimate(args: argparse.Namespace) -> None:
    ledger = load_ledger(args.ledger)
    live = fetch_live_flow_status(args.flow_url) if args.live_sync else None
    if live:
        ledger["last_live_status"] = live
        save_ledger(args.ledger, ledger)
    shots_info = load_shots_summary(args.shots)
    est = compute_estimate(
        shots_info=shots_info,
        new_veo=args.new_veo,
        new_plates=args.new_plates,
        model=args.model,
        lipsync_sec=args.lipsync_sec,
        res=args.res,
        cached_tts=args.cached_tts,
        reroll_buffer=args.reroll_buffer,
        live_status=live or ledger.get("last_live_status"),
        ledger=ledger,
        month_key=args.month,
    )
    if args.json:
        print(json.dumps(est, indent=2, ensure_ascii=False))
    else:
        print(format_estimate_md(est))


def cmd_record(args: argparse.Namespace) -> None:
    ledger = load_ledger(args.ledger)
    month_key = args.month
    entry: dict[str, Any] = {
        "timestamp": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "project": args.project,
        "credits": int(args.credits),
        "tts_usd": round(float(args.tts_usd), 4),
        "gpu_usd": round(float(args.gpu_usd), 4),
        "duration_min": round(float(args.duration_min), 2),
        "film_dur_s": round(float(args.film_dur_s), 3),
        "notes": args.notes,
    }
    live = fetch_live_flow_status(args.flow_url) if args.live_sync else None
    if live:
        entry["credits_remaining_after"] = live.get("credits_remaining")
        ledger["last_live_status"] = live
    ledger["months"].setdefault(month_key, []).append(entry)
    save_ledger(args.ledger, ledger)
    st = compute_status(ledger, month_key, live)
    print(format_status_md(st))


def cmd_status(args: argparse.Namespace) -> None:
    ledger = load_ledger(args.ledger)
    live = fetch_live_flow_status(args.flow_url) if args.live_sync else None
    if live:
        ledger["last_live_status"] = live
        save_ledger(args.ledger, ledger)
    st = compute_status(ledger, args.month, live)
    if args.json:
        print(json.dumps(st, indent=2, ensure_ascii=False))
    else:
        print(format_status_md(st))


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Google Flow time, cost, and monthly Ultra quota estimator/ledger.")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER, help="Path to quota JSON ledger.")
    ap.add_argument("--flow-url", default=DEFAULT_FLOW_URL, help="Local Flow Studio base URL.")
    ap.add_argument("--month", default=current_month_key(), help="Billing month key (YYYY-MM).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-history", help="Seed verified Dec 2026 runs idempotently.")
    p_init.add_argument("--live-sync", action="store_true")
    p_init.set_defaults(func=cmd_init_history)

    p_est = sub.add_parser("estimate", help="Estimate credits, USD, wall-clock time, and remaining Ultra quota.")
    p_est.add_argument("--shots", type=Path, default=None, help="Path to shots JSON storyboard.")
    p_est.add_argument("--new-veo", type=int, default=0, help="Number of new Flow video clips to generate.")
    p_est.add_argument("--new-plates", type=int, default=0, help="Number of new 0-credit Nano Banana 3 plates.")
    p_est.add_argument("--model", choices=sorted(MODEL_CREDITS), default="veo_3_1_lite_8s")
    p_est.add_argument("--lipsync-sec", type=float, default=None, help="Override total speaking seconds for LatentSync.")
    p_est.add_argument("--res", choices=["480p", "1080p"], default="480p")
    p_est.add_argument("--cached-tts", action="store_true", help="Reuse cached TTS audio ($0 external TTS).")
    p_est.add_argument("--reroll-buffer", type=int, default=0, help="QA re-roll buffer clips.")
    p_est.add_argument("--live-sync", action="store_true", help="Query live Flow /api/status credits_remaining.")
    p_est.add_argument("--json", action="store_true")
    p_est.set_defaults(func=cmd_estimate)

    p_rec = sub.add_parser("record", help="Append a completed run to the monthly quota ledger.")
    p_rec.add_argument("--project", required=True)
    p_rec.add_argument("--credits", type=int, required=True)
    p_rec.add_argument("--tts-usd", type=float, default=0.0)
    p_rec.add_argument("--gpu-usd", type=float, default=0.0)
    p_rec.add_argument("--duration-min", type=float, required=True)
    p_rec.add_argument("--film-dur-s", type=float, default=0.0)
    p_rec.add_argument("--notes", default="")
    p_rec.add_argument("--live-sync", action="store_true")
    p_rec.set_defaults(func=cmd_record)

    p_st = sub.add_parser("status", help="Show monthly quota burn, live balance, and remaining headroom.")
    p_st.add_argument("--live-sync", action="store_true")
    p_st.add_argument("--json", action="store_true")
    p_st.set_defaults(func=cmd_status)
    return ap


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
