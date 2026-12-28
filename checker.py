"""ArtisanTrust — trust scores for local artisans (DEMO data).

What this tool does:
  1. Searches a built-in DEMO directory of fictional artisans by
     trade (plumber, electrician, carpenter, painter, welder, tiler)
     and by area.
  2. Gives each artisan a trust score from 0 to 100, with a band
     (TRUSTED / RELIABLE / CAUTION / AVOID) and the reasons behind
     the score, so a customer can see *why* an artisan scored the
     way they did.
  3. Shows an artisan detail view (completed jobs, verified reviews,
     on-time rate, complaints, years active, ID-verified flag, rates).
  4. Outlines an escrow payment flow — how a job payment would be
     held and released on completion. This is an explanation only:
     no real money moves anywhere in this project.

What it does NOT do: there is no live directory of real artisans
behind this tool, and it does not verify any real person's identity,
work history or reviews. Every artisan in the built-in list is
fictional and labelled DEMO, and every figure (jobs, reviews,
on-time rate, complaints, years, rates) is made up. A score here
cannot tell you whether a real artisan is trustworthy. Before
hiring anyone, check their references yourself, see previous work,
and agree the price and the work in writing.

Trust score (explained in full in ``trust_score``):
  score = 40% on-time rate
        + up to 20 for verified reviews (capped at 50 reviews)
        + up to 15 for completed jobs (capped at 100 jobs)
        + up to 10 for years active (capped at 10 years)
        + 10 if ID is verified (demo flag)
        - 8 per complaint, capped at -24
  The result is rounded and clamped to 0-100.

Bands:
  80-100  TRUSTED   — strong demo record on every measure
  60-79   RELIABLE  — solid demo record with something to check
  40-59   CAUTION   — mixed demo record; check references carefully
  0-39    AVOID     — weak demo record; do not hire on this evidence
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Trades
# ---------------------------------------------------------------------------

TRADES = ("plumber", "electrician", "carpenter", "painter", "welder",
          "tiler")

TRADE_LABELS = {
    "plumber": "Plumber",
    "electrician": "Electrician",
    "carpenter": "Carpenter",
    "painter": "Painter",
    "welder": "Welder",
    "tiler": "Tiler",
}

# Free-text spellings the user may type, mapped to a canonical key.
TRADE_ALIASES = {
    "plumber": "plumber",
    "plumbing": "plumber",
    "plumbers": "plumber",
    "electrician": "electrician",
    "electricians": "electrician",
    "electrical": "electrician",
    "sparky": "electrician",
    "carpenter": "carpenter",
    "carpenters": "carpenter",
    "carpentry": "carpenter",
    "painter": "painter",
    "painters": "painter",
    "painting": "painter",
    "welder": "welder",
    "welders": "welder",
    "welding": "welder",
    "tiler": "tiler",
    "tilers": "tiler",
    "tiling": "tiler",
}


def normalise_trade(value: str | None) -> str:
    """Return the canonical trade key for a user-supplied value.

    Raises ValueError for anything that is not a recognised trade.
    """
    cleaned = str(value or "").strip().lower()
    if cleaned in TRADE_ALIASES:
        return TRADE_ALIASES[cleaned]
    raise ValueError(
        f"Unknown trade: {value!r}. Choose one of: "
        + ", ".join(TRADES)
        + "."
    )


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Artisan:
    """One fictional artisan in the DEMO directory."""

    name: str  # always ends with "(DEMO)" — fictional, invented name
    trade: str  # canonical trade key, see TRADES
    area: str  # town/area the fictional artisan is placed in
    completed_jobs: int  # jobs completed (demo figure)
    verified_reviews: int  # verified reviews received (demo figure)
    avg_rating: float  # average review rating out of 5 (demo figure)
    on_time_rate: float  # share of jobs finished on time, % (demo)
    complaints: int  # complaints recorded (demo figure)
    years_active: int  # years working in the trade (demo figure)
    id_verified: bool  # ID verified flag (demo flag, not real verification)
    hourly_rate_ngn: int  # hourly rate in naira (demo figure)
    specialty: str  # short note on the kind of work (demo text)


@dataclass
class ArtisanResult:
    """One artisan in a search result, with score, band and reasons."""

    artisan: Artisan
    score: int  # trust score 0-100
    band: str  # TRUSTED / RELIABLE / CAUTION / AVOID
    reasons: list[str]  # plain-language explanation of the score


@dataclass
class SearchResult:
    """The full result of one artisan search."""

    trade: str | None  # canonical trade key, or None for "any trade"
    area: str | None  # area filter as typed, or None for "any area"
    results: list[ArtisanResult] = field(default_factory=list)
    excluded_other_trade: int = 0
    excluded_other_area: int = 0
    advice: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def trusted(self) -> list[ArtisanResult]:
        """Results in the TRUSTED band."""
        return [r for r in self.results if r.band == "TRUSTED"]


# ---------------------------------------------------------------------------
# DEMO artisan directory (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional artisans for demonstration only. ***
# These people do not exist. Their names were invented for this
# project, and their jobs, reviews, ratings, on-time rates,
# complaints, years active, ID flags and rates are made up, and must
# never be treated as real information about any real person. The
# towns (Keffi, Abuja, Lafia, Makurdi) are real places used only to
# make the demo feel concrete; no real artisan in any of them is
# named here.

DEMO_ARTISANS: list[Artisan] = [
    Artisan(
        name="Emeka Okonkwo (DEMO)",
        trade="plumber",
        area="Keffi",
        completed_jobs=87,
        verified_reviews=46,
        avg_rating=4.8,
        on_time_rate=96,
        complaints=0,
        years_active=9,
        id_verified=True,
        hourly_rate_ngn=5000,
        specialty="Bathroom fittings, pipe leaks and water tanks",
    ),
    Artisan(
        name="Amina Bello (DEMO)",
        trade="electrician",
        area="Abuja",
        completed_jobs=120,
        verified_reviews=50,
        avg_rating=4.9,
        on_time_rate=94,
        complaints=1,
        years_active=12,
        id_verified=True,
        hourly_rate_ngn=6000,
        specialty="House wiring, inverters and solar installation",
    ),
    Artisan(
        name="Suleiman Danladi (DEMO)",
        trade="carpenter",
        area="Keffi",
        completed_jobs=64,
        verified_reviews=30,
        avg_rating=4.4,
        on_time_rate=88,
        complaints=1,
        years_active=7,
        id_verified=True,
        hourly_rate_ngn=4500,
        specialty="Doors, wardrobes and kitchen cabinets",
    ),
    Artisan(
        name="Ngozi Eze (DEMO)",
        trade="painter",
        area="Abuja",
        completed_jobs=45,
        verified_reviews=28,
        avg_rating=4.6,
        on_time_rate=91,
        complaints=0,
        years_active=5,
        id_verified=True,
        hourly_rate_ngn=4000,
        specialty="Interior painting and wall screeding",
    ),
    Artisan(
        name="Ibrahim Abdullahi (DEMO)",
        trade="welder",
        area="Lafia",
        completed_jobs=52,
        verified_reviews=18,
        avg_rating=3.9,
        on_time_rate=82,
        complaints=2,
        years_active=6,
        id_verified=False,
        hourly_rate_ngn=5500,
        specialty="Gates, burglar-proof bars and metal frames",
    ),
    Artisan(
        name="Chinedu Nwosu (DEMO)",
        trade="tiler",
        area="Keffi",
        completed_jobs=38,
        verified_reviews=22,
        avg_rating=4.1,
        on_time_rate=79,
        complaints=2,
        years_active=4,
        id_verified=True,
        hourly_rate_ngn=4500,
        specialty="Floor and wall tiling, bathrooms and kitchens",
    ),
    Artisan(
        name="Fatima Yusuf (DEMO)",
        trade="plumber",
        area="Abuja",
        completed_jobs=71,
        verified_reviews=35,
        avg_rating=4.7,
        on_time_rate=90,
        complaints=0,
        years_active=8,
        id_verified=True,
        hourly_rate_ngn=5500,
        specialty="Plumbing repairs, borehole pumps and drainage",
    ),
    Artisan(
        name="Peter Okafor (DEMO)",
        trade="electrician",
        area="Keffi",
        completed_jobs=25,
        verified_reviews=9,
        avg_rating=3.2,
        on_time_rate=68,
        complaints=3,
        years_active=2,
        id_verified=False,
        hourly_rate_ngn=3500,
        specialty="Socket and switch repairs",
    ),
    Artisan(
        name="Halima Sani (DEMO)",
        trade="painter",
        area="Lafia",
        completed_jobs=58,
        verified_reviews=41,
        avg_rating=4.8,
        on_time_rate=93,
        complaints=0,
        years_active=10,
        id_verified=True,
        hourly_rate_ngn=4500,
        specialty="Exterior painting and POP ceiling finishing",
    ),
    Artisan(
        name="Yusuf Garba (DEMO)",
        trade="welder",
        area="Abuja",
        completed_jobs=93,
        verified_reviews=47,
        avg_rating=4.7,
        on_time_rate=95,
        complaints=1,
        years_active=11,
        id_verified=True,
        hourly_rate_ngn=6000,
        specialty="Stair rails, tank stands and security doors",
    ),
    Artisan(
        name="Blessing Ade (DEMO)",
        trade="carpenter",
        area="Makurdi",
        completed_jobs=19,
        verified_reviews=6,
        avg_rating=3.5,
        on_time_rate=74,
        complaints=1,
        years_active=3,
        id_verified=False,
        hourly_rate_ngn=3000,
        specialty="Furniture repairs and shelving",
    ),
    Artisan(
        name="Samuel Adewale (DEMO)",
        trade="tiler",
        area="Abuja",
        completed_jobs=66,
        verified_reviews=33,
        avg_rating=4.3,
        on_time_rate=86,
        complaints=1,
        years_active=6,
        id_verified=True,
        hourly_rate_ngn=5000,
        specialty="Large-format floor tiles and wall cladding",
    ),
]


# ---------------------------------------------------------------------------
# Trust score
# ---------------------------------------------------------------------------


def trust_band(score: int) -> str:
    """Band for a trust score: TRUSTED / RELIABLE / CAUTION / AVOID."""
    if score >= 80:
        return "TRUSTED"
    if score >= 60:
        return "RELIABLE"
    if score >= 40:
        return "CAUTION"
    return "AVOID"


def trust_score(artisan: Artisan) -> int:
    """Trust score 0-100 for one artisan, from the DEMO figures.

    score = 40% on-time rate
          + up to 20 for verified reviews (capped at 50 reviews)
          + up to 15 for completed jobs (capped at 100 jobs)
          + up to 10 for years active (capped at 10 years)
          + 10 if ID is verified (demo flag)
          - 8 per complaint, capped at -24
    The result is rounded and clamped to 0-100. On-time delivery
    carries the most weight because finishing when promised is the
    clearest sign of a reliable artisan; complaints are the only
    deduction, because a complaint is the strongest warning sign.
    """
    score = (
        0.40 * artisan.on_time_rate
        + 20 * min(artisan.verified_reviews, 50) / 50
        + 15 * min(artisan.completed_jobs, 100) / 100
        + 10 * min(artisan.years_active, 10) / 10
        + (10 if artisan.id_verified else 0)
        - min(artisan.complaints * 8, 24)
    )
    return max(0, min(100, round(score)))


def score_reasons(artisan: Artisan) -> list[str]:
    """Plain-language reasons behind one artisan's trust score.

    One line per scoring component, so the customer can see exactly
    what pushed the score up or down.
    """
    reasons = [
        f"On-time rate {artisan.on_time_rate:g}% "
        f"(+{0.40 * artisan.on_time_rate:.1f} of 40).",
        f"{artisan.verified_reviews} verified review(s) "
        f"(+{20 * min(artisan.verified_reviews, 50) / 50:.1f} of 20).",
        f"{artisan.completed_jobs} completed job(s) "
        f"(+{15 * min(artisan.completed_jobs, 100) / 100:.1f} of 15).",
        f"{artisan.years_active} year(s) active "
        f"(+{10 * min(artisan.years_active, 10) / 10:.1f} of 10).",
    ]
    if artisan.id_verified:
        reasons.append("ID verified (demo flag) (+10).")
    else:
        reasons.append(
            "ID not verified (demo flag) (+0 — ask to see ID and "
            "confirm it before hiring)."
        )
    if artisan.complaints:
        deduction = min(artisan.complaints * 8, 24)
        reasons.append(
            f"{artisan.complaints} complaint(s) recorded "
            f"(-{deduction})."
        )
    else:
        reasons.append("No complaints recorded (no deduction).")
    return reasons


def score_artisan(artisan: Artisan) -> ArtisanResult:
    """Score one artisan and return the result with band and reasons."""
    score = trust_score(artisan)
    return ArtisanResult(
        artisan=artisan,
        score=score,
        band=trust_band(score),
        reasons=score_reasons(artisan),
    )


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


def search_artisans(trade: str | None = None,
                    area: str | None = None) -> SearchResult:
    """Search the DEMO artisan directory by trade and area.

    ``trade`` is a trade key ("plumber", "electrician", ...) or an
    alias such as "plumbing"; pass None or "" for any trade.
    ``area`` is matched as a case-insensitive substring of the
    artisan's area (so "abu" matches "Abuja"); pass None or "" for
    any area. Results are ranked by trust score, highest first.

    Raises ValueError for an unknown trade.
    """
    key = None
    if trade:
        key = normalise_trade(trade)
    area_clean = (area or "").strip().lower() or None

    results: list[ArtisanResult] = []
    excluded_trade = 0
    excluded_area = 0
    for artisan in DEMO_ARTISANS:
        if key is not None and artisan.trade != key:
            excluded_trade += 1
            continue
        if area_clean is not None and area_clean not in artisan.area.lower():
            excluded_area += 1
            continue
        results.append(score_artisan(artisan))

    # Rank: highest trust score first; ties break on more completed jobs.
    results.sort(key=lambda r: (-r.score, -r.artisan.completed_jobs))

    return SearchResult(
        trade=key,
        area=area_clean,
        results=results,
        excluded_other_trade=excluded_trade,
        excluded_other_area=excluded_area,
        advice=_advice(results),
    )


def _advice(results: list[ArtisanResult]) -> list[str]:
    base = [
        "This is DEMO data — these artisans are fictional and every "
        "figure is made up. A score here cannot tell you whether a "
        "real artisan is trustworthy.",
        "Before hiring anyone, check their references yourself, see "
        "previous work, and agree the price and the work in writing.",
        "Never pay the full amount up front. See the escrow outline "
        "for how a payment could be held and released on completion.",
    ]
    if not results:
        return [
            "No DEMO artisan matches that trade and area. Try another "
            "trade, another area, or leave the area blank to see all "
            "artisans in that trade.",
        ] + base
    if not any(r.band in ("TRUSTED", "RELIABLE") for r in results):
        return [
            "No DEMO artisan in this search scores TRUSTED or "
            "RELIABLE. Treat every result with caution and check "
            "references carefully before hiring.",
        ] + base
    return base


def get_artisan(name: str) -> Artisan:
    """Find one DEMO artisan by name (case-insensitive substring).

    Raises ValueError if no artisan matches, or if the name matches
    more than one artisan.
    """
    cleaned = (name or "").strip().lower()
    if not cleaned:
        raise ValueError("Give part of an artisan's name to look up.")
    matches = [a for a in DEMO_ARTISANS if cleaned in a.name.lower()]
    if not matches:
        raise ValueError(
            f"No DEMO artisan matches {name!r}. Try --example or "
            "search by trade and area first."
        )
    if len(matches) > 1:
        names = ", ".join(a.name for a in matches)
        raise ValueError(
            f"{name!r} matches more than one DEMO artisan: {names}. "
            "Be more specific."
        )
    return matches[0]


# ---------------------------------------------------------------------------
# Escrow payment flow (outline only — no real money moves)
# ---------------------------------------------------------------------------

ESCROW_DISPUTE_WINDOW_HOURS = 48


def escrow_outline(job_amount_ngn: float) -> dict:
    """Outline how a job payment would be held and released in escrow.

    This is an explanation only. No money moves anywhere in this
    project, no payment is taken, and no escrow account exists.
    In a real product the money would be held by a licensed payment
    provider, not by this tool.

    ``job_amount_ngn`` must be a positive number (naira).
    """
    try:
        amount = float(job_amount_ngn)
    except (TypeError, ValueError):
        raise ValueError(
            f"Job amount must be a number, got {job_amount_ngn!r}."
        ) from None
    if amount <= 0:
        raise ValueError(
            f"Job amount must be more than zero, got {job_amount_ngn!r}."
        )
    return {
        "demo": True,
        "job_amount_ngn": amount,
        "dispute_window_hours": ESCROW_DISPUTE_WINDOW_HOURS,
        "steps": [
            {
                "step": 1,
                "title": "Agree the job and the price",
                "detail": (
                    "Customer and artisan agree in writing what work "
                    "will be done, the price (₦"
                    f"{amount:,.0f}), and when it must be finished."
                ),
            },
            {
                "step": 2,
                "title": "Customer pays into escrow",
                "detail": (
                    "The customer pays the agreed amount into escrow — "
                    "an account held by a neutral third party (in a "
                    "real product, a licensed payment provider). The "
                    "artisan can see the money is held, but cannot "
                    "take it yet."
                ),
            },
            {
                "step": 3,
                "title": "Artisan does the work",
                "detail": (
                    "The artisan carries out the agreed work. If the "
                    "job has milestones, the amount can be split so "
                    "each milestone is released separately."
                ),
            },
            {
                "step": 4,
                "title": "Customer inspects and confirms",
                "detail": (
                    "The customer inspects the finished work. If it "
                    "matches what was agreed, the customer confirms "
                    "completion. If not, the customer raises a dispute "
                    f"within {ESCROW_DISPUTE_WINDOW_HOURS} hours and "
                    "the money stays held."
                ),
            },
            {
                "step": 5,
                "title": "Escrow releases the payment",
                "detail": (
                    "On confirmation — or when the dispute window "
                    "passes with no dispute — escrow releases the "
                    "payment to the artisan. If a dispute was raised, "
                    "the money stays held until the customer and "
                    "artisan agree a fix, a partial payment, or a "
                    "refund."
                ),
            },
        ],
        "protections": [
            "The artisan is not paid before the work is confirmed, "
            "so the customer is not left out of pocket for unfinished "
            "work.",
            "The customer cannot take the money back once the work "
            "is confirmed, so the artisan is paid for work done.",
            "A dispute pauses the release — neither side can move "
            "the money alone while it is unresolved.",
        ],
        "notes": [
            "OUTLINE ONLY: no real money moves in this project, no "
            "payment is taken, and no escrow account exists.",
            "In a real product the escrow holder would be a licensed "
            "payment provider with its own fees, terms and dispute "
            "process — check those before using one.",
        ],
    }
