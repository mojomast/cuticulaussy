from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .engine import analyze_profile, sample_profile
from .models import WashContext, zones_from_payload
from .renderer import render_json, render_rich, render_text


class CuticulaApp:
    """Small Textual-friendly app wrapper with deterministic fallback."""

    def __init__(self, demo: bool = True, json_path: str | None = None) -> None:
        self.demo = demo
        self.json_path = json_path

    def run(self) -> None:
        try:
            from rich.console import Console
        except Exception:
            print(render_text(load_assessments(self.demo, self.json_path)))
            return
        Console().print(render_rich(load_assessments(self.demo, self.json_path)))


def load_payload(path: str | Path) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    if not isinstance(payload, dict):
        raise ValueError("Analyze input must be a JSON object with zones and optional context")
    return payload


def load_assessments(demo: bool = False, json_path: str | None = None):
    if json_path:
        payload = load_payload(json_path)
        zones = zones_from_payload(payload)
        context = WashContext.from_dict(payload.get("context"))
        return analyze_profile(zones, context)
    if demo:
        zones, context = sample_profile()
        return analyze_profile(zones, context)
    raise ValueError("Use --demo/--sample or --input profile.json")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cuticula",
        description="Cuticula hair cuticle porosity, wash-day, buildup/protein/mineral, and detangling TUI analyzer.",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", "--sample", action="store_true", dest="demo", help="Analyze a built-in oily-roots/bleached-ends sample profile.")
    source.add_argument("--input", "-i", help="Analyze a JSON profile containing zones and optional context.")
    parser.add_argument("--format", choices=("text", "json", "rich"), default="text", help="Output format for non-interactive use.")
    parser.add_argument("--tui", action="store_true", help="Render a Rich/Textual-friendly terminal card view; falls back to text if unavailable.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.tui:
            CuticulaApp(demo=args.demo or not args.input, json_path=args.input).run()
            return 0
        assessments = load_assessments(demo=args.demo or not args.input, json_path=args.input)
        if args.format == "json":
            sys.stdout.write(render_json(assessments))
        elif args.format == "rich":
            try:
                from rich.console import Console
                Console().print(render_rich(assessments))
            except Exception:
                sys.stdout.write(render_text(assessments))
        else:
            sys.stdout.write(render_text(assessments))
        return 0
    except Exception as exc:
        parser.exit(2, f"cuticula: error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
