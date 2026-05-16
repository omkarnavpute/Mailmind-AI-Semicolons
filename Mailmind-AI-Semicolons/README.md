# MailMind - Gmail + Multi-Provider AI Integration (Example Implementation)

This updated example implements:
- Gmail OAuth (InstalledAppFlow) to fetch emails from a user's Gmail account (interactive local flow).
- Multi-provider AI integration: direct OpenAI usage and optional LangChain integration if you install LangChain.

IMPORTANT: This is a developer/student example. Do NOT use in production without adding secure storage, error handling, rate limiting, and proper OAuth consent configuration.

## What changed vs the dummy example
- `mail_client.py` now supports Gmail OAuth using a `client_secret.json` file and stores OAuth tokens in `token.json`.
- `app.py` UI now provides an input to upload your Gmail OAuth `client_secret.json` or specify its path.
- `ai_provider.py` now supports OpenAI directly and can be swapped to LangChain LLM wrappers if you install LangChain.

## Quick local setup (fetch real Gmail emails)
1. Create Python virtual environment and activate it:
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Windows PowerShell: venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   Required libraries include `streamlit`, `google-auth`, `google-auth-oauthlib`, `google-api-python-client`, `openai`, and optionally `langchain`.
3. Prepare Google OAuth credentials:
   - Go to Google Cloud Console -> APIs & Services -> Credentials.
   - Create OAuth 2.0 Client ID of type **Desktop app** (or Web if you host) and download the JSON. Save it as `client_secret.json`.
   - If you plan to deploy, configure OAuth consent screen and authorized redirect URIs.
4. Run the app:
   ```bash
   streamlit run app.py
   ```
   In the Streamlit sidebar choose **Gmail** mode and either upload the `client_secret.json` file or paste a local path to it.
   The first time you run, a browser window will open for Google OAuth consent. After consenting, credentials will be stored in `token.json` in the project folder.

## Notes on scopes and token storage
- Scopes used: `gmail.readonly`, `gmail.modify`, `gmail.compose` (the example uses readonly + basic compose scope). Adjust scopes to least privilege you need.
- `token.json` is stored locally — keep it secure. For production use, use secure server-side storage or a secrets manager.

## AI provider setup
- For OpenAI: set `OPENAI_API_KEY` in your environment or in `.env` file.
- To enable LangChain wrappers, install `langchain` and a supported LLM connector. Edit `ai_provider.py` as needed for your provider.

## Files of interest
- `app.py` — Streamlit UI and orchestration
- `mail_client.py` — Gmail OAuth + fetch logic
- `ai_provider.py` — Multi-provider LLM wrapper
- `prioritizer.py` — same explainable scoring
- `.env.example` — environment variables sample

If you want, I can now:
- A) Walk you step-by-step through creating Google OAuth credentials with screenshots.
- B) Add full LangChain example code for OpenAI + Anthropic (requires API keys and library versions).
- C) Package and send a short script to automatically register the Gmail API and create credentials (can't run automatically for you).

Which follow-up would you like? (A/B/C)    


## ✨ New Features
- **Promotional Filtering**: Hide newsletters/offers using content keywords and sender hints.
- **Time-based Filtering**: Filter emails within a selectable timeframe (1 hour up to multiple days).


### Timezone
Set `TIMEZONE=Asia/Kolkata` in `.env` to show dates in IST. Defaults to IST if unset.
