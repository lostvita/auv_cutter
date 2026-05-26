"""Video subcommands: transition, list."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..transitions import TRANSITIONS, TransitionCategory

video_app = typer.Typer(help="视频操作")


def _set_json(ctx: typer.Context, json_flag: bool) -> None:
    ctx.ensure_object(dict)
    if json_flag:
        ctx.obj["json"] = True


def _valid_transition_ids() -> list[str]:
    return list(TRANSITIONS.keys())


@video_app.command("transition")
def video_transition(
    ctx: typer.Context,
    input_a: Annotated[Path, typer.Argument(help="输入视频 A")],
    input_b: Annotated[Path, typer.Argument(help="输入视频 B")],
    output: Annotated[Path, typer.Argument(help="输出文件路径")],
    transition_type: Annotated[
        str, typer.Option("--type", "-t", help="转场类型")
    ] = "fade",
    duration: Annotated[
        float, typer.Option("--duration", "-d", help="转场时长（秒）")
    ] = 1.0,
    json: Annotated[
        bool, typer.Option("--json", help="输出结构化 JSON")
    ] = False,
) -> None:
    """两段视频之间的转场合成"""
    from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn

    from ..engine.video import VideoEngineError, run_xfade
    from ..output import emit, emit_error, emit_progress, is_json_mode
    from ..progress import ProgressInfo

    _set_json(ctx, json)

    for label, path in [("input-a", input_a), ("input-b", input_b)]:
        if not path.exists():
            emit_error(f"文件不存在: {path} ({label})", ctx=ctx)

    if duration <= 0:
        emit_error("转场时长必须大于 0", ctx=ctx)

    if transition_type not in TRANSITIONS:
        valid = ", ".join(_valid_transition_ids())
        emit_error(f"未知转场 '{transition_type}'。可用: {valid}", ctx=ctx)

    use_json = is_json_mode(ctx)

    if use_json:
        def on_progress(info: ProgressInfo) -> None:
            emit_progress(info, ctx=ctx)

        try:
            result = run_xfade(
                input_a=input_a,
                input_b=input_b,
                output=output,
                transition=transition_type,
                duration=duration,
                on_progress=on_progress,
            )
        except VideoEngineError as e:
            emit_error(str(e), ctx=ctx)

        emit(result, ctx=ctx, wrap_type="result")
    else:
        progress = Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]合成中"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>5.1f}%"),
            TextColumn("{task.fields[speed]}"),
        )
        task_id = progress.add_task("合成", total=100.0, speed="")

        def on_progress(info: ProgressInfo) -> None:
            progress.update(task_id, completed=info.percent, speed=info.speed)

        with progress:
            try:
                result = run_xfade(
                    input_a=input_a,
                    input_b=input_b,
                    output=output,
                    transition=transition_type,
                    duration=duration,
                    on_progress=on_progress,
                )
            except VideoEngineError as e:
                emit_error(str(e), ctx=ctx)

        emit(result, ctx=ctx, human=f"[green]✓[/] 转场合成完成 → {result['output']}")


@video_app.command("list")
def video_list(
    ctx: typer.Context,
    category: Annotated[
        TransitionCategory | None,
        typer.Option("--category", "-c", help="按分类过滤"),
    ] = None,
    source: Annotated[
        str | None,
        typer.Option("--source", "-s", help="按来源过滤 (builtin/preset/user)"),
    ] = None,
    json: Annotated[
        bool, typer.Option("--json", help="输出结构化 JSON")
    ] = False,
) -> None:
    """列出可用的视频转场效果"""
    from ..output import emit_table

    _set_json(ctx, json)

    rows = [
        {
            "id": t.id,
            "name": t.name,
            "category": t.category.value,
            "mode": t.spec.mode,
            "source": t.source,
        }
        for t in TRANSITIONS.values()
    ]
    if category is not None:
        rows = [r for r in rows if r["category"] == category.value]
    if source is not None:
        rows = [r for r in rows if r["source"] == source]

    title = "可用转场效果"
    if category:
        title += f" ({category.value})"

    emit_table(
        rows,
        ctx=ctx,
        columns=[
            ("id", "转场 ID"),
            ("name", "名称"),
            ("category", "分类"),
            ("mode", "模式"),
            ("source", "来源"),
        ],
        title=title,
    )
