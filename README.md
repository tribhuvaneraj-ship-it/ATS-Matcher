# ATS Resume Matcher
    pip install -r requirements.txt
    python app.py          # open http://127.0.0.1:5000

The UI is already built. To change it: `cd frontend && npm install && npm run build`.
For AI writing, set `ANTHROPIC_API_KEY` before starting (resume and JD text are sent to Anthropic).
Without it you get template text. History, including resume text, is stored in `history.db`.
