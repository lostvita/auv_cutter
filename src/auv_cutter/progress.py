"""FFmpeg progress parsing utilities."""

from __future__ import annotations

import re
from dataclasses import dataclass

_TIME_RE = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")
_SPEED_RE = re.compile(r"speed=\s*([\d.]+)x")


@dataclass
class ProgressInfo:
    percent: float
    time_encoded: str
    speed: str
    elapsed: float


def _time_to_seconds(h: str, m: str, s: str) -> float:
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse_ffmpeg_progress(
    line: str,
    total_duration: float,
    elapsed: float = 0.0,
) -> ProgressInfo | None:
    """Parse an FFmpeg stderr line and return progress info, or None."""
    time_match = _TIME_RE.search(line)
    if not time_match:
        return None

    h, m, s = time_match.groups()
    current = _time_to_seconds(h, m, s)
    if current < 0:
        return None

    percent = min(current / total_duration * 100, 100.0) if total_duration > 0 else 0.0

    speed_match = _SPEED_RE.search(line)
    speed = speed_match.group(1) + "x" if speed_match else ""

    time_encoded = f"{int(h):02d}:{int(m):02d}:{float(s):05.2f}"

    return ProgressInfo(
        percent=round(percent, 1),
        time_encoded=time_encoded,
        speed=speed,
        elapsed=round(elapsed, 2),
    )
