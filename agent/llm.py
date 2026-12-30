import json
import os
import time

import requests


def parse_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    return json.loads(text[start:end + 1])


def ask_json(providers, system, user):
    """Try each provider in order until one returns a JSON object."""
    errors = []
    for p in providers:
        key = os.getenv(p["key"])
        if not key:
            continue
        for attempt in range(2):
            try:
                r = requests.post(
                    p["url"],
                    headers={"Authorization": f"Bearer {key}"},
                    json={"model": p["model"], "temperature": 0.2,
                          "messages": [{"role": "system", "content": system},
                                       {"role": "user", "content": user}]},
                    timeout=90,
                )
                if r.status_code == 429 and attempt == 0:
                    time.sleep(20)
                    continue
                r.raise_for_status()
                return parse_json(r.json()["choices"][0]["message"]["content"])
            except (requests.RequestException, ValueError, KeyError, TypeError) as e:
                errors.append(f"{p['name']}: {type(e).__name__} {str(e)[:120]}")
                break
    raise RuntimeError("all providers failed: " + ("; ".join(errors) or "no API keys set"))
