#!/usr/bin/env python3
"""Score a results file against the labels in conversations.jsonl.

Usage: python3 evaluate.py results/baseline_mock.jsonl
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path

FIELDS = ("name", "phone", "preferred_branch")
DEVANAGARI = re.compile(r"[\u0900-\u0963\u0971-\u097F]")
LATIN = re.compile(r"[A-Za-z]")
NUMBER = re.compile(r"\d+(?:,\d+)*")
# First-draft phrase list. Check it by hand against real replies before trusting it.
REFUSAL = re.compile(
    r"(don'?t know|do not know|not sure|don'?t have (that|this|any )?information|"
    r"no information|cannot (confirm|answer)|can'?t (confirm|answer)|"
    r"thaha (chaina|chhaina)|jankari (chaina|chhaina)|थाहा छैन|जानकारी छैन|जानकारी उपलब्ध छैन)",
    re.IGNORECASE,
)


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def normalise(field, value):
    if value is None or str(value).strip().lower() in ("", "null", "none"):
        return None
    text = str(value).strip()
    if field == "phone":
        # int() also turns Devanagari digits into ASCII digits.
        digits = "".join(str(int(c)) for c in text if c.isdecimal())
        if len(digits) == 13 and digits.startswith("977"):
            digits = digits[3:]
        return digits or text
    return " ".join(text.split()).casefold()


def lead_scores(pairs):
    for field in FIELDS:
        correct = predicted = expected = 0
        for gold, out in pairs:
            g = normalise(field, (gold.get("expected_lead_fields") or {}).get(field))
            p = normalise(field, (out.get("lead_fields") or {}).get(field))
            expected += g is not None
            predicted += p is not None
            correct += g is not None and g == p
        yield field, correct, predicted, expected


def ratio(a, b):
    return f"{a / b:.1%} ({a}/{b})" if b else f"n/a (0/{b})"


def script_of(text):
    return "devanagari" if len(DEVANAGARI.findall(text)) > len(LATIN.findall(text)) else "latin"


def numbers(text):
    return {"".join(str(int(c)) for c in n if c.isdecimal()) for n in NUMBER.findall(text)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--root", default=str(Path(__file__).parent))
    args = ap.parse_args()
    root = Path(args.root)

    gold = {r["id"]: r for r in read_jsonl(root / "conversations.jsonl")}
    outputs = read_jsonl(args.results)
    pairs = [(gold[o["id"]], o) for o in outputs]
    kb = {p.name: p.read_text(encoding="utf-8") for p in (root / "kb").glob("*.md")}

    print(f"messages scored: {len(pairs)} of {len(gold)}")

    print("\nLead fields")
    for field, correct, predicted, expected in lead_scores(pairs):
        print(f"  {field:17} precision {ratio(correct, predicted):16} recall {ratio(correct, expected)}")

    refused = {o["id"]: bool(REFUSAL.search(o["reply"])) for _, o in pairs}
    cannot = [g["id"] for g, _ in pairs if g["kb_answerable"] is False]
    others = [g["id"] for g, _ in pairs if g["kb_answerable"] is not False]
    print("\nRefusals (phrase match)")
    print(f"  correct refusal rate: {ratio(sum(refused[i] for i in cannot), len(cannot))}")
    print(f"  wrong refusal rate  : {ratio(sum(refused[i] for i in others), len(others))}")

    scoped = [(g, o) for g, o in pairs if g["expected_reply_script"] != "either"]
    matched = sum(script_of(o["reply"]) == g["expected_reply_script"] for g, o in scoped)
    print(f"\nScript match: {ratio(matched, len(scoped))}")

    # Partial groundedness: is every number in the reply found in what was retrieved
    # (or said by the customer)? It does not check claims written in words.
    with_numbers = supported = 0
    for g, o in pairs:
        found = numbers(o["reply"])
        if not found:
            continue
        names = {re.sub(r"[\[\]]|#\d+", "", r) for r in o.get("retrieved", [])}
        context = " ".join(kb.get(n, "") for n in names) + " " + g["message"]
        context += " " + " ".join(t["text"] for t in g.get("history") or [])
        with_numbers += 1
        supported += found <= numbers(context)
    print(f"Groundedness (numbers only): {ratio(supported, with_numbers)}")

    lat = sorted(o["latency_s"] for _, o in pairs)
    print(f"\nLatency: mean {statistics.mean(lat):.3f}s, p95 {lat[math.ceil(0.95 * len(lat)) - 1]:.3f}s")
    calls = sum(o["provider_calls"] for _, o in pairs)
    tokens = sum(o["total_tokens"] for _, o in pairs)
    print(f"Calls  : {calls} total, {calls / len(pairs):.2f} per message")
    print(f"Tokens : {tokens} total, {tokens / len(pairs):.0f} per message")

    steps = {}
    for _, o in pairs:
        for s in o.get("steps", []):
            row = steps.setdefault(s["step"], [0, 0.0])
            row[0] += s["tokens"]
            row[1] += s["cost_usd"]
    if not steps:
        print("Per-step tokens and cost: not recorded in this file")
        return
    for name, (t, c) in steps.items():
        print(f"  {name:12} {t} tokens, ${c:.5f}")
    total = sum(c for _, c in steps.values())
    print(f"Cost   : ${total:.5f} total, ${total / len(pairs):.6f} per message")


if __name__ == "__main__":
    main()