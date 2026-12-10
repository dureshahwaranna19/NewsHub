# World Affairs Intelligence Hub

A separate Streamlit application for news discovery, geopolitical analysis,
Socratic reasoning practice, and English–Urdu vocabulary learning.

## Features
- Daily briefing and refreshable RSS news feed
- Pakistan, world and economy categories
- AI-generated geopolitical analysis with uncertainty labels
- Socratic analytical questions and answer evaluation
- English vocabulary with Urdu meanings and usage
- Local SQLite storage for vocabulary and practice records

## Requirements
- Python 3.10+
- A Groq API key for AI features
- Internet connection for RSS news

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your key.

```bash
streamlit run app.py
```

## Notes and limitations
- RSS feeds and their availability can change. If a feed stops working, replace its URL in `news.py`.
- “Live News” means the latest entries available from the RSS feeds when refreshed, not a guaranteed real-time wire service.
- The AI only analyses the headline and RSS summary supplied to it. For deeper, article-grounded analysis, paste the full article text where permitted.
- AI analysis is not independent fact-checking. Verify important claims against original reporting and official primary sources.
- Some publishers restrict reuse or scraping. This project uses RSS endpoints and links users to the original publisher.
- Keep API keys private. Never commit `secrets.toml` to GitHub.
- SQLite data is local to the deployment. Streamlit Community Cloud storage may not be durable across all redeployments; use a managed database for persistent multi-device use.
