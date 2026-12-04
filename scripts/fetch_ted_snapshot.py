"""Fetch a fresh snapshot of public EU procurement awards from TED into data/.

    python scripts/fetch_ted_snapshot.py

Queries the anonymous TED Search API v3 for the 100 most recent contract award notices
from German buyers in CPV divisions 31 (electrical equipment), 34 (transport equipment)
and 42 (industrial machinery). Writes data/ted_deu_industrial_awards.csv and a .meta.json
with the retrieval time. Values a buyer did not publish stay empty: nothing is estimated.
"""

from __future__ import annotations

import csv
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
CSV_PATH = DATA / "ted_deu_industrial_awards.csv"
META_PATH = DATA / "ted_deu_industrial_awards.meta.json"
URL = "https://api.ted.europa.eu/v3/notices/search"
QUERY = (
    "buyer-country=DEU AND notice-type=can-standard "
    "AND classification-cpv IN (31000000 34000000 42000000) SORT BY publication-date DESC"
)
FIELDS = [
    "publication-number",
    "publication-date",
    "buyer-name",
    "notice-title",
    "classification-cpv",
    "total-value",
    "total-value-cur",
    "tender-value",
    "tender-value-cur",
    "winner-name",
]
COLUMNS = [
    "notice_number",
    "publication_date",
    "buyer",
    "title",
    "cpv",
    "cpv_division",
    "winners",
    "awarded_value",
    "value_basis",
    "currency",
    "url",
]


def _first_text(d: dict | None) -> str | None:
    """English or German text from TED's per-language dict."""
    if not d:
        return None
    for lang in ("eng", "deu", *d):
        v = d.get(lang)
        if v:
            return v[0] if isinstance(v, list) else v
    return None


def _real(v: object) -> bool:
    # TED uses 0, 0.01, 1 and -1 as placeholders for values the buyer did not publish.
    if v in (None, "", []):
        return False
    return float(v[0] if isinstance(v, list) else v) > 1


def normalise(n: dict) -> dict:
    total = n.get("total-value")
    tenders = [float(v) for v in n.get("tender-value") or [] if _real(v)]
    if _real(total):  # the notice total (BT-161) when published
        value, basis = float(total[0] if isinstance(total, list) else total), "total-value"
    elif tenders:  # else the sum of the per-lot winning tenders
        value, basis = round(sum(tenders), 2), "tender-value"
    else:
        value, basis = None, None
    cpvs = list(dict.fromkeys(n.get("classification-cpv") or []))
    winners = n.get("winner-name") or {}
    names = list(dict.fromkeys(winners.get("deu") or [w for ws in winners.values() for w in ws]))
    currency = (n.get("tender-value-cur") or n.get("total-value-cur") or [None])[0]
    return {
        "notice_number": n["publication-number"],
        "publication_date": n["publication-date"][:10],
        "buyer": _first_text(n.get("buyer-name")),
        "title": _first_text(n.get("notice-title")),
        "cpv": cpvs[0] if cpvs else None,
        "cpv_division": next((c[:2] for c in cpvs if c[:2] in ("31", "34", "42")), None),
        "winners": " | ".join(names),
        "awarded_value": value,
        "value_basis": basis,
        "currency": currency if value is not None else None,
        "url": f"https://ted.europa.eu/en/notice/-/detail/{n['publication-number']}",
    }


def main() -> None:
    body = json.dumps({"query": QUERY, "fields": FIELDS, "limit": 100, "page": 1}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:  # fixed public endpoint
        data = json.load(resp)
    rows = [normalise(n) for n in data["notices"]]
    DATA.mkdir(exist_ok=True)
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    META_PATH.write_text(
        json.dumps(
            {
                "source": URL,
                "query": QUERY,
                "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "total_matching": data.get("totalNoticeCount"),
                "notices": len(rows),
            },
            indent=2,
        )
        + "\n"
    )
    print(f"{len(rows)} notices, {sum(r['awarded_value'] is not None for r in rows)} with a published value")


if __name__ == "__main__":
    main()
