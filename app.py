import io, json, os, re, sqlite3, urllib.request
from datetime import datetime
from xml.sax.saxutils import escape
from flask import Flask, request, jsonify, send_file
from PyPDF2 import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__, static_folder="frontend/dist", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

SKILLS = {g: s.split(",") for g, s in {
 "Languages": "javascript,typescript,python,java,c++,sql,html,css",
 "Frontend": "react,next.js,redux,vite,tailwind,bootstrap,responsive design",
 "Backend": "node.js,express,flask,django,fastapi,spring boot,rest api,graphql,jwt,microservices,kafka",
 "Data & AI": "mongodb,mysql,postgresql,firebase,machine learning,deep learning,nlp,llm,tensorflow,pytorch,pandas,numpy,scikit-learn,opencv,langchain,rag",
 "Tools": "git,github,docker,kubernetes,aws,azure,ci/cd,postman,figma,linux,testing,agile"}.items()}
ALIASES = {"react": "react(\\.?js)?", "next.js": "next\\.?js", "node.js": "node(\\.?js)?", "express": "express(\\.?js)?",
 "rest api": "rest(ful)?[ -]?apis?", "html": "html5?", "css": "css3?", "llm": "llms?", "mongodb": "mongo(db)?"}
SECTIONS = {"Contact": r"[\w.+-]+@[\w-]+\.\w+", "Summary": r"summary|objective|profile", "Education": r"education",
 "Experience": r"experience|internship", "Projects": r"projects?", "Skills": r"skills", "Certifications": r"certifications?|certificates?", "Achievements": r"achievements?|awards?"}

def read_pdf(f):
    try: text = "\n".join(p.extract_text() or "" for p in PdfReader(f).pages)
    except Exception: raise ValueError(f"Could not read {f.filename}. Upload a valid PDF.")
    if not text.strip(): raise ValueError(f"{f.filename} has no selectable text (it may be a scan).")
    return text

def skills_in(text):
    t = text.lower()
    return {s for g in SKILLS.values() for s in g if re.search(rf"(?<![\w]){ALIASES.get(s, re.escape(s))}(?![\w+])", t)}

def analyze(resume, jd, name):
    have, need = skills_in(resume), skills_in(jd)
    found = {k: bool(re.search(p if k == "Contact" else rf"(?im)^\W*[\w &]{{0,20}}({p})\b.{{0,25}}$", resume)) for k, p in SECTIONS.items()}
    m = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform([resume, jd])
    words, numbers = len(resume.split()), len(re.findall(r"\d+%|\d+\+", resume))
    parts = {"Skills": (round(50 * len(have & need) / len(need)) if need else 0, 50),
             "Wording similarity": (min(20, round(cosine_similarity(m[0], m[1])[0][0] * 80)), 20),
             "Sections": (round(20 * min(sum(found.values()), 6) / 6), 20),
             "Length and metrics": ((5 if 250 <= words <= 900 else 2) + min(5, numbers), 10)}
    missing = sorted(need - have)
    tips = [f"Add {s} only if you have really used it, with a project that shows it." for s in missing[:5]]
    tips += [f"Add a {k} section." for k, v in found.items() if not v and k != "Achievements"]
    if numbers < 3: tips.append("Quantify results (users, % faster, data size).")
    if not 250 <= words <= 900: tips.append(f"Your resume has {words} words; aim for 250-900.")
    return {"name": name, "score": sum(v for v, _ in parts.values()), "breakdown": [{"label": k, "got": v, "max": x} for k, (v, x) in parts.items()],
            "matched": sorted(have & need), "missing": missing, "sections": found, "tips": tips,
            "gap": [{"group": g, "need": len(need & set(s)), "have": len(need & have & set(s))} for g, s in SKILLS.items() if need & set(s)]}

def db():
    c = sqlite3.connect("history.db")
    c.execute("create table if not exists h(id integer primary key, at text, data text)")
    return c

@app.errorhandler(ValueError)
def bad(e): return jsonify(error=str(e)), 400

