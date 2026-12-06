"""Check planned daily paper stock and reservations in SQLite."""
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys

QUERY = Path(__file__).with_name("slack.sql")


def iso_day(text):
    parsed = date.fromisoformat(text).isoformat()
    if text != parsed:
        raise ValueError("Use calendar dates in YYYY-MM-DD form.")
    return parsed


def code(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Use nonblank stock IDs.")
    return text.strip()


def quantity(value, minimum=0):
    if type(value) is not int or not minimum <= value <= 1_000_000_000:
        raise ValueError(f"Sheet counts must be whole numbers from {minimum} to 1000000000.")
    return value


def report(data):
    beginning, through = iso_day(data["asOf"]), iso_day(data["through"])
    if through < beginning or not isinstance(data["stock"], list) or not isinstance(data["movements"], list):
        raise ValueError("Use an ordered date window and stock and movement arrays.")
    stock = [(code(row["stockId"]), quantity(row["onHand"])) for row in data["stock"]]
    movements = []
    for entry in data["movements"]:
        due = iso_day(entry["due"])
        kind = entry["kind"]
        if due < beginning or kind not in ("reserve", "receive"):
            raise ValueError("Use dated reserve or receive movements on or after asOf.")
        amount = quantity(entry["sheets"], 1)
        movements.append((code(entry["stockId"]), due, amount if kind == "receive" else 0,
                          amount if kind == "reserve" else 0))

    with sqlite3.connect(":memory:") as db:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE paper (stock_id TEXT PRIMARY KEY, opening INTEGER NOT NULL);
            CREATE TABLE movements (
                stock_id TEXT NOT NULL REFERENCES paper(stock_id), due TEXT NOT NULL,
                received INTEGER NOT NULL, reserved INTEGER NOT NULL
            );
        """)
        db.executemany("INSERT INTO paper VALUES (?, ?)", stock)
        db.executemany("INSERT INTO movements VALUES (?, ?, ?, ?)", movements)
        rows = db.execute(QUERY.read_text(encoding="utf-8"), {"through": through}).fetchall()

    records = {key: dict(stockId=key, available=start, minimum=start, firstShortDay=None, days=[])
               for key, start in stock}
    for key, day, incoming, reserved, balance in rows:
        current = records[key]
        current["days"].append(dict(day=day, incoming=incoming, reserved=reserved, available=balance))
        current["available"] = balance
        current["minimum"] = min(current["minimum"], balance)
        if balance < 0 and current["firstShortDay"] is None:
            current["firstShortDay"] = day
    return {"asOf": beginning, "through": through, "stock": [records[key] for key in sorted(records)]}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("Usage: python app.py input.json")
        result = report(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
        print(json.dumps(result))
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
