"""Accuracy test: rules only vs AI only vs Sakta combined.

Usage:
    python scripts/evaluate.py data/eval.csv            # needs ANTHROPIC_API_KEY for the AI columns
    python scripts/evaluate.py data/eval.csv --rules-only

The CSV needs columns: text, lang (ru/ky/en), label (scam/normal).
Use real messages that are NOT among the examples in ai.py's prompt, so the test is fair.
Each AI check costs a small amount of API credit (about 60 calls for 60 messages).
Prints a markdown table for the README and Devpost, and saves every answer to
data/eval_results.csv so you can see the mistakes.
"""

import argparse
import asyncio
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ai  # noqa: E402
import checker  # noqa: E402


async def run(rows, use_ai):
    out = []
    for i, row in enumerate(rows, 1):
        text, lang = row["text"], row.get("lang") or "ru"
        rules = checker.local_check(text, lang)
        ai_res = await checker._ai_safe(ai.analyze_text(text, lang)) if use_ai else None
        final = checker.combine(rules, ai_res)
        out.append({
            "text": text[:120], "label": row["label"],
            "rules": rules["risk"], "ai": ai_res["risk"] if ai_res else "",
            "sakta": final["risk"], "ai_reason": ai_res["reason"] if ai_res else "",
        })
        print(f"{i}/{len(rows)}", end="\r", file=sys.stderr)
    return out


def score(results, column):
    scams = [r for r in results if r["label"] == "scam"]
    normal = [r for r in results if r["label"] == "normal"]
    caught = sum(r[column] == "danger" for r in scams)
    false_alarms = sum(r[column] == "danger" for r in normal)
    return f"{caught} / {len(scams)}", f"{false_alarms} / {len(normal)}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    parser.add_argument("--rules-only", action="store_true")
    args = parser.parse_args()

    with open(args.csv_path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("text") and r.get("label") in ("scam", "normal")]
    if not rows:
        sys.exit("No rows with label 'scam' or 'normal' found.")

    use_ai = ai.available() and not args.rules_only
    if not use_ai and not args.rules_only:
        print("No ANTHROPIC_API_KEY: running rules only.", file=sys.stderr)
    results = asyncio.run(run(rows, use_ai))

    lines = ["| System | Scams caught | False alarms |", "| --- | --- | --- |"]
    lines.append("| Keyword rules only | %s | %s |" % score(results, "rules"))
    if use_ai:
        lines.append("| AI only (%s) | %s | %s |" % ((ai.MODEL,) + score(results, "ai")))
        lines.append("| Sakta combined | %s | %s |" % score(results, "sakta"))
    print("\n".join(lines))

    out_path = os.path.join(os.path.dirname(args.csv_path) or ".", "eval_results.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"\nEvery answer saved to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
