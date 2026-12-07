"""Check extract_branch against the labelled messages."""
import json

from leads import extract_branch

right = total = 0
for line in open("conversations.jsonl", encoding="utf-8"):
    row = json.loads(line)
    expected = row["expected_lead_fields"]["preferred_branch"]
    got = extract_branch(row["message"])
    total += 1
    if got == expected:
        right += 1
    else:
        print(f"{row['id']}: expected {expected}, got {got} | {row['message']}")
print(f"branch: {right}/{total} match the labels")