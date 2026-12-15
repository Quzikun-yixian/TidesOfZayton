#!/usr/bin/env python3
"""Assemble the captured shots into a 30 s scenic film and mux the ambient track."""
from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "work" / "video_frames"
COMPOSED = ROOT / "work" / "video_final"
W, H = 1920, 1080
FPS = 30
SHOT_FRAMES = 160
OVERLAP = 12
STEP = SHOT_FRAMES - OVERLAP  # 148
TOTAL = 6 * STEP + OVERLAP     # 900 frames = 30.0 s

TITLE_IN = 0.45
TITLE_FULL = 0.95
TITLE_OUT = 2.45
TITLE_OUT_END = 3.15


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def title_alpha(t: float) -> float:
    if t < TITLE_IN or t > TITLE_OUT_END:
        return 0.0
    if t < TITLE_FULL:
        return smoothstep((t - TITLE_IN) / (TITLE_FULL - TITLE_IN))
    if t <= TITLE_OUT:
        return 1.0
    return 1.0 - smoothstep((t - TITLE_OUT) / (TITLE_OUT_END - TITLE_OUT))


def active_frames(f: int):
    """Return [(shot_index, local_frame, weight), ...] for a final frame."""
    active = []
    for i in range(6):
        start = STEP * i
        local = f - start
        if 0 <= local < SHOT_FRAMES:
            active.append((i, local, start))
    if len(active) == 1:
        i, local, _ = active[0]
        return [(i, local, 1.0)]
    # overlap: the later-starting shot fades in
    (i0, l0, s0), (i1, l1, s1) = active
    w = smoothstep((l1 + 0.5) / OVERLAP)
    return [(i0, l0, 1.0 - w), (i1, l1, w)]


def compose(only=None):
    COMPOSED.mkdir(parents=True, exist_ok=True)
    title = Image.open(ROOT / "work" / "video_title.png").convert("RGBA")
    out_paths = []
    t0 = time.time()
    for f in range(TOTAL):
        if only is not None and f not in only:
            continue
        parts = []
        for i, local, weight in active_frames(f):
            p = FRAMES / f"shot{i}" / f"f{local:04d}.jpg"
            if not p.exists():
                raise FileNotFoundError(p)
            img = Image.open(p).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
            if weight < 0.999:
                parts.append((img, weight))
            else:
                parts.append((img, None))
        if len(parts) == 1:
            frame = parts[0][0]
        else:
            a, wa = parts[0]
            b, wb = parts[1]
            # parts are in shot order; b is the incoming shot
            frame = Image.blend(a, b, wb)
        t = f / FPS
        a_title = title_alpha(t)
        if a_title > 0.001:
            overlay = title
            if a_title < 0.999:
                r, g, b, al = overlay.split()
                al = al.point(lambda v: int(v * a_title))
                overlay = Image.merge("RGBA", (r, g, b, al))
            frame = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")
        out = COMPOSED / f"frame_{f:04d}.png"
        frame.save(out, compress_level=1)
        out_paths.append(out)
        if f % 90 == 0:
            print(f"[compose] frame {f}/{TOTAL} elapsed {time.time()-t0:.1f}s", flush=True)
    print(f"[compose] wrote {len(out_paths)} frames in {time.time()-t0:.1f}s", flush=True)


def encode(outfile: Path, crf: int = 18):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    audio = ROOT / "work" / "video_audio.wav"
    pattern = str(COMPOSED / "frame_%04d.png")
    vf = (
        "scale=1920:1080:flags=lanczos,"
        "eq=contrast=1.055:brightness=-0.012:saturation=1.035,"
        "curves=all='0/0 0.25/0.238 0.5/0.506 0.75/0.776 1/0.985',"
        "colorbalance=bs=0.022:bm=0.010:rh=0.018:gh=0.004:bh=-0.010,"
        "unsharp=5:5:0.45:5:5:0.0,"
        "vignette=angle=PI/5.6,"
        "noise=alls=3:allf=t+u,"
        "fade=t=in:st=0:d=0.7,"
        "fade=t=out:st=28.7:d=1.3,"
        "format=yuv420p"
    )
    af = "highpass=f=30,volume=-3.6dB,aresample=48000"
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "warning",
        "-framerate", str(FPS), "-i", pattern,
        "-i", str(audio),
        "-vf", vf, "-af", af,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
        "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-c:a", "aac", "-b:a", "224k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", "-t", "30",
        "-metadata", "title=刺桐潮生 · 宋元泉州港",
        "-metadata", "comment=30s scenic showcase · Tides of Zayton",
        str(outfile),
    ]
    outfile.parent.mkdir(parents=True, exist_ok=True)
    print("[encode] ffmpeg ...", flush=True)
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-1500:])
        print(r.stderr[-3000:])
        raise SystemExit(f"ffmpeg failed with {r.returncode}")
    print(f"[encode] done in {time.time()-t0:.1f}s -> {outfile} ({outfile.stat().st_size/1e6:.1f} MB)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-only", action="store_true")
    ap.add_argument("--encode-only", action="store_true")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--out", default=str(ROOT / "deliverables" / "video" / "刺桐潮生_泉州港_30s.mp4"))
    args = ap.parse_args()
    if not args.encode_only:
        compose()
    if not args.frames_only:
        encode(Path(args.out), crf=args.crf)


if __name__ == "__main__":
    main()
