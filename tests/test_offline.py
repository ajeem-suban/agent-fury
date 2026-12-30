"""End-to-end run with fake network. Usage: python -m unittest discover tests"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import main
from agent import sources, tailor, telegram

RESUME = main.load_yaml("master_resume.yaml")
RESUME["contact"].update(email="a@b.com", phone="9876543210")
CFG = main.load_yaml("config.yaml")
JOB = {"title": "Python AI Intern", "company": "Acme", "location": "Remote",
       "description": "FastAPI and Kubernetes", "url": "https://x", "source": "lever"}


class Tests(unittest.TestCase):
    def test_filters(self):
        self.assertTrue(tailor.matches(JOB, CFG))
        self.assertFalse(tailor.matches({**JOB, "title": "Senior AI Engineer"}, CFG))
        self.assertFalse(tailor.matches({**JOB, "location": "Delhi"}, CFG))

    def test_guard_blocks_invented_facts(self):
        draft = {"summary": "Kubernetes expert.", "skills": ["Python", "Kubernetes"],
                 "projects": [{"name": "TAMIL-AI.ME", "bullets": ["Served 90000 users."]}],
                 "cover_letter": "I know Kubernetes."}
        clean, warnings = tailor.guard(draft, RESUME, JOB)
        self.assertEqual(clean["skills"], ["Python"])
        self.assertEqual(clean["summary"], RESUME["summary"])
        self.assertEqual(clean["projects"][0]["bullets"], RESUME["projects"][0]["bullets"])
        self.assertIn("kubernetes", warnings)

    def test_links_and_redaction(self):
        text, links = sources.html_to_text('<style>x{}</style><a href="https://j/1">AI Intern</a>')
        self.assertEqual((text, links), (" [L0] \nAI Intern", ["https://j/1"]))
        self.assertNotIn("9876543210", sources.redact("call 9876543210", []))

    def test_pipeline_sends_once(self):
        def fake_llm(providers, system, user):
            self.assertNotIn("9876543210", user)
            if system == tailor.SCORE:
                return {"score": 80, "reason": "fits", "missing": []}
            return {"summary": "", "skills": ["Python"], "projects": [], "cover_letter": "Hello."}

        calls = []
        real_load = main.load_yaml
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(main, "STATE", Path(tmp) / "state.json"), \
             mock.patch.object(main, "load_yaml",
                               lambda n: RESUME if n == "master_resume.yaml" else real_load(n)), \
             mock.patch.object(tailor, "ask_json", fake_llm), \
             mock.patch.object(sources, "from_gmail", lambda *a: [dict(JOB)]), \
             mock.patch.object(telegram, "_call", lambda m, **k: calls.append(m) or []), \
             mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "1"}):
            main.run()
            main.run()
            state = json.loads((Path(tmp) / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(calls.count("sendMessage"), 1)
        self.assertEqual(calls.count("sendDocument"), 2)
        self.assertEqual(len(state["jobs"]), 1)


if __name__ == "__main__":
    unittest.main()
