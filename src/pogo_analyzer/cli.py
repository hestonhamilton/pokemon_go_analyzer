"""Command line interface for Rocket lineups and simulations."""

import argparse
import sys
from pathlib import Path

from pogo_analyzer.calc_cli import add_parser, main_calc
from pogo_analyzer.drift import add_parser as add_drift_parser
from pogo_analyzer.drift import main_drift
from pogo_analyzer.lineups import load_lineups
from pogo_analyzer.pokebattler import (
    BadResponse,
    BudgetExceeded,
    CacheError,
    NetworkError,
    NotFound,
    PoliteClient,
    RateLimitedOrBlocked,
    UnexpectedStatus,
)
from pogo_analyzer.precompute import add_parser as add_precompute_parser
from pogo_analyzer.precompute import main_precompute
from pogo_analyzer.sim_cli import add_parser as add_sim_parser
from pogo_analyzer.sim_cli import main_sim
from pogo_analyzer.site import add_parser as add_site_parser
from pogo_analyzer.site import main_site, main_site_sprites
from pogo_analyzer.topn_cli import add_parser as add_topn_parser
from pogo_analyzer.topn_cli import main_topn

CREDITS = "Lineups: WatWowMap event-info. Species data: PvPoke."
STOP_ERRORS = (
    BudgetExceeded,
    RateLimitedOrBlocked,
    NetworkError,
    UnexpectedStatus,
    BadResponse,
    CacheError,
)


def parser():
    root = argparse.ArgumentParser(prog="pogo-analyzer")
    commands = root.add_subparsers(dest="command", required=True)
    add_parser(commands)
    add_sim_parser(commands)
    add_topn_parser(commands)
    add_precompute_parser(commands)
    add_drift_parser(commands)
    add_site_parser(commands)
    lineup = commands.add_parser("lineups")
    lineup.add_argument("--cache-dir", type=Path, default=Path(".cache/pokebattler"))
    return root


def stopped(exc, requests):
    if isinstance(exc, RateLimitedOrBlocked):
        print(f"stopped: {exc} after {requests} requests; try again later", file=sys.stderr)
        return 3
    if isinstance(exc, BudgetExceeded):
        print(f"stopped: {exc} after {requests} requests", file=sys.stderr)
        return 4
    print(f"stopped: {exc}", file=sys.stderr)
    return 6 if isinstance(exc, CacheError) else 5


def main(argv=None):
    arg_parser = parser()
    args = arg_parser.parse_args(argv)
    if args.command in ("calc", "sim", "topn", "precompute", "drift", "site", "site-sprites"):
        try:
            return {
                "calc": main_calc,
                "sim": main_sim,
                "topn": main_topn,
                "precompute": main_precompute,
                "drift": main_drift,
                "site": main_site,
                "site-sprites": main_site_sprites,
            }[args.command](args, arg_parser)
        except STOP_ERRORS as exc:
            return stopped(exc, 0)
    source = PoliteClient(args.cache_dir / "sources", min_interval=0)
    try:
        for character in load_lineups(source):
            print(f"{character.name} | {character.tier}")
            for i, pool in enumerate(character.slots, 1):
                print(f"  {i}: {', '.join(e.species for e in pool)}")
        print(CREDITS)
        return 0
    except STOP_ERRORS as exc:
        return stopped(exc, source.network_requests)
    except NotFound as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 5


if __name__ == "__main__":
    sys.exit(main())
