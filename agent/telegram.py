import json
import os

import requests


def _call(method, **kwargs):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"
    try:
        r = requests.post(url, timeout=60, **kwargs)
        body = r.json()
    except (requests.RequestException, ValueError) as e:
        # Do not print the exception text: it contains the bot token.
        raise RuntimeError(f"telegram {method}: {type(e).__name__}") from None
    if not body.get("ok"):
        raise RuntimeError(f"telegram {method}: {body.get('description')}")
    return body["result"]


def alert(jid, job, result, warnings):
    lines = ["AGENT FURY report", f"{job.get('title')} @ {job.get('company') or 'unknown'}",
             f"Location: {job.get('location') or 'not stated'}",
             f"Match: {result.get('score')}/100. {result.get('reason', '')}",
             f"Missing: {', '.join(map(str, result.get('missing') or [])) or 'none'}",
             "", str(job.get("description") or "")[:1500], "",
             f"Apply: {job.get('url') or 'open the ' + job.get('source', '') + ' alert email'}"]
    if warnings:
        lines.append("CHECK the cover letter, not in your resume: " + ", ".join(warnings))
    buttons = [[{"text": "Applied", "callback_data": f"applied:{jid}"},
                {"text": "Skip", "callback_data": f"skip:{jid}"}]]
    _call("sendMessage", json={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": "\n".join(lines)[:4000],
                               "reply_markup": {"inline_keyboard": buttons}})


def send_file(path):
    with open(path, "rb") as f:
        _call("sendDocument", data={"chat_id": os.environ["TELEGRAM_CHAT_ID"]}, files={"document": f})


def sync_buttons(state):
    """Record button taps made since the last run. Telegram keeps updates for 24 hours."""
    updates = _call("getUpdates", json={"offset": state.get("offset", 0),
                                        "allowed_updates": ["callback_query"]})
    for u in updates:
        state["offset"] = u["update_id"] + 1
        q = u.get("callback_query")
        if not q or str(q["message"]["chat"]["id"]) != os.environ["TELEGRAM_CHAT_ID"]:
            continue
        status, _, jid = q["data"].partition(":")
        if jid in state["jobs"]:
            state["jobs"][jid]["status"] = status
    if updates:
        counts = [j["status"] for j in state["jobs"].values()]
        print("tracker:", json.dumps({s: counts.count(s) for s in set(counts)}))
