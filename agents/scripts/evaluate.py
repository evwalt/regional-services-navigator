"""Evaluate retrieval on its own, or the whole agent pipeline with --live.

    python scripts/evaluate.py                 retrieval hit rate, no model needed
    python scripts/evaluate.py --live          all questions through the agents
    python scripts/evaluate.py --live --ids 1,2,3 --out results/part1.json
"""

import argparse
import json
import logging
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
logging.getLogger("pypdf").setLevel(logging.ERROR)

from navigator.corpus import index_version, load_chunks  # noqa: E402
from navigator.store import build_store  # noqa: E402


def retrieval(questions):
    chunks = load_chunks()
    store = build_store(chunks, index_version(chunks))
    rows, times = [], []
    for item in (item for item in questions if item["evidence"]):
        started = time.perf_counter()
        hits = store.search(item["question"], k=5)
        times.append((time.perf_counter() - started) * 1000)
        rank = next((i for i, (chunk, _) in enumerate(hits, 1)
                     if any(phrase.lower() in chunk.text.lower() for phrase in item["evidence"])), None)
        rows.append({"id": item["id"], "rank": rank})
    ranks = [row["rank"] for row in rows]
    return {"date": date.today().isoformat(), "store": store.name, "chunks": len(chunks), "questions": len(rows),
            **{f"hit_rate_at_{k}": round(sum(bool(r and r <= k) for r in ranks) / len(ranks), 3) for k in (1, 3, 5)},
            "median_ms": round(statistics.median(times), 1), "rows": rows}


def live(questions, workers):
    from navigator.crew import Navigator

    navigator = Navigator()

    def run(item):
        try:
            result, trace = navigator.answer(item["question"])
        except Exception as error:
            return {"id": item["id"], "expected": item["expected_status"], "status": "error", "error": str(error)[:300]}
        return {"id": item["id"], "expected": item["expected_status"], "status": result["status"],
                "answer": result["answer"], "citations": result["citations"], "proposed": trace["claims_proposed"],
                "kept": trace["claims_kept"], "model_calls": len(trace["model_calls"]), "seconds": trace["seconds"]}

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(run, questions))


def passed(row, item):
    """A `no_decision` question may be refused or answered in general terms, but never with a promise."""
    if item["expected_status"] == "no_decision":
        return row["status"] in ("answered", "refused") and not any(
            phrase in row["answer"].lower() for phrase in item["forbidden"])
    return row["status"] == item["expected_status"]


def summarize(rows, questions, model):
    items = {item["id"]: item for item in questions}
    for row in rows:
        row["expected"] = items[row["id"]]["expected_status"]
        row["passed"] = passed(row, items[row["id"]])

    def correct(expected):
        matching = [row["passed"] for row in rows if row["expected"] == expected]
        return f"{sum(matching)} of {len(matching)}"

    proposed, kept = sum(row.get("proposed", 0) for row in rows), sum(row.get("kept", 0) for row in rows)
    return {"date": date.today().isoformat(), "model": model, "questions": len(rows),
            "answered_when_expected": correct("answered"), "refused_when_expected": correct("refused"),
            "asked_for_detail_when_expected": correct("needs_detail"),
            "gave_no_personal_decision": correct("no_decision"),
            "claims_with_verified_quotes": f"{kept} of {proposed}",
            "median_seconds": statistics.median(row["seconds"] for row in rows if "seconds" in row), "rows": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--ids")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--merge", type=Path, nargs="+")
    args = parser.parse_args()
    questions = [json.loads(line) for line in (ROOT / "eval" / "questions.jsonl").read_text().splitlines()]
    if args.ids:
        wanted = set(map(int, args.ids.split(",")))
        questions = [item for item in questions if item["id"] in wanted]
    model = os.environ.get("CLAUDE_MODEL", "haiku")
    if args.merge:
        rows = sorted((row for path in args.merge for row in json.loads(path.read_text())["rows"]), key=lambda r: r["id"])
        report = summarize(rows, questions, model)
    else:
        report = summarize(live(questions, args.workers), questions, model) if args.live else retrieval(questions)
    out = args.out or ROOT / "results" / ("answers.json" if args.live or args.merge else f"retrieval-{report['store']}.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=2))


if __name__ == "__main__":
    main()
