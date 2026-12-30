# Agent Fury

Finds jobs, scores them against your resume, and sends a tailored resume and cover letter to Telegram.
You press Apply yourself.

## Setup (Windows CMD)

    python -m venv venv
    venv\Scripts\activate.bat
    pip install -r requirements.txt
    python -m unittest discover tests

## 1. Your data
- `master_resume.yaml`: add email and phone, and check every fact.
- `config.yaml`: roles, locations, minimum stipend.

## 2. Accounts
- **Job alerts:** turn on email alerts in Naukri, Indeed and Internshala.
- **Gmail:** enable 2-Step Verification, then create an App Password. A separate Gmail used only for job alerts is safest.
- **Telegram:** create a bot with @BotFather, send it any message, then open
  `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
- **LLM keys:** Gemini, Groq, OpenRouter, Mistral. One is enough to start.

## 3. Local run

    set GEMINI_API_KEY=...
    set TELEGRAM_BOT_TOKEN=...
    set TELEGRAM_CHAT_ID=...
    set GMAIL_USER=...
    set GMAIL_APP_PASSWORD=...
    python main.py

## 4. GitHub
Create a **private** repo, push this folder, and add the same names under
Settings > Secrets and variables > Actions. Then run the workflow once from the Actions tab.

## Limits
- Alert emails carry short descriptions, so scores for those jobs are rough.
- The invented-fact guard is a word check. It can miss things. Read both PDFs before sending.
- "Applied" and "Skip" taps are recorded on the next run.
- Do not add automated login or submit for job sites.
