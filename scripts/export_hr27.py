"""Export every "Accompanied a study order ... (House Rule 27)" action to CSV.

An action line qualifies only if it contains BOTH phrases (case-insensitive).

Reads the latest bill_history observation for each bill, so a bill's
current history is used even if it was scraped several times.

Columns:
    bill     bill number, e.g. H2255
    title    bill title
    chamber  branch recorded on the action line (House/Senate/Joint)
    date     action date (YYYY-MM-DD)
    count    how many matching action lines this bill has in total
    text     exact text of the action line
    link     bill page on malegislature.gov

Usage:
    uv run python scripts/export_hr27.py [--db data/beacon.db]
        [--session 194] [--out hr27_actions.csv]
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path

STUDY_PHRASE = "accompanied a study order"
RULE_PHRASE = "house rule 27)"


def matches(text: str) -> bool:
    t = text.lower()
    return STUDY_PHRASE in t and RULE_PHRASE in t

QUERY = """
SELECT o.bill_id, o.payload_json, json_extract(b.payload_json, '$.title')
FROM observations o
LEFT JOIN bills b ON b.session = o.session AND b.bill_id = o.bill_id
WHERE o.kind = 'bill_history'
  AND o.session = :session
  AND o.payload_json LIKE '%' || :study || '%'
  AND o.payload_json LIKE '%' || :rule || '%'
  AND o.observed_at = (
      SELECT MAX(o2.observed_at) FROM observations o2
      WHERE o2.kind = 'bill_history'
        AND o2.session = o.session
        AND o2.bill_id = o.bill_id
  )
"""


def collect(db: Path, session: int) -> list[dict[str, str | int]]:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        rows = conn.execute(QUERY, {"session": session, "study": STUDY_PHRASE, "rule": RULE_PHRASE})
        out: list[dict[str, str | int]] = []
        for bill_id, payload_json, bill_title in rows:
            payload = json.loads(payload_json)["payload"]
            actions = payload["rows"]
            title = bill_title or payload.get("title") or ""
            # Stored histories sometimes repeat a row verbatim (same
            # row_index), so dedupe before counting.
            seen: set[tuple[object, ...]] = set()
            hits = []
            for a in actions:
                if not matches(a.get("raw_text") or ""):
                    continue
                key = (a.get("row_index"), a.get("action_date"), a["raw_text"])
                if key not in seen:
                    seen.add(key)
                    hits.append(a)
            for a in hits:
                out.append(
                    {
                        "bill": bill_id,
                        "title": title,
                        "chamber": a.get("branch") or "",
                        "date": a.get("action_date") or "",
                        "count": len(hits),
                        "text": a["raw_text"],
                        "link": f"https://malegislature.gov/Bills/{session}/{bill_id}",
                    }
                )
    finally:
        conn.close()
    out.sort(key=lambda r: (str(r["date"]), str(r["bill"])))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=Path("data/beacon.db"))
    parser.add_argument("--session", type=int, default=194)
    parser.add_argument("--out", type=Path, default=Path("hr27_actions.csv"))
    args = parser.parse_args()

    records = collect(args.db, args.session)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["bill", "title", "chamber", "date", "count", "text", "link"]
        )
        writer.writeheader()
        writer.writerows(records)

    bills = len({r["bill"] for r in records})
    print(f"Wrote {len(records)} actions across {bills} bills to {args.out}")


if __name__ == "__main__":
    main()
