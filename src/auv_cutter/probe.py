"""FFprobe wrapper for reading media file metadata."""

from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from pathlib import Path


class ProbeError(Exception):
    pass


def probe_file(path: Path) -> dict:
    """Run ffprobe and return structured metadata."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except FileNotFoundError:
        raise ProbeError("ffprobe not found — please install FFmpeg")
    except subprocess.CalledProcessError as e:
        raise ProbeError(f"ffprobe failed: {e.stderr.strip()}")

    raw = json.loads(result.stdout)
    return _extract_metadata(raw, path)


def _extract_metadata(raw: dict, path: Path) -> dict:
    fmt = raw.get("format", {})
    streams = raw.get("streams", [])

    video_stream = next((s for s in streams if s["codec_type"] == "video"), None)
    audio_stream = next((s for s in streams if s["codec_type"] == "audio"), None)

    info: dict = {
        "file": str(path),
        "duration": float(fmt.get("duration", 0)),
        "size_bytes": int(fmt.get("size", 0)),
        "format": fmt.get("format_name", ""),
    }

    if video_stream:
        fps_str = video_stream.get("r_frame_rate", "0/1")
        try:
            fps = float(Fraction(fps_str))
        except (ValueError, ZeroDivisionError):
            fps = 0.0

        info["video"] = {
            "codec": video_stream.get("codec_name", ""),
            "width": video_stream.get("width", 0),
            "height": video_stream.get("height", 0),
            "fps": round(fps, 2),
            "pix_fmt": video_stream.get("pix_fmt", ""),
        }

    if audio_stream:
        info["audio"] = {
            "codec": audio_stream.get("codec_name", ""),
            "sample_rate": int(audio_stream.get("sample_rate", 0)),
            "channels": audio_stream.get("channels", 0),
        }

    return info
