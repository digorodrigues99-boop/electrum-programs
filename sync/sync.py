#!/usr/bin/env python3
"""Validate program/assignment files and sync them to Exercise.com.

Usage:
    python sync/sync.py --dry-run     # validate + show sync plan, no API calls
    python sync/sync.py               # validate + sync (needs EXERCISE_COM_API_KEY)

Until the Exercise.com API details are filled in (grep for TODO(api)),
running without --dry-run exits with an explanatory error after validation.
"""

import argparse
import os
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
PROGRAMS_DIR = REPO_ROOT / "programs"
ASSIGNMENTS_FILE = REPO_ROOT / "clients" / "assignments.yml"


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Block:
    exercise: str
    sets: int
    reps: str
    rest_sec: int | None = None
    tempo: str | None = None
    load: str | None = None
    notes: str | None = None
    video: str | None = None


@dataclass
class Day:
    day: str
    title: str
    blocks: list[Block] = field(default_factory=list)


@dataclass
class Week:
    week: int
    focus: str | None
    days: list[Day] = field(default_factory=list)


@dataclass
class Program:
    slug: str  # filename without extension
    name: str
    description: str
    weeks: list[Week] = field(default_factory=list)


@dataclass
class Assignment:
    name: str
    email: str
    program: str
    start_date: date


# ---------------------------------------------------------------------------
# Parsing / validation
# ---------------------------------------------------------------------------

class ValidationError(Exception):
    pass


def _require(mapping: dict, key: str, ctx: str):
    if key not in mapping or mapping[key] in (None, ""):
        raise ValidationError(f"{ctx}: missing required field '{key}'")
    return mapping[key]


def load_program(path: Path) -> Program:
    ctx = path.name
    data = yaml.safe_load(path.read_text())
    if not isinstance(data, dict):
        raise ValidationError(f"{ctx}: file must be a YAML mapping")

    program = Program(
        slug=path.stem,
        name=str(_require(data, "name", ctx)),
        description=str(_require(data, "description", ctx)),
    )

    weeks = _require(data, "weeks", ctx)
    if not isinstance(weeks, list) or not weeks:
        raise ValidationError(f"{ctx}: 'weeks' must be a non-empty list")

    for w in weeks:
        wctx = f"{ctx} week {w.get('week', '?')}"
        week = Week(week=int(_require(w, "week", wctx)), focus=w.get("focus"))
        days = _require(w, "days", wctx)
        if not isinstance(days, list) or not days:
            raise ValidationError(f"{wctx}: 'days' must be a non-empty list")
        for d in days:
            dctx = f"{wctx} {d.get('day', '?')}"
            day = Day(day=str(_require(d, "day", dctx)), title=str(_require(d, "title", dctx)))
            blocks = _require(d, "blocks", dctx)
            if not isinstance(blocks, list) or not blocks:
                raise ValidationError(f"{dctx}: 'blocks' must be a non-empty list")
            for b in blocks:
                bctx = f"{dctx} / {b.get('exercise', '?')}"
                day.blocks.append(Block(
                    exercise=str(_require(b, "exercise", bctx)),
                    sets=int(_require(b, "sets", bctx)),
                    reps=str(_require(b, "reps", bctx)),
                    rest_sec=b.get("rest_sec"),
                    tempo=b.get("tempo"),
                    load=b.get("load"),
                    notes=b.get("notes"),
                    video=b.get("video"),
                ))
            week.days.append(day)
        program.weeks.append(week)

    return program


def load_assignments(path: Path, programs: dict[str, Program]) -> list[Assignment]:
    ctx = path.name
    data = yaml.safe_load(path.read_text())
    clients = _require(data or {}, "clients", ctx)
    if not isinstance(clients, list):
        raise ValidationError(f"{ctx}: 'clients' must be a list")

    assignments = []
    for c in clients:
        actx = f"{ctx} / {c.get('name', c.get('email', '?'))}"
        assignment = Assignment(
            name=str(_require(c, "name", actx)),
            email=str(_require(c, "email", actx)),
            program=str(_require(c, "program", actx)),
            start_date=_require(c, "start_date", actx),
        )
        if assignment.program not in programs:
            raise ValidationError(
                f"{actx}: program '{assignment.program}' not found in programs/ "
                f"(available: {', '.join(sorted(programs)) or 'none'})"
            )
        assignments.append(assignment)
    return assignments


# ---------------------------------------------------------------------------
# Exercise.com client — fill in once API docs are available
# ---------------------------------------------------------------------------

class ExerciseComClient:
    """Thin wrapper around the Exercise.com white-label API.

    TODO(api): confirm base URL and auth header format from the API docs
    provided by the Exercise.com account rep.
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        # TODO(api): set the real base URL for the Electrum Performance account.
        self.base_url = "https://UNKNOWN.exercise.com/api"

    def upsert_program(self, program: Program) -> str:
        """Create or update a workout plan; returns the remote plan ID."""
        # TODO(api): implement with the real endpoint, e.g.
        #   POST {base_url}/workout_plans
        raise NotImplementedError(
            "Exercise.com API endpoints are not wired up yet — "
            "see TODO(api) markers in sync/sync.py"
        )

    def assign_program(self, plan_id: str, assignment: Assignment) -> None:
        """Attach a plan to a client account by email."""
        # TODO(api): implement with the real endpoint, e.g.
        #   POST {base_url}/clients/{id}/workout_plans
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="validate and print the sync plan without calling the API")
    args = parser.parse_args()

    program_files = sorted(PROGRAMS_DIR.glob("*.yml")) + sorted(PROGRAMS_DIR.glob("*.yaml"))
    if not program_files:
        print(f"No program files found in {PROGRAMS_DIR}", file=sys.stderr)
        return 1

    programs: dict[str, Program] = {}
    errors: list[str] = []
    for path in program_files:
        try:
            p = load_program(path)
            programs[p.slug] = p
            n_days = sum(len(w.days) for w in p.weeks)
            print(f"OK  {path.name}: '{p.name}' — {len(p.weeks)} week(s), {n_days} training day(s)")
        except (ValidationError, yaml.YAMLError, ValueError) as e:
            errors.append(f"ERR {path.name}: {e}")

    assignments: list[Assignment] = []
    if ASSIGNMENTS_FILE.exists():
        try:
            assignments = load_assignments(ASSIGNMENTS_FILE, programs)
            print(f"OK  {ASSIGNMENTS_FILE.name}: {len(assignments)} client assignment(s)")
        except (ValidationError, yaml.YAMLError) as e:
            errors.append(f"ERR {ASSIGNMENTS_FILE.name}: {e}")
    else:
        print(f"--  no {ASSIGNMENTS_FILE} found, skipping assignments")

    if errors:
        print("\nValidation failed:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1

    print("\nSync plan:")
    for a in assignments:
        print(f"  {a.name} <{a.email}> -> '{programs[a.program].name}' starting {a.start_date}")
    if not assignments:
        print("  (no assignments)")

    if args.dry_run:
        print("\nDry run — no API calls made.")
        return 0

    api_key = os.environ.get("EXERCISE_COM_API_KEY")
    if not api_key:
        print("\nEXERCISE_COM_API_KEY is not set — cannot sync. "
              "Run with --dry-run to validate only.", file=sys.stderr)
        return 1

    client = ExerciseComClient(api_key)
    for a in assignments:
        plan_id = client.upsert_program(programs[a.program])
        client.assign_program(plan_id, a)
        print(f"Synced {a.email} -> {a.program}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
