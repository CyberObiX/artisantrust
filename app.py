"""Web UI for ArtisanTrust (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8017
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
artisan data is fictional DEMO data — this tool does not verify any
real artisan, and a score here cannot tell you whether a real
artisan is trustworthy. Before hiring anyone, check their
references yourself, see previous work, and agree the price and
the work in writing. The escrow flow is an outline only: no real
money moves anywhere in this project.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    TRADE_LABELS,
    TRADES,
    escrow_outline,
    get_artisan,
    score_artisan,
    search_artisans,
)

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>ArtisanTrust — find a trustworthy artisan (DEMO)</title>
<style>
body {{ font-family: sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input[type=text], select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
.band {{ font-weight: bold; }}
.trusted {{ color: #1a7f37; }}
.reliable {{ color: #1a6fb3; }}
.caution {{ color: #9a6700; }}
.avoid {{ color: #b3261e; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.4em 0.6em; text-align: left; }}
</style></head>
<body>
<h1>ArtisanTrust</h1>
<p>Finding a trustworthy plumber or electrician is usually word of
mouth and luck. Pick a trade and an area, and see each artisan's
trust score — with the reasons behind it — before you hire.
Everything runs on this computer — nothing you enter leaves it.</p>
<p class="demo"><b>DEMO DATA WARNING:</b> every artisan listed here
is fictional and every figure (jobs, reviews, on-time rate,
complaints, years, rates) is made up, for demonstration only. There
is no live directory of real artisans behind this tool. A score here
<b>cannot</b> tell you whether a real artisan is trustworthy —
check references yourself, see previous work, and agree the price
and the work in writing. The escrow flow is an outline only: no real
money moves anywhere in this project.</p>
<form method="post" action="/">
  <label>Trade needed
    <select name="trade">
      {options}
    </select></label>
  <label>Area (e.g. Keffi — leave blank for any area)
    <input type="text" name="area" value="{area}"></label>
  <button type="submit">Search for an artisan</button>
</form>
{result}
</body></html>
"""

RESULT_HTML = """<hr>
<h2>Results — {trade} in {area}</h2>
<p>{summary}</p>
<table>
<tr><th>Artisan (DEMO)</th><th>Trade</th><th>Area</th>
<th>Trust score</th><th>Band</th><th>Jobs</th><th>Reviews</th>
<th>On-time</th><th>Rate</th></tr>
{rows}
</table>
<h2>What to do</h2>
<ul>{advice}</ul>
"""

ROW_HTML = """<tr><td><a href="/?artisan={name}">{display}</a></td>
<td>{trade}</td><td>{area}</td><td>{score}/100</td>
<td class="band {css}">{band}</td><td>{jobs}</td><td>{reviews}</td>
<td>{ontime:g}%</td><td>₦{rate:,}/hr</td></tr>
"""

BAND_CSS = {
    "TRUSTED": "trusted",
    "RELIABLE": "reliable",
    "CAUTION": "caution",
    "AVOID": "avoid",
}

DETAIL_HTML = """<hr>
<h2>{name} — {trade}, {area}</h2>
<p><b>Trust score: {score}/100 — <span class="band {css}">{band}</span></b></p>
<p>{specialty} (DEMO data)</p>
<table>
<tr><th>Completed jobs</th><td>{jobs}</td></tr>
<tr><th>Verified reviews</th><td>{reviews} (average rating {rating:g}/5)</td></tr>
<tr><th>On-time rate</th><td>{ontime:g}%</td></tr>
<tr><th>Complaints</th><td>{complaints}</td></tr>
<tr><th>Years active</th><td>{years}</td></tr>
<tr><th>ID verified</th><td>{idv} (demo flag — not real verification)</td></tr>
<tr><th>Rate</th><td>₦{rate:,}/hour (demo figure)</td></tr>
</table>
<h3>Why this score</h3>
<ul>{reasons}</ul>
<h3>How escrow would protect this job</h3>
<p>The payment for this job would be held in escrow and released
only when the work is confirmed. <a href="/?escrow={rate}">See the
escrow flow outline</a> (outline only — no real money moves).</p>
<p><a href="/">Back to search</a></p>
"""

ESCROW_HTML = """<hr>
<h2>Escrow payment flow — outline only (DEMO, no real money)</h2>
<p>Job amount: <b>₦{amount:,.0f}</b> &nbsp;|&nbsp; Dispute window:
<b>{window} hours</b></p>
<ol>{steps}</ol>
<h3>How this protects both sides</h3>
<ul>{protections}</ul>
<h3>Notes</h3>
<ul>{notes}</ul>
<p><a href="/">Back to search</a></p>
"""


