# TruthLens – AI Fake News Research & Verification System

A full-stack AI-powered web application that accepts a news claim, researches it
across multiple online sources, applies NLP analysis, and returns a structured
verification verdict with confidence score and source links.

---

## 📁 Project Structure

```
truthlens/
├── app.py                  # Flask backend – API routes + NLP engine
├── requirements.txt        # Python dependencies
├── templates/
│   └── index.html          # Main frontend page
└── static/
    ├── style.css           # Styling (dark/light theme)
    └── script.js           # Frontend logic (fetch, render)
```

---

## 🚀 Quick Start

### 1. Clone / download the project

```bash
cd truthlens
```

### 2. (Recommended) Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate.bat       # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional) Add API keys for richer results

The app works **without any API keys** using public fact-check scrapers
(FactCheck.org, Snopes). For broader news coverage, add keys:

```bash
# macOS / Linux
export NEWS_API_KEY="your_newsapi_org_key"
export GNEWS_API_KEY="your_gnews_io_key"

# Windows (cmd)
set NEWS_API_KEY=your_newsapi_org_key
set GNEWS_API_KEY=your_gnews_io_key
```

| Service | Free tier | Sign up |
|---|---|---|
| NewsAPI | 100 req/day | https://newsapi.org |
| GNews   | 100 req/day | https://gnews.io   |

### 5. Run the application

```bash
python app.py
```

Open your browser at **http://127.0.0.1:5000**

---

## 🔬 How It Works

### Backend Pipeline (`app.py`)

```
User Claim
    │
    ▼
Keyword Extraction   ← NLP tokenisation + stop-word removal
    │
    ▼
Multi-Source Fetch   ← NewsAPI · GNews · FactCheck.org · Snopes
    │
    ▼
TF-IDF Vectorisation ← Pure Python, no external ML libraries needed
    │
    ▼
Cosine Similarity    ← Claim vs. each retrieved article
    │
    ▼
Sensational Language ← Regex patterns for clickbait / conspiracy terms
    │
    ▼
Decision Engine      ← Weighted confidence score → verdict label
    │
    ▼
JSON Response        → { status, confidence, explanation, sources, … }
```

### Verdict Labels

| Label | Meaning |
|---|---|
| ✅ Likely Verified | Strong article overlap, low sensational language |
| 🔎 Needs Verification | Some matching coverage, inconclusive |
| ❌ Potentially False | Weak evidence, high sensational score |
| 🔬 Fact-Checked | Dedicated fact-checker sources matched the claim |
| ❓ Unverifiable | No related articles found |

---

## 🌐 API Reference

### `POST /verify`

**Request body (JSON):**
```json
{ "news": "Your news claim here." }
```

**Response:**
```json
{
  "status":               "Likely Verified",
  "status_code":          "verified",
  "confidence":           72.4,
  "sensational_score":    10.0,
  "avg_similarity":       28.3,
  "total_sources_found":  7,
  "fact_check_sources":   1,
  "keywords":             ["vaccine", "trial", "efficacy"],
  "explanation":          "We found 7 related articles…",
  "sources": [
    {
      "title":      "Article headline",
      "summary":    "Short description",
      "url":        "https://...",
      "source":     "Reuters",
      "published":  "2025-03-15T09:00:00Z",
      "similarity": 45.2
    }
  ],
  "processing_time": 1.83
}
```

### `GET /health`
Returns `{"status": "ok", "version": "1.0.0"}`

---

## ⚙️ Configuration

| Env Variable   | Default | Description             |
|---|---|---|
| `NEWS_API_KEY` | `""`    | newsapi.org API key     |
| `GNEWS_API_KEY`| `""`    | gnews.io API key        |
| `FLASK_DEBUG`  | `True`  | Enable debug mode       |

---

## 🛠 Extending the System

- **Add transformers**: Replace TF-IDF with `sentence-transformers` for
  semantic similarity — install `sentence-transformers` and swap the
  `compute_tfidf` / `cosine_similarity` calls in `analyze_claim()`.
- **Add a database**: Log every claim + result to SQLite for history tracking.
- **Add caching**: Use `functools.lru_cache` or Redis to cache article results
  for repeated queries.
- **Deploy**: Use `gunicorn app:app` behind Nginx for production.

---

## ⚠️ Disclaimer

TruthLens is an **AI-assisted research tool**, not a professional fact-checker.
Verification verdicts are based on statistical text similarity and should not
be taken as absolute truth. Always consult authoritative primary sources.

---

## 📄 License

MIT – free to use, modify, and distribute.
