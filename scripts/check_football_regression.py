"""Compare historical football records against the last published source."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "exports/football_source.json"
RAW = ROOT / "data/raw/football/results.csv"
UPSTREAM = "https://raw.githubusercontent.com/martj42/international_results"
COLUMNS = ("date", "home_team", "away_team", "home_score", "away_score",
           "tournament", "city", "country", "neutral")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def download(url):
    with urlopen(Request(url, headers={"User-Agent": "connected-world"}), timeout=120) as response:
        return response.read()


def records(data):
    reader = csv.DictReader(data.decode("utf-8-sig").splitlines())
    if not set(COLUMNS).issubset(reader.fieldnames or []):
        raise ValueError("Unexpected football CSV schema")
    return Counter(tuple(row[c] for c in COLUMNS) for row in reader)


def historical_diff(old, new):
    previous, candidate = records(old), records(new)
    cutoff = max(row[0] for row in previous)
    historical = Counter({row: n for row, n in candidate.items() if row[0] <= cutoff})
    return previous - historical, historical - previous


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-sha256", default="")
    parser.add_argument("--candidate-ref", required=True)
    args = parser.parse_args()
    baseline = json.loads(BASELINE.read_text())
    old = download(f"{UPSTREAM}/{baseline['ref']}/results.csv")
    if digest(old) != baseline["sha256"]:
        raise SystemExit("Published baseline checksum mismatch")
    new = RAW.read_bytes()
    checksum = digest(new)
    if digest(download(f"{UPSTREAM}/{args.candidate_ref}/results.csv")) != checksum:
        raise SystemExit("Candidate does not match pinned upstream revision")
    removed, added = historical_diff(old, new)
    print(f"Historical removed/revised: {sum(removed.values())}; added/revised: {sum(added.values())}")
    print(f"Candidate SHA256: {checksum}")
    for label, changes in (("REMOVED", removed), ("ADDED", added)):
        for row, count in sorted(changes.items()):
            print(label, count, row)
    if (removed or added) and args.approved_sha256 != checksum:
        raise SystemExit("Historical changes require explicit approval of candidate SHA256")
    BASELINE.write_text(json.dumps({"ref": args.candidate_ref, "sha256": checksum}, indent=2) + "\n")


if __name__ == "__main__":
    main()
