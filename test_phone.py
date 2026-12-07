"""Check extract_phone against the labelled messages."""
import json

from leads import extract_phone

right = total = 0
for line in open("conversations.jsonl", encoding="utf-8"):
    row = json.loads(line)
    expected = row["expected_lead_fields"]["phone"]
    got = extract_phone(row["message"])
    total += 1
    if got == expected:
        right += 1
    else:
        print(f"{row['id']}: expected {expected}, got {got} | {row['message']}")
print(f"phone: {right}/{total} match the labels")