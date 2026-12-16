"""Compare displayed species lists from two precompute directories."""

import json
import sys
from pathlib import Path

from . import site


def add_parser(commands):
    sub = commands.add_parser("drift", help="Compare screened and all-pairs precompute reports")
    sub.add_argument("--screened", type=Path, required=True)
    sub.add_argument("--full", type=Path, required=True)
    sub.add_argument("--out", type=Path)


def _load(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    sources = {s["url"]: s["sha256"] for s in manifest["sources"]}
    if not sources or any(not value for value in sources.values()):
        raise ValueError(f"missing source hashes in {directory}")
    reports = {}
    paths = sorted((directory / "characters").glob("*.json"))
    if not paths:
        raise ValueError(f"no character reports in {directory}")
    for path in paths:
        report = json.loads(path.read_text())
        character = report["character"]
        name = character["name"]
        if name in reports:
            raise ValueError(f"duplicate character {name} in {directory}")
        if not isinstance(character["finalists"], dict):
            raise ValueError(f"invalid finalists in {path}")
        reports[name] = _trim(report)
    return reports, sources


# What site.ordered and _compare_list read; the rest of a row (lineups, evidence) is dropped.
ROW_FIELDS = (
    "speciesId",
    "fast_move",
    "charged_move",
    "charged_moves",
    "win_rate",
    "mean_turns",
    "mean_player_hp_fraction_left",
)


def _trim(report):
    """Keep provenance and only the species a top 20 can show; drop the rest to save memory."""
    finalists = {}
    for level, rows in report["character"]["finalists"].items():
        kept = {r["speciesId"] for order, _ in site.ORDERS for r in site.ordered(rows, order)[:20]}
        finalists[level] = [
            {k: r[k] for k in ROW_FIELDS if k in r} for r in rows if r["speciesId"] in kept
        ]
    return {
        "battle_date": report["battle_date"],
        "era": report["era"],
        "character": {"name": report["character"]["name"], "finalists": finalists},
    }


def _compare_list(screened, full):
    result = {}
    for limit in (10, 20):
        left = [r["speciesId"] for r in screened[:limit]]
        right = [r["speciesId"] for r in full[:limit]]
        result[f"top_{limit}"] = {
            "overlap": len(set(left) & set(right)),
            "screened_only": [s for s in left if s not in right],
            "full_only": [s for s in right if s not in left],
        }
    result["top_10_order_identical"] = [r["speciesId"] for r in screened[:10]] == [
        r["speciesId"] for r in full[:10]
    ]
    other = {r["speciesId"]: r for r in full[:20]}
    changes = []
    for row in screened[:20]:
        match = other.get(row["speciesId"])
        if match and (row["fast_move"], row["charged_move"]) != (
            match["fast_move"],
            match["charged_move"],
        ):
            fields = ("fast_move", "charged_move", "win_rate", "mean_turns")
            changes.append(
                {
                    "speciesId": row["speciesId"],
                    "screened": {k: row[k] for k in fields},
                    "full": {k: match[k] for k in fields},
                }
            )
    result["moveset_changes"] = changes
    return result


def compare(screened_reports, full_reports, screened_sources, full_sources):
    """Compare each common character, level and site order; provenance is per character."""
    characters = {}
    drift = False
    for name in sorted(screened_reports.keys() & full_reports.keys()):
        left, right = screened_reports[name], full_reports[name]
        differences = {}
        for field in ("battle_date", "era"):
            if left[field] != right[field]:
                differences[field] = {"screened": left[field], "full": right[field]}
        if screened_sources != full_sources:
            differences["sources_sha256"] = {"screened": screened_sources, "full": full_sources}
        llevels, rlevels = left["character"]["finalists"], right["character"]["finalists"]
        levels = {}
        for level in sorted(llevels.keys() & rlevels.keys()):
            levels[level] = {}
            for order, _ in site.ORDERS:
                result = _compare_list(
                    site.ordered(llevels[level], order), site.ordered(rlevels[level], order)
                )
                levels[level][order] = result
                drift |= not result["top_10_order_identical"] or bool(
                    result["top_10"]["screened_only"]
                    or result["top_10"]["full_only"]
                    or result["top_20"]["screened_only"]
                    or result["top_20"]["full_only"]
                )
        characters[name] = {
            "comparable": not differences,
            "provenance_differences": differences,
            "levels": levels,
            "screened_only_levels": sorted(llevels.keys() - rlevels.keys()),
            "full_only_levels": sorted(rlevels.keys() - llevels.keys()),
        }
    return {
        "drift": drift,
        "characters": characters,
        "screened_only_characters": sorted(screened_reports.keys() - full_reports.keys()),
        "full_only_characters": sorted(full_reports.keys() - screened_reports.keys()),
    }


def main_drift(args, arg_parser):
    try:
        screened, screened_sources = _load(args.screened)
        full, full_sources = _load(args.full)
        result = compare(screened, full, screened_sources, full_sources)
        output = json.dumps(result, indent=2) + "\n"
        if args.out:
            args.out.write_text(output)
        else:
            sys.stdout.write(output)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        arg_parser.error(f"invalid drift input: {exc}")
    incomparable = sum(not c["comparable"] for c in result["characters"].values())
    print(
        f"drift: {'found' if result['drift'] else 'none'}; "
        f"{len(result['characters'])} characters compared, {incomparable} not comparable",
        file=sys.stderr,
    )
    return 0