@app.get("/")
def home(): return app.send_static_file("index.html")

@app.post("/api/analyze")
def run():
    files, jdf = request.files.getlist("resumes"), request.files.get("jd")
    if not files or not jdf: raise ValueError("Choose at least one resume and a job description.")
    jd, out = read_pdf(jdf), []
    for f in files:
        text = read_pdf(f)
        r = analyze(text, jd, f.filename) | {"resume": text, "jd": jd, "role": jdf.filename.rsplit(".", 1)[0]}
        c = db()
        with c: r["id"] = c.execute("insert into h(at,data) values(?,?)", (datetime.now().isoformat(" ", "minutes"), json.dumps(r))).lastrowid
        c.close(); out.append(r)
    return jsonify(sorted(out, key=lambda r: -r["score"]))

def load(i):
    row = db().execute("select data from h where id=?", (i,)).fetchone()
    if not row: raise ValueError("That analysis no longer exists.")
    return json.loads(row[0]) | {"id": i}

@app.get("/api/history")
def history():
    return jsonify([{"id": i, "at": a, **{k: json.loads(d)[k] for k in ("name", "role", "score")}} for i, a, d in db().execute("select * from h order by id desc limit 50")])

@app.get("/api/history/<int:i>")
def one(i): return jsonify(load(i))

@app.post("/api/generate/<int:i>/<kind>")
def generate(i, kind):
    r = load(i); skills = ", ".join(r["matched"][:6]) or "the skills in my resume"
    task = {"cover": "Write a concise cover letter.", "questions": "Write 10 interview questions with a short hint for each.",
            "suggest": "Suggest specific resume improvements, rewriting weak bullets."}.get(kind)
    if not task: raise ValueError("Unknown request.")
    key = os.getenv("ANTHROPIC_API_KEY")
    if key:
        body = {"model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5"), "max_tokens": 4000, "messages": [{"role": "user",
                "content": f"{task} Never invent experience. Plain text.\n\nRESUME:\n{r['resume']}\n\nJOB:\n{r['jd']}"}]}
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
              {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as res:
                return jsonify(source="AI", text="".join(b.get("text", "") for b in json.load(res)["content"]))
        except Exception as e: raise ValueError(f"AI request failed: {e}")
    if kind == "cover": text = f"Dear Hiring Manager,\n\nI am applying for the {r['role']} position. My background includes {skills}, which matches your requirements.\n\n[Describe one project: what you built and the result.]\n\nI would welcome the chance to discuss how I can contribute.\n\nSincerely,\n[Your name]"
    elif kind == "questions": text = "\n".join([f"{n}. Describe how you used {s} in a project. What was hard?" for n, s in enumerate((r["matched"] + r["missing"])[:8], 1)] + ["Why this role?", "Tell me about a bug you found difficult."])
    else: text = "\n".join(r["tips"])
    return jsonify(source="Template (set ANTHROPIC_API_KEY for AI writing)", text=text)

@app.get("/api/report/<int:i>")
def report(i):
    r, s, buf = load(i), getSampleStyleSheet(), io.BytesIO()
    P = lambda t, st="BodyText": Paragraph(escape(str(t)), s[st])
    story = [P("ATS Match Report", "Title"), P(f"{r['name']} vs {r['role']}"), P(f"Score: {r['score']}/100", "Heading1")]
    for title, lines in [("Score breakdown", [f"{b['label']}: {b['got']}/{b['max']}" for b in r["breakdown"]]),
        ("Matched keywords", [", ".join(r["matched"]) or "None"]), ("Missing keywords", [", ".join(r["missing"]) or "None"]),
        ("Resume sections", [f"{k}: {'found' if v else 'not found'}" for k, v in r["sections"].items()]),
        ("Skills gap", [f"{g['group']}: {g['have']} of {g['need']}" for g in r["gap"]]), ("Suggestions", r["tips"])]:
        story += [P(title, "Heading2")] + [P(x) for x in lines]
    SimpleDocTemplate(buf).build(story); buf.seek(0)
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=f"ats-report-{i}.pdf")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
