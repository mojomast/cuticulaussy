from __future__ import annotations

import json
from typing import Iterable

from .models import Assessment


def render_text(assessments: Iterable[Assessment]) -> str:
    parts: list[str] = ["Cuticula strand-state report", "=" * 30]
    for a in assessments:
        parts.extend([
            "",
            f"Zone: {a.zone_label}",
            f"State: {', '.join(a.state_labels)}",
            f"Confidence: {a.confidence:.0%}",
            f"Porosity: {a.porosity}",
            "Scores: " + ", ".join(f"{k}={v:g}" for k, v in sorted(a.scores.items())),
            "Why:",
        ])
        parts.extend(f"  - {item}" for item in a.contributing_signals)
        parts.append("Wash plan:")
        parts.extend(f"  - {item}" for item in a.wash_plan)
        parts.append("Detangling risk plan:")
        parts.extend(f"  - {item}" for item in a.detangle_plan)
        parts.append(f"One-variable experiment: {a.experiment}")
        parts.append("Safety boundaries:")
        parts.extend(f"  - {item}" for item in a.safety_notes)
    return "\n".join(parts).rstrip() + "\n"


def render_json(assessments: Iterable[Assessment]) -> str:
    return json.dumps([a.to_dict() for a in assessments], indent=2, sort_keys=True) + "\n"


def render_rich(assessments: Iterable[Assessment]) -> object:
    try:
        from rich.console import Group
        from rich.panel import Panel
        from rich.table import Table
        from rich.text import Text
    except Exception:
        return render_text(assessments)
    panels = []
    for a in assessments:
        table = Table.grid(padding=(0, 1))
        table.add_column(style="bold")
        table.add_column()
        table.add_row("State", ", ".join(a.state_labels))
        table.add_row("Confidence", f"{a.confidence:.0%}")
        table.add_row("Porosity", a.porosity)
        top_scores = sorted(a.scores.items(), key=lambda kv: kv[1], reverse=True)[:4]
        table.add_row("Top scores", ", ".join(f"{k}: {v:g}" for k, v in top_scores))
        body = [table, Text("\nWhy", style="bold")]
        body.extend(Text(f"• {x}") for x in a.contributing_signals)
        body.append(Text("\nWash plan", style="bold"))
        body.extend(Text(f"• {x}") for x in a.wash_plan)
        body.append(Text("\nDetangling", style="bold"))
        body.extend(Text(f"• {x}") for x in a.detangle_plan)
        body.append(Text(f"\nOne-variable experiment: {a.experiment}", style="bold cyan"))
        body.append(Text("\nSafety", style="bold red"))
        body.extend(Text(f"• {x}") for x in a.safety_notes)
        panels.append(Panel(Group(*body), title=f"Cuticula: {a.zone_label}", border_style="magenta"))
    return Group(*panels)
