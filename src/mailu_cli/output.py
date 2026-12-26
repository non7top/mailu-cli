from __future__ import annotations

import json
import sys
from typing import Any

from rich.console import Console
from rich.table import Table

console = Console()
err_console = Console(stderr=True)


def _format_cell(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, list):
        return ", ".join(_format_cell(item) for item in value) if value else "-"
    if isinstance(value, dict):
        return json.dumps(value)
    return str(value)


def print_output(
    data: Any,
    *,
    as_json: bool = False,
    columns: list[tuple[str, str]] | None = None,
    title: str | None = None,
) -> None:
    if as_json:
        sys.stdout.write(json.dumps(data, indent=2, default=str) + "\n")
        return

    if isinstance(data, list):
        if not data:
            console.print("No results.")
            return
        if all(not isinstance(item, dict) for item in data):
            for item in data:
                console.print(str(item))
            return

        if columns is None:
            keys: list[str] = []
            for item in data:
                if isinstance(item, dict):
                    for key in item:
                        if key not in keys:
                            keys.append(key)
            columns = [(k, k) for k in keys]

        table = Table(title=title, show_header=True, header_style="bold")
        for _, header in columns:
            table.add_column(header)
        for item in data:
            table.add_row(*[_format_cell(item.get(key)) for key, _ in columns])
        console.print(table)
        return

    if isinstance(data, dict):
        if set(data.keys()) <= {"code", "message"} and "message" in data:
            console.print(str(data["message"]))
            return

        table = Table(title=title, show_header=True, header_style="bold")
        table.add_column("Field")
        table.add_column("Value")
        for key, value in data.items():
            table.add_row(str(key), _format_cell(value))
        console.print(table)
        return

    console.print(str(data))


def print_error(message: str) -> None:
    err_console.print(f"[red]Error:[/red] {message}")
