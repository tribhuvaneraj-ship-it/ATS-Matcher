# ATS Resume Matcher

Install dependencies and run locally:

```sh
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

The UI is already built. To change it: `cd frontend && npm install && npm run build`.
For AI writing, set `ANTHROPIC_API_KEY` before starting (resume and JD text are sent to Anthropic).
Without it you get template text. History, including resume text, is stored in `history.db`.

## Render deployment

Render can deploy this repository using `render.yaml`. It installs `requirements.txt`
and starts the app with Gunicorn on Render's assigned port. If configuring the service
manually, use `pip install -r requirements.txt` as the build command and
`gunicorn app:app --bind 0.0.0.0:$PORT` as the start command; remove any old NLTK
downloader command because this version of the app does not use NLTK.
