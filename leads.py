"""Lead capture with plain rules: no model calls."""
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