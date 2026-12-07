"""Check extract_name against the labelled messages."""
import json

from leads import extract_name

right = total = 0
for line in open("conversations.jsonl", encoding="utf-8"):
    row = json.loads(line)
    expected = row["expected_lead_fields"]["name"]
    got = extract_name(row["message"])
    total += 1
    if got == expected:
        right += 1
    else:
        print(f"{row['id']}: expected {expected}, got {got} | {row['message']}")
print(f"name: {right}/{total} match the labels")