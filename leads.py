# Lead capture with plain rules: no model calls.
import re

BUSINESS_NUMBERS = {"014512300", "9801122334"}

WORDS = {
    "shunya": "0", "sunya": "0", "ek": "1", "dui": "2", "do": "2", "teen": "3", "tin": "3",
    "char": "4", "panch": "5", "chha": "6", "sat": "7", "saat": "7",
    "aath": "8", "ath": "8", "nau": "9",
    "शून्य": "0", "एक": "1", "दुई": "2", "तीन": "3", "चार": "4",
    "पाँच": "5", "छ": "6", "सात": "7", "आठ": "8", "नौ": "9",
}
WORD = "(?:" + "|".join(sorted(WORDS, key=len, reverse=True)) + ")"
EDGE = r"A-Za-z\u0900-\u097F"
# Three or more number words in a row. A single "chha" usually means "is".
SPOKEN = re.compile(rf"(?<![{EDGE}]){WORD}(?:[\s,\-]+{WORD}){{2,}}(?![{EDGE}])", re.IGNORECASE)
# Digits, possibly broken up by spaces, dashes or emoji.
RUN = re.compile(rf"\d(?:[^0-9{EDGE}\n]{{0,5}}\d)*")


def spoken_to_digits(match):
    return "".join(WORDS[w.lower()] for w in re.split(r"[\s,\-]+", match.group()))


def extract_phone(message):
    """Return a valid Nepali number from the customer's message, or None."""
    text = SPOKEN.sub(spoken_to_digits, message)
    found = None
    for run in RUN.findall(text):
        digits = "".join(str(int(c)) for c in run if c.isdecimal())
        if len(digits) == 13 and digits.startswith("977"):
            digits = digits[3:]
        mobile = len(digits) == 10 and digits.startswith(("97", "98"))
        landline = len(digits) == 9 and digits.startswith("01")
        if (mobile or landline) and digits not in BUSINESS_NUMBERS:
            found = digits  # keep the last one, in case of a correction
    return found



# Spellings seen in English, Devanagari and romanized Nepali.
BRANCHES = {
    "Thamel": r"th?ame?l|ठमेल|थमेल",
    "Baluwatar": r"balu\s*[wv]a?ta+r|बालु[वव]ाटार|बालुवाटर",
    "Jhamsikhel": r"jh?a[mn]si\s*khel|झम्सिखेल|झाम्सिखेल|झम्सीखेल",
}


def extract_branch(message):
    """Return the branch the customer names, or None if none or more than one."""
    found = [name for name, pattern in BRANCHES.items() if re.search(pattern, message, re.IGNORECASE)]
    return found[0] if len(found) == 1 else None



# A name is captured only after a clear introduction. Missing beats guessing.
NAME_WORD = r"[A-Z][a-z]+"
NEPALI_WORD = r"[\u0900-\u0963\u0971-\u097F]+"
NAME_PATTERNS = [
    rf"(?i:my name is|mero na+m|this is)\s+({NAME_WORD}(?:\s+{NAME_WORD})?)",
    rf"(?i:i am|i'm|i’m)\s+({NAME_WORD}(?:\s+{NAME_WORD})?)",
    rf"मेरो नाम\s+({NEPALI_WORD}(?:\s+{NEPALI_WORD})??)\s*(?:हो|।|,|$)",
    rf"(?<![\u0900-\u097F])म\s+({NEPALI_WORD}(?:\s+{NEPALI_WORD})??)\s+हुँ",
    rf"(?i:\bma)\s+({NAME_WORD}(?:\s+{NAME_WORD})?)\s+(?i:ho|hu|hun)\b",
]
NOT_NAMES = {"Interested", "Looking", "Not", "Here", "Thamel", "Baluwatar", "Jhamsikhel"}


def extract_name(message):
    """Return the name the customer introduces themselves with, or None."""
    for pattern in NAME_PATTERNS:
        match = re.search(pattern, message)
        if match and match.group(1).split()[0] not in NOT_NAMES:
            return match.group(1)
    return None


def extract_leads(message):
    return {
        "name": extract_name(message),
        "phone": extract_phone(message),
        "preferred_branch": extract_branch(message),
    }