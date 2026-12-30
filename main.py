import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import yaml

from agent import sources, tailor, telegram

ROOT = Path(__file__).parent
STATE = ROOT / "data" / "state.json"


def load_yaml(name):
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))


def save(state):
    old = (date.today() - timedelta(days=60)).isoformat()
    for key in ("seen", "emails"):
        state[key] = {k: v for k, v in state[key].items() if v >= old}
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")


def run():
    cfg, resume = load_yaml("config.yaml"), load_yaml("master_resume.yaml")
    if "CHANGE_ME" in json.dumps(resume["contact"]):
        sys.exit("Fill in email and phone in master_resume.yaml first.")
    providers = cfg["providers"]
    state = {"seen": {}, "emails": {}, "jobs": {}, "queue": []}
    if STATE.exists():
        state.update(json.loads(STATE.read_text(encoding="utf-8")))
    telegram.sync_buttons(state)

    c = resume["contact"]
    private = [c["name"], *c["name"].split()]
    found = sources.from_gmail(cfg["gmail"], providers, private, state["emails"])
    found += sources.from_boards(cfg["greenhouse"], cfg["lever"])

    queued = {j["id"] for j in state["queue"]}
    for job in found:
        job["id"] = sources.job_id(job.get("company"), job.get("title"), job.get("location"))
        if job["id"] not in state["seen"] and job["id"] not in queued and tailor.matches(job, cfg):
            job["description"] = str(job.get("description") or "")[:4000]
            state["queue"].append(job)
            queued.add(job["id"])
    save(state)  # keep extracted jobs even if something below fails

    sent = scored = failed = 0
    for job in list(state["queue"]):
        if scored >= cfg["max_scored_per_run"] or sent >= cfg["max_alerts_per_run"]:
            break
        scored += 1
        try:
            result = tailor.score(providers, job, resume)
            if float(result.get("score", 0)) >= cfg["min_score"]:
                draft, warnings = tailor.tailor(providers, job, resume)
                with tempfile.TemporaryDirectory() as tmp:
                    files = tailor.render(Path(tmp), resume, draft, job)
                    telegram.alert(job["id"], job, result, warnings)
                    for f in files:
                        telegram.send_file(f)
                state["jobs"][job["id"]] = {"title": job["title"], "company": job.get("company"),
                                            "url": job.get("url"), "status": "sent",
                                            "date": date.today().isoformat()}
                sent += 1
            state["seen"][job["id"]] = date.today().isoformat()
            state["queue"].remove(job)
        except (RuntimeError, ValueError, TypeError) as e:
            failed += 1
            print("job failed, will retry:", job.get("title"), e)
        save(state)
    print(f"found={len(found)} scored={scored} sent={sent} failed={failed} queued={len(state['queue'])}")
    if failed and failed == scored:
        sys.exit("Every job failed. Check API keys and Telegram settings.")


if __name__ == "__main__":
    run()
