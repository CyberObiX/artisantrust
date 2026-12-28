"""Command-line interface for ArtisanTrust.

Usage:
    python cli.py --example
    python cli.py --trade plumber --area Keffi
    python cli.py --trade electrician
    python cli.py --detail "Emeka"
    python cli.py --escrow 50000
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

All artisan data is fictional DEMO data. This tool does not verify
any real artisan, and a score here cannot tell you whether a real
artisan is trustworthy — check references yourself, see previous
work, and agree the price and the work in writing. The escrow flow
is an outline only: no real money moves anywhere in this project.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    TRADE_LABELS,
    TRADES,
    Artisan,
    SearchResult,
    escrow_outline,
    get_artisan,
    normalise_trade,
    score_artisan,
    search_artisans,
)


def _print_result(result: SearchResult) -> None:
    trade = TRADE_LABELS[result.trade] if result.trade else "Any trade"
    area = result.area.title() if result.area else "Any area"
    print(f"\nTrade: {trade} — Area: {area} (DEMO data)")
    print("=" * 64)
    if not result.results:
        print("No DEMO artisan matches that trade and area.")
    else:
        for item in result.results:
            a = item.artisan
            print(f"\n[{item.band}] {a.name} — {TRADE_LABELS[a.trade]}, "
                  f"{a.area} — Trust score {item.score}/100")
            print(f"  {a.specialty} (DEMO data)")
            print(f"  Jobs: {a.completed_jobs} | Verified reviews: "
                  f"{a.verified_reviews} | Rating: {a.avg_rating:g}/5 "
                  f"| On-time: {a.on_time_rate:g}% "
                  f"| Complaints: {a.complaints} "
                  f"| Years active: {a.years_active} "
                  f"| ID verified: {'Yes' if a.id_verified else 'No'} "
                  f"| Rate: ₦{a.hourly_rate_ngn:,}/hr")
            print("  Why this score:")
            for reason in item.reasons:
                print(f"    - {reason}")
        print(f"\n{len(result.trusted)} of {len(result.results)} "
              f"artisan(s) score TRUSTED; "
              f"{result.excluded_other_trade} DEMO artisan(s) are in "
              f"another trade; {result.excluded_other_area} in another "
              f"area.")
    print("\nWhat to do:")
    for tip in result.advice:
        print(f"  - {tip}")


def _print_detail(name: str) -> None:
    artisan = get_artisan(name)
    item = score_artisan(artisan)
    a = item.artisan
    print(f"\n[{item.band}] {a.name} — {TRADE_LABELS[a.trade]}, {a.area} "
          f"(DEMO data)")
    print("=" * 64)
    print(f"Trust score: {item.score}/100 — {item.band}")
    print(f"Specialty: {a.specialty}")
    print(f"Completed jobs: {a.completed_jobs}")
    print(f"Verified reviews: {a.verified_reviews} "
          f"(average rating {a.avg_rating:g}/5)")
    print(f"On-time rate: {a.on_time_rate:g}%")
    print(f"Complaints: {a.complaints}")
    print(f"Years active: {a.years_active}")
    print(f"ID verified: {'Yes' if a.id_verified else 'No'} "
          "(demo flag — not real verification)")
    print(f"Rate: ₦{a.hourly_rate_ngn:,}/hour (demo figure)")
    print("\nWhy this score:")
    for reason in item.reasons:
        print(f"  - {reason}")
    print("\nBefore hiring: check references yourself, see previous "
          "work, and agree the price and the work in writing. This "
          "is DEMO data — the artisan is fictional.")


def _print_escrow(amount: float) -> None:
    outline = escrow_outline(amount)
    print(f"\nEscrow payment flow — outline only (DEMO, no real money)")
    print("=" * 64)
    print(f"Job amount: ₦{outline['job_amount_ngn']:,.0f}")
    print(f"Dispute window: {outline['dispute_window_hours']} hours")
    for step in outline["steps"]:
        print(f"\n{step['step']}. {step['title']}")
        print(f"   {step['detail']}")
    print("\nHow this protects both sides:")
    for protection in outline["protections"]:
        print(f"  - {protection}")
    print("\nNotes:")
    for note in outline["notes"]:
        print(f"  - {note}")


def _result_json(result: SearchResult) -> dict:
    return {
        "trade": result.trade,
        "trade_label": TRADE_LABELS[result.trade] if result.trade else None,
        "area": result.area,
        "demo": True,
        "total": result.total,
        "trusted_count": len(result.trusted),
        "excluded_other_trade": result.excluded_other_trade,
        "excluded_other_area": result.excluded_other_area,
        "results": [
            {
                "name": item.artisan.name,
                "trade": item.artisan.trade,
                "area": item.artisan.area,
                "specialty": item.artisan.specialty,
                "completed_jobs": item.artisan.completed_jobs,
                "verified_reviews": item.artisan.verified_reviews,
                "avg_rating": item.artisan.avg_rating,
                "on_time_rate": item.artisan.on_time_rate,
                "complaints": item.artisan.complaints,
                "years_active": item.artisan.years_active,
                "id_verified": item.artisan.id_verified,
                "hourly_rate_ngn": item.artisan.hourly_rate_ngn,
                "trust_score": item.score,
                "band": item.band,
                "reasons": item.reasons,
                "demo": True,
            }
            for item in result.results
        ],
        "advice": result.advice,
    }


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _interactive() -> SearchResult:
    print("Find a trustworthy artisan. (DEMO data — fictional "
          "artisans only)\n")
    print("Trades:")
    for i, key in enumerate(TRADES, 1):
        print(f"  {i}. {TRADE_LABELS[key]}")
    choice = _ask("Choose a trade (number, name, or blank for any): "
                  ).lower()
    mapping = {str(i): key for i, key in enumerate(TRADES, 1)}
    trade = mapping.get(choice, choice) or None
    if trade:
        try:
            trade = normalise_trade(trade)
        except ValueError as exc:
            print(f"Error: {exc}")
            raise SystemExit(2) from exc
    area = _ask("Area (e.g. Keffi, or blank for any): ") or None
    return search_artisans(trade, area)


def _example() -> SearchResult:
    """The DEMO example: plumbers in Keffi."""
    return search_artisans("plumber", "Keffi")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Find a trustworthy artisan by trade and area — "
                    "fictional DEMO data for demonstration only."
    )
    parser.add_argument("--trade", choices=TRADES,
                        help="Trade needed: plumber, electrician, "
                             "carpenter, painter, welder or tiler")
    parser.add_argument("--area",
                        help="Area to search in (e.g. Keffi, Abuja)")
    parser.add_argument("--detail", metavar="NAME",
                        help="Show the detail view for one DEMO artisan "
                             "by name (e.g. --detail Emeka)")
    parser.add_argument("--escrow", type=float, metavar="AMOUNT",
                        help="Show the escrow payment flow outline for a "
                             "job amount in naira (no real money moves)")
    parser.add_argument("--example", action="store_true",
                        help="Run the built-in DEMO example search "
                             "(plumbers in Keffi)")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the search details interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the result as JSON")
    args = parser.parse_args(argv)

    if args.escrow is not None:
        try:
            outline = escrow_outline(args.escrow)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 2
        if args.json:
            print(json.dumps(outline, indent=2))
        else:
            _print_escrow(args.escrow)
        return 0

    if args.detail:
        try:
            artisan = get_artisan(args.detail)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 2
        if args.json:
            print(json.dumps(_detail_json(artisan), indent=2))
        else:
            _print_detail(args.detail)
        return 0

    if args.example:
        result = _example()
    elif args.interactive or len(sys.argv) == 1:
        result = _interactive()
    else:
        try:
            result = search_artisans(args.trade, args.area)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 2

    if args.json:
        print(json.dumps(_result_json(result), indent=2))
    else:
        _print_result(result)
    return 0


def _detail_json(artisan: Artisan) -> dict:
    item = score_artisan(artisan)
    return {
        "name": artisan.name,
        "trade": artisan.trade,
        "area": artisan.area,
        "specialty": artisan.specialty,
        "completed_jobs": artisan.completed_jobs,
        "verified_reviews": artisan.verified_reviews,
        "avg_rating": artisan.avg_rating,
        "on_time_rate": artisan.on_time_rate,
        "complaints": artisan.complaints,
        "years_active": artisan.years_active,
        "id_verified": artisan.id_verified,
        "hourly_rate_ngn": artisan.hourly_rate_ngn,
        "trust_score": item.score,
        "band": item.band,
        "reasons": item.reasons,
        "demo": True,
    }


if __name__ == "__main__":
    raise SystemExit(main())