def _render_result(result) -> str:
    trade = TRADE_LABELS[result.trade] if result.trade else "Any trade"
    area = result.area.title() if result.area else "any area"
    if not result.results:
        summary = ("No DEMO artisan matches that trade and area. "
                   "Try another trade, another area, or leave the "
                   "area blank.")
    else:
        summary = (
            f"{len(result.trusted)} of {len(result.results)} "
            f"artisan(s) score TRUSTED; "
            f"{result.excluded_other_trade} DEMO artisan(s) are in "
            f"another trade; {result.excluded_other_area} in another "
            f"area."
        )
    rows = "".join(
        ROW_HTML.format(
            name=urllib.parse.quote(item.artisan.name),
            display=html.escape(item.artisan.name),
            trade=html.escape(TRADE_LABELS[item.artisan.trade]),
            area=html.escape(item.artisan.area),
            score=item.score,
            band=html.escape(item.band),
            css=BAND_CSS[item.band],
            jobs=item.artisan.completed_jobs,
            reviews=item.artisan.verified_reviews,
            ontime=item.artisan.on_time_rate,
            rate=item.artisan.hourly_rate_ngn,
        )
        for item in result.results
    )
    advice = "".join(
        f"<li>{html.escape(a)}</li>" for a in result.advice
    )
    return RESULT_HTML.format(
        trade=html.escape(trade),
        area=html.escape(area),
        summary=html.escape(summary),
        rows=rows,
        advice=advice,
    )


def _render_detail(name: str) -> str:
    try:
        artisan = get_artisan(name)
    except ValueError as exc:
        return ("<hr><p><b>Error:</b> "
                f"{html.escape(str(exc))}</p>"
                '<p><a href="/">Back to search</a></p>')
    item = score_artisan(artisan)
    reasons = "".join(
        f"<li>{html.escape(r)}</li>" for r in item.reasons
    )
    return DETAIL_HTML.format(
        name=html.escape(artisan.name),
        trade=html.escape(TRADE_LABELS[artisan.trade]),
        area=html.escape(artisan.area),
        score=item.score,
        band=html.escape(item.band),
        css=BAND_CSS[item.band],
        specialty=html.escape(artisan.specialty),
        jobs=artisan.completed_jobs,
        reviews=artisan.verified_reviews,
        rating=artisan.avg_rating,
        ontime=artisan.on_time_rate,
        complaints=artisan.complaints,
        years=artisan.years_active,
        idv="Yes" if artisan.id_verified else "No",
        rate=artisan.hourly_rate_ngn,
        reasons=reasons,
    )


def _render_escrow(amount_text: str) -> str:
    try:
        outline = escrow_outline(amount_text)
    except ValueError as exc:
        return ("<hr><p><b>Error:</b> "
                f"{html.escape(str(exc))}</p>"
                '<p><a href="/">Back to search</a></p>')
    steps = "".join(
        f"<li><b>{html.escape(s['title'])}</b> — "
        f"{html.escape(s['detail'])}</li>"
        for s in outline["steps"]
    )
    protections = "".join(
        f"<li>{html.escape(p)}</li>" for p in outline["protections"]
    )
    notes = "".join(
        f"<li>{html.escape(n)}</li>" for n in outline["notes"]
    )
    return ESCROW_HTML.format(
        amount=outline["job_amount_ngn"],
        window=outline["dispute_window_hours"],
        steps=steps,
        protections=protections,
        notes=notes,
    )


def _trade_options(selected: str) -> str:
    rows = ['<option value=""{}>Any trade</option>'.format(
        " selected" if not selected else "")]
    for key in TRADES:
        sel = " selected" if key == selected else ""
        rows.append(
            f'<option value="{key}"{sel}>'
            f"{html.escape(TRADE_LABELS[key])}</option>"
        )
    return "\n".join(rows)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, trade="", area="", result="") -> str:
        return FORM_HTML.format(
            options=_trade_options(trade),
            area=html.escape(area),
            result=result,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        if "artisan" in query:
            self._send(self._page(result=_render_detail(
                query["artisan"][0])))
        elif "escrow" in query:
            self._send(self._page(result=_render_escrow(
                query["escrow"][0])))
        else:
            self._send(self._page())

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        trade = get("trade") or ""
        area = get("area") or ""
        try:
            result = search_artisans(trade or None, area or None)
            rendered = _render_result(result)
        except ValueError as exc:
            rendered = (
                "<hr><p><b>Error:</b> "
                f"{html.escape(str(exc))}</p>"
                "<p>Check the trade and area and try again.</p>"
            )
        self._send(self._page(trade=trade, area=area, result=rendered))


def main() -> None:
    parser = argparse.ArgumentParser(description="ArtisanTrust web UI")
    parser.add_argument("--port", type=int, default=8017)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
