"""Unified output layer: JSON for Agent mode, Rich for human mode."""

from __future__ import annotations

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from .progress import ProgressInfo

console = Console()
err_console = Console(stderr=True)


def is_json_mode(ctx: typer.Context) -> bool:
    current: typer.Context | None = ctx
    while current is not None:
        obj = current.obj
        if isinstance(obj, dict) and obj.get("json"):
            return True
        current = current.parent
    return False


def emit_progress(info: ProgressInfo, *, ctx: typer.Context) -> None:
    """Emit a progress event (JSON mode only, JSONL to stdout)."""
    if not is_json_mode(ctx):
        return
    event = {
        "type": "progress",
        "percent": info.percent,
        "time": info.time_encoded,
        "speed": info.speed,
        "elapsed": info.elapsed,
    }
    sys.stdout.write(json.dumps(event, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def emit(
    data: dict,
    *,
    ctx: typer.Context,
    human: str | None = None,
    wrap_type: str | None = None,
) -> None:
    if is_json_mode(ctx):
        if wrap_type:
            data = {"type": wrap_type, **data}
        sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    elif human is not None:
        console.print(human)
    else:
        console.print_json(json.dumps(data, ensure_ascii=False))


def emit_table(
    rows: list[dict],
    *,
    ctx: typer.Context,
    columns: list[tuple[str, str]],
    title: str | None = None,
) -> None:
    if is_json_mode(ctx):
        sys.stdout.write(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
        return
    table = Table(title=title)
    for key, header in columns:
        table.add_column(header)
    for row in rows:
        table.add_row(*(str(row.get(k, "")) for k, _ in columns))
    console.print(table)


def emit_error(message: str, *, ctx: typer.Context, code: int = 1) -> None:
    if is_json_mode(ctx):
        sys.stdout.write(json.dumps({"error": message}, ensure_ascii=False) + "\n")
    else:
        err_console.print(f"[bold red]Error:[/] {message}")
    raise typer.Exit(code=code)
