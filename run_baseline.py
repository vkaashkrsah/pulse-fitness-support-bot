"""Run the unchanged baseline with pauses, and record tokens and cost per step.

Usage: python3 run_baseline.py --out results/baseline_outputs.jsonl
"""
import os
import tempfile
import time
from pathlib import Path

import openai

import baseline

PAUSE = float(os.environ.get("PAUSE", 30))  # seconds, for free-plan rate limits
PRICE_IN = float(os.environ.get("PRICE_IN", 0))  # US dollars per million tokens
PRICE_OUT = float(os.environ.get("PRICE_OUT", 0))
STEPS = {
    "You are a data extraction": "extract",
    "What language": "language",
    "You are a helpful": "reply",
    "Translate the reply": "translate",
    "Rewrite the reply": "shorten",
}
calls = []


def make_client(*args, **kwargs):
    client = RealOpenAI(*args, max_retries=10, **kwargs)
    create = client.chat.completions.create

    def recorded(**request):
        response = create(**request)
        prompt = request["messages"][0]["content"]
        step = next((name for start, name in STEPS.items() if prompt.startswith(start)), "other")
        used = response.usage
        cost = (used.prompt_tokens * PRICE_IN + used.completion_tokens * PRICE_OUT) / 1e6
        calls.append({"step": step, "tokens": used.total_tokens, "cost_usd": cost})
        return response

    client.chat.completions.create = recorded
    return client


def paced(*args):
    time.sleep(PAUSE)  # outside the baseline's own timer
    calls.clear()
    result = original(*args)
    result["steps"] = list(calls)
    return result


RealOpenAI = openai.OpenAI
openai.OpenAI = make_client
original = baseline.handle_message
baseline.handle_message = paced
START = int(os.environ.get("START", 1))  # resume from this message number
if START > 1:
    rest = Path(tempfile.gettempdir()) / "rest.jsonl"
    lines = baseline.CONVERSATIONS.read_text(encoding="utf-8").splitlines()
    rest.write_text("\n".join(lines[START - 1:]), encoding="utf-8")
    baseline.CONVERSATIONS = rest
baseline.main()