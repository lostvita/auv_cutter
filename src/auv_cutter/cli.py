"""AUV-Cutter CLI entry point."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from .video.commands import video_app

app = typer.Typer(
    name="auv",
    help="AUV-Cutter — 音视频剪辑 CLI 工具",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

app.add_typer(video_app, name="video")


@app.callback()
def main(
    ctx: typer.Context,
    json: Annotated[
        bool, typer.Option("--json", help="输出结构化 JSON（Agent 模式）")
    ] = False,
) -> None:
    ctx.ensure_object(dict)
    ctx.obj["json"] = json


@app.command("probe")
def probe_cmd(
    ctx: typer.Context,
    file: Annotated[Path, typer.Argument(help="媒体文件路径")],
    json: Annotated[
        bool, typer.Option("--json", help="输出结构化 JSON")
    ] = False,
) -> None:
    """查看媒体文件元信息"""
    from .output import emit, emit_error
    from .probe import ProbeError, probe_file

    ctx.ensure_object(dict)
    if json:
        ctx.obj["json"] = True

    if not file.exists():
        emit_error(f"文件不存在: {file}", ctx=ctx)

    try:
        info = probe_file(file)
    except ProbeError as e:
        emit_error(str(e), ctx=ctx)

    emit(info, ctx=ctx)
