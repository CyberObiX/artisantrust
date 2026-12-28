# ArtisanTrust

A small tool that helps a customer find a trustworthy plumber,
electrician, carpenter, painter, welder or tiler — and understand
*why* that artisan scored the way they did — before hiring.

## The problem

Finding a trustworthy plumber or electrician is word of mouth and
luck. There is no simple way to compare artisans: one neighbour
recommends someone, another warns you off them, and you have no
record of who finishes on time, who has complaints against them,
or who has actually done the work before.

This tool shows how such a check would work: search a directory by
trade and area, and each artisan gets a trust score from 0 to 100
with a band — TRUSTED, RELIABLE, CAUTION or AVOID — and the reasons
behind the score. It also shows an artisan detail view (jobs,
reviews, rates) and outlines an escrow payment flow: how a job
payment would be held and released on completion, so neither side
has to trust the other blindly.

## What it checks

| Check | Why it matters |
| --- | --- |
| Trade and area | Only artisans in the trade you need, in the area you choose, are listed; the rest are counted, not hidden silently |
| On-time rate | The biggest part of the score (40 points) — finishing when promised is the clearest sign of a reliable artisan |
| Verified reviews | Up to 20 points — more verified reviews means more customers vouching for the work |
| Completed jobs | Up to 15 points — a longer track record of finished work |
| Years active | Up to 10 points — experience in the trade |
| ID verified | 10 points — the artisan's ID has been checked (demo flag) |
| Complaints | The only deduction: −8 per complaint, capped at −24 — complaints are the strongest warning sign |

The score is transparent: **score = 40% on-time rate + up to 20 for
verified reviews (capped at 50) + up to 15 for completed jobs
(capped at 100) + up to 10 for years active (capped at 10) + 10 if
ID is verified − 8 per complaint (capped at −24)**, rounded and
clamped to 0–100. Every result lists the reason for each part of
the score, so nothing is a black box.

Bands:

- **TRUSTED (80–100)** — strong demo record on every measure.
- **RELIABLE (60–79)** — solid demo record with something to check.
- **CAUTION (40–59)** — mixed demo record; check references
  carefully.
- **AVOID (0–39)** — weak demo record; do not hire on this
  evidence.

The escrow outline (see `escrow_outline` in `checker.py`, or run
`python cli.py --escrow 50000`) explains the five steps: agree the
job and price, customer pays into escrow, artisan does the work,
customer inspects and confirms, escrow releases the payment — with
a 48-hour dispute window in which the money stays held. It is an
outline only: no real money moves anywhere in this project.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/artisantrust.git
cd artisantrust
```

## Run

**Command line — the built-in DEMO example (plumbers in Keffi):**

```bash
python cli.py --example
```

**Command line — your own search:**

```bash
python cli.py --trade plumber --area Keffi
python cli.py --trade electrician --area Abuja
python cli.py --trade welder
```

**Command line — artisan detail view:**

```bash
python cli.py --detail Emeka
```

**Command line — escrow payment flow outline:**

```bash
python cli.py --escrow 50000
```

**Command line — interactive (prompts for everything):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --example --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8017
```

## Example

```bash
$ python cli.py --example

Trade: Plumber — Area: Keffi (DEMO data)
================================================================

[TRUSTED] Emeka Okonkwo (DEMO) — Plumber, Keffi — Trust score 89/100
  Bathroom fittings, pipe leaks and water tanks (DEMO data)
  Jobs: 87 | Verified reviews: 46 | Rating: 4.8/5 | On-time: 96% | Complaints: 0 | Years active: 9 | ID verified: Yes | Rate: ₦5,000/hr
  Why this score:
    - On-time rate 96% (+38.4 of 40).
    - 46 verified review(s) (+18.4 of 20).
    - 87 completed job(s) (+13.1 of 15).
    - 9 year(s) active (+9.0 of 10).
    - ID verified (demo flag) (+10).
    - No complaints recorded (no deduction).

1 of 1 artisan(s) score TRUSTED; 11 DEMO artisan(s) are in another trade; 1 in another area.

What to do:
  - This is DEMO data — these artisans are fictional and every figure is made up. A score here cannot tell you whether a real artisan is trustworthy.
  - Before hiring anyone, check their references yourself, see previous work, and agree the price and the work in writing.
  - Never pay the full amount up front. See the escrow outline for how a payment could be held and released on completion.
```

All artisan names, jobs, reviews, ratings, on-time rates,
complaints, years, ID flags and rates in the examples are fictional
DEMO data. No real artisan, person or organisation is named.

## Project structure

```
artisantrust/
├── checker.py             # search engine, trust scores, escrow outline (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8017)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **All data is fictional DEMO data.** The twelve artisans, their
  names, trades, areas, jobs, reviews, ratings, on-time rates,
  complaints, years active, ID flags, specialties and rates were
  invented for this project so the search and scoring logic can be
  demonstrated and tested. No real artisan, person or organisation
  is named anywhere in this project.
- **It does not verify anyone.** There is no live directory of real
  artisans behind this tool, and it does not check any real
  person's identity, work history or reviews. The "ID verified"
  flag is a demo flag on a fictional person, not a real check.
- **A score here cannot tell you whether a real artisan is
  trustworthy.** A TRUSTED band means "trusted in the fictional
  demo data", nothing more. Before hiring anyone, check their
  references yourself, see previous work, and agree the price and
  the work in writing.
- **The escrow flow is an outline only.** No real money moves
  anywhere in this project, no payment is taken, and no escrow
  account exists. In a real product the money would be held by a
  licensed payment provider with its own fees, terms and dispute
  process.
- **It cannot book, hire or pay an artisan**, and it cannot contact
  one for you. Rates are demo figures, not real prices.
- **Areas are demo labels**, not measured locations — they do not
  account for how far an artisan will actually travel or how long
  the journey takes.

## Notes and limits

- The trust score is a simple, explained formula — it is a way to
  order a short demo list, not a background check. In the real
  world, a score is only as good as the data behind it, and this
  project has no real data at all.
- The demo directory deliberately includes a spread of scores,
  including three artisans in the AVOID band, so the low end of the
  scale is shown honestly rather than hidden.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
