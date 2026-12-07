"""How often is a correct document retrieved? New search vs the old bot's search."""
import json
from collections import defaultdict

import baseline
from search import Index

index = Index("kb")
kb = baseline.load_kb()
scores = defaultdict(lambda: [0, 0, 0])  # language: [old hits, new hits, total]
for line in open("conversations.jsonl", encoding="utf-8"):
    row = json.loads(line)
    expected = set(row["kb_doc_ids"] or [])
    if not expected:
        continue
    old = {c[1:].split("#")[0] for c in baseline.retrieve(row["message"], kb)}
    new = set(index.search(row["message"]))
    for key in (row["lang_mode"], "all"):
        scores[key][0] += bool(expected & old)
        scores[key][1] += bool(expected & new)
        scores[key][2] += 1
    if not expected & new:
        print(f"missed {row['id']}: {row['message']}")
print("language   old (top 5 chunks)   new (top 3 docs)")
for key, (old, new, total) in scores.items():
    print(f"{key:10} {old}/{total:<17} {new}/{total}")