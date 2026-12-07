"""Knowledge base search with BM25 and a small Nepali glossary: no model calls."""
import math
import re
from collections import Counter
from pathlib import Path

# Maps Nepali and romanized words to the English words used in the documents.
GLOSSARY = {
    "price fee cost monthly membership": "शुल्क मूल्य कति महिनाको मासिक सदस्यता kati parcha parchha paisa mahina much",
    "open hours": "खुल्छ बन्द समय khulcha khulchha baje banda",
    "location branch": "कहाँ kaha kahaa",
    "sauna": "सौना",
    "payment pay instalment": "तिर्न भुक्तानी किस्ता किस्तामा tirna bhuktani kista",
    "free trial": "निःशुल्क परीक्षण nishulka",
    "age pregnant health": "वर्ष वर्षको छोरा छोरी गर्भवती चोट umer barsa",
    "class yoga boxing schedule": "योग बक्सिङ क्लास कक्षा",
    "women only": "महिला महिलाका mahila",
    "amenities sell": "प्रोटिन पाउडर बेच्नुहुन्छ",
    "personal training trainer": "प्रशिक्षक प्रशिक्षण",
    "cancel refund": "रद्द फिर्ता radda firta",
    "freeze": "रोक्न",
    "parking": "पार्किङ",
    "sunday": "आइतबार aaitabar",
    "tuesday": "मङ्गलबार mangalbar",
}
LOOKUP = {word: english.split() for english, words in GLOSSARY.items() for word in words.split()}
TOKEN = re.compile(r"[a-z0-9]+|[\u0900-\u0963\u0966-\u097F]+")


def tokens(text):
    out = []
    for word in TOKEN.findall(text.lower()):
        out.append(word[:-1] if len(word) > 3 and word.endswith("s") else word)
        out.extend(tokens(" ".join(LOOKUP[word])) if word in LOOKUP else [])
    return out


class Index:
    def __init__(self, kb_dir=Path(__file__).parent / "kb"):
        self.docs = {p.name: p.read_text(encoding="utf-8") for p in sorted(Path(kb_dir).glob("*.md"))}
        # The file name and title are strong clues, so count them three times.
        self.counts = {}
        for name, text in self.docs.items():
            head = name + " " + text.split("\n", 1)[0]
            self.counts[name] = Counter(tokens(text)) + Counter(tokens(head) * 3)
        self.average = sum(sum(c.values()) for c in self.counts.values()) / len(self.counts)
        self.df = Counter(word for c in self.counts.values() for word in c)

    def search(self, query, top_k=3):
        scores = {}
        for name, counts in self.counts.items():
            length = sum(counts.values())
            score = 0.0
            for word in set(tokens(query)):
                tf = counts.get(word, 0)
                if tf:
                    idf = math.log(1 + (len(self.counts) - self.df[word] + 0.5) / (self.df[word] + 0.5))
                    score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * length / self.average))
            if score:
                scores[name] = score
        return sorted(scores, key=scores.get, reverse=True)[:top_k]