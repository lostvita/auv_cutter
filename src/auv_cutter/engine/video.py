"""Video engine: xfade transition compositing via typed-ffmpeg."""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import ffmpeg

from ..probe import probe_file
from ..progress import ProgressInfo, parse_ffmpeg_progress
from ..transitions import get_transition


class VideoEngineError(Exception):
    pass


def _normalize_streams(
    in_node: Any,
    info: dict,
    target_w: int,
    target_h: int,
    target_fps: int,
    target_sample_rate: int = 44100,
    *,
    use_444: bool = False,
) -> tuple[Any, Any | None]:
    """Normalize video (and optionally audio) streams for xfade compatibility.

    Video: scale + fps + pixel format.
    Audio: aformat to unify sample rate/format/channels.
    use_444=True for expr-mode transitions to avoid chroma subsampling artifacts.
    """
    pix_fmt = "yuv444p" if use_444 else "yuv420p"
    v = in_node.video
    v = v.vfilter(name="scale", w=str(target_w), h=str(target_h))
    v = v.vfilter(name="fps", fps=target_fps)
    v = v.vfilter(name="format", pix_fmts=pix_fmt)

    audio = None
    if "audio" in info:
        audio = in_node.audio
        audio = audio.afilter(
            name="aformat",
            sample_fmts="fltp",
            sample_rates=str(target_sample_rate),
            channel_layouts="stereo",
        )

    return v, audio


def _build_xfade(v1: Any, v2: Any, meta, duration: float, offset: float) -> Any:
    """Build the xfade filter node based on transition spec mode."""
    spec = meta.spec

    if spec.mode == "expr" and spec.xfade_expr:
        return v1.xfade(
            v2,
            transition="custom",
            duration=duration,
            offset=offset,
            expr=spec.xfade_expr,
        )

    return v1.xfade(
        v2,
        transition=spec.xfade_name,
        duration=duration,
        offset=offset,
    )


def run_xfade(
    input_a: Path,
    input_b: Path,
    output: Path,
    transition: str = "fade",
    duration: float = 1.0,
    on_progress: Callable[[ProgressInfo], None] | None = None,
) -> dict:
    """Compose two videos with an xfade transition.

    Automatically normalizes resolution, fps, pixel format, and audio
    sample rate before applying xfade + acrossfade.
    """
    try:
        meta = get_transition(transition)
    except KeyError as e:
        raise VideoEngineError(str(e))

    info_a = probe_file(input_a)
    info_b = probe_file(input_b)
    duration_a = info_a["duration"]
    duration_b = info_b["duration"]

    if duration >= duration_a:
        raise VideoEngineError(
            f"Transition duration ({duration}s) must be less than "
            f"input A duration ({duration_a:.2f}s)"
        )

    offset = duration_a - duration
    expected_duration = duration_a + duration_b - duration

    video_a = info_a.get("video", {})
    target_w = video_a.get("width", 1920)
    target_h = video_a.get("height", 1080)
    target_fps = round(video_a.get("fps", 25.0))

    audio_a = info_a.get("audio", {})
    target_sr = audio_a.get("sample_rate", 44100)

    in1 = ffmpeg.input(str(input_a))
    in2 = ffmpeg.input(str(input_b))

    needs_444 = meta.spec.mode == "expr"
    v1, a1 = _normalize_streams(in1, info_a, target_w, target_h, target_fps, target_sr, use_444=needs_444)
    v2, a2 = _normalize_streams(in2, info_b, target_w, target_h, target_fps, target_sr, use_444=needs_444)

    video = _build_xfade(v1, v2, meta, duration, offset)

    if a1 is not None and a2 is not None:
        audio = a1.acrossfade(a2, duration=duration)
        out = ffmpeg.output(video, audio, filename=str(output))
    else:
        out = ffmpeg.output(video, filename=str(output))

    out = out.overwrite_output()

    t0 = time.monotonic()
    process = out.run_async(pipe_stderr=True)
    stderr_parts: list[str] = []
    buf = b""

    while True:
        chunk = process.stderr.read1(4096)
        if not chunk:
            break
        buf += chunk
        *segments, buf = re.split(rb"[\r\n]+", buf)
        for seg in segments:
            part = seg.decode("utf-8", errors="replace")
            if not part.strip():
                continue
            stderr_parts.append(part)
            if on_progress is not None:
                info = parse_ffmpeg_progress(
                    part, expected_duration, elapsed=time.monotonic() - t0
                )
                if info is not None:
                    on_progress(info)

    if buf.strip():
        stderr_parts.append(buf.decode("utf-8", errors="replace"))

    process.wait()
    elapsed = time.monotonic() - t0

    if process.returncode != 0:
        tail = "".join(stderr_parts[-20:])
        raise VideoEngineError(f"FFmpeg failed: {tail[-500:]}")

    output_info = probe_file(output)

    return {
        "output": str(output),
        "transition": transition,
        "transition_name": meta.name,
        "duration": duration,
        "offset": round(offset, 3),
        "output_duration": output_info["duration"],
        "elapsed_seconds": round(elapsed, 2),
    }
