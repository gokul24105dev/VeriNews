"""
TruthLens – AI Fake News Research and Verification System
Flask Backend API
"""

import os
import re
import math
import json
import time
import requests
import warnings
from collections import Counter
from flask import Flask, render_template, request, jsonify
try:
    from flask_cors import CORS
    CORS_AVAILABLE = True
except ImportError:
    CORS_AVAILABLE = False

warnings.filterwarnings("ignore")

app = Flask(__name__)
if CORS_AVAILABLE:
    CORS(app)

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
NEWS_API_KEY    = os.getenv("NEWS_API_KEY", "")          # newsapi.org key
GNEWS_API_KEY   = os.getenv("GNEWS_API_KEY", "")         # gnews.io key
SERPAPI_KEY     = os.getenv("SERPAPI_KEY", "")           # serpapi.com key

# ─────────────────────────────────────────────
# NLP UTILITIES (zero-dependency pure Python)
# ─────────────────────────────────────────────

STOP_WORDS = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "is","are","was","were","be","been","being","have","has","had","do",
    "does","did","will","would","could","should","may","might","shall",
    "this","that","these","those","it","its","i","me","my","we","our",
    "you","your","he","his","she","her","they","their","them","there",
    "here","where","when","what","which","who","whom","how","why","not",
    "no","nor","so","yet","both","either","neither","each","few","more",
    "most","other","some","such","than","then","too","very","just","about",
    "above","after","again","against","all","also","any","as","because",
    "before","between","by","can","from","if","into","through","under",
    "up","while","said","say","says","new","one","two","three","year",
    "years","time","times","day","days","s","t","don","over","out","up",
}

SENSATIONAL_PATTERNS = [
    r"\bshocking\b", r"\bblockbuster\b", r"\bexplosive\b", r"\bbreaking\b",
    r"\bOMG\b", r"\bunbelievable\b", r"\bincredible\b",r"\bmiracle\b",
    r"\bsecret\b", r"\bhidden\b", r"\bthey don.t want you\b",
    r"\bwake up\b", r"\bsheeple\b", r"\bplandemic\b", r"\bdeep state\b",
    r"\bfake news\b", r"\bconspiracy\b", r"\bcabal\b", r"\bnwo\b",
    r"\bBIG PHARMA\b", r"\bhoax\b", r"\bpsy.?op\b", r"\bfalse flag\b",
    r"\b100%\b", r"\babsolutely\b", r"\bproven\b", r"\bconfirmed\b",
    r"\bexclusive\b", r"\bviral\b", r"\btrending\b", r"\bmust.?read\b",
    r"\byou won.t believe\b", r"\bwhat they.re hiding\b",
]

def clean_text(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def tokenize(text: str) -> list:
    """Split into words, remove stop-words."""
    return [w for w in clean_text(text).split() if w not in STOP_WORDS and len(w) > 2]

def compute_tfidf(corpus: list) -> list:
    """
    Minimal TF-IDF implementation.
    corpus: list of strings
    Returns list of dicts {term: tfidf_score}
    """
    N = len(corpus)
    tokenized = [tokenize(doc) for doc in corpus]
    
    # Document frequency
    df = Counter()
    for tokens in tokenized:
        df.update(set(tokens))
    
    vectors = []
    for tokens in tokenized:
        tf = Counter(tokens)
        total = len(tokens) or 1
        vec = {}
        for term, count in tf.items():
            idf = math.log((N + 1) / (df[term] + 1)) + 1
            vec[term] = (count / total) * idf
        vectors.append(vec)
    return vectors

def cosine_similarity(vec_a: dict, vec_b: dict) -> float:
    """Cosine similarity between two TF-IDF dicts."""
    common = set(vec_a) & set(vec_b)
    if not common:
        return 0.0
    dot = sum(vec_a[t] * vec_b[t] for t in common)
    mag_a = math.sqrt(sum(v**2 for v in vec_a.values()))
    mag_b = math.sqrt(sum(v**2 for v in vec_b.values()))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)

def detect_sensational_score(text: str) -> float:
    """Return a 0-1 score for sensational / clickbait language."""
    hits = sum(
        1 for p in SENSATIONAL_PATTERNS
        if re.search(p, text, re.IGNORECASE)
    )
    return min(hits / 5.0, 1.0)

def keyword_extract(text: str, top_n: int = 6) -> list:
    """Return top N keywords by term frequency."""
    tokens = tokenize(text)
    freq = Counter(tokens)
    return [w for w, _ in freq.most_common(top_n)]

# ─────────────────────────────────────────────
# NEWS FETCHING LAYER
# ─────────────────────────────────────────────

def fetch_newsapi(query: str, max_results: int = 5) -> list:
    """Fetch from newsapi.org (requires API key)."""
    if not NEWS_API_KEY:
        return []
    try:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "language": "en",
            "sortBy": "relevancy",
            "pageSize": max_results,
            "apiKey": NEWS_API_KEY,
        }
        r = requests.get(url, params=params, timeout=8)
        r.raise_for_status()
        articles = r.json().get("articles", [])
        return [
            {
                "title": a.get("title", ""),
                "summary": a.get("description", ""),
                "url": a.get("url", ""),
                "source": a.get("source", {}).get("name", "NewsAPI"),
                "published": a.get("publishedAt", ""),
            }
            for a in articles if a.get("title")
        ]
    except Exception as e:
        app.logger.warning(f"NewsAPI error: {e}")
        return []

def fetch_gnews(query: str, max_results: int = 5) -> list:
    """Fetch from gnews.io (requires API key)."""
    if not GNEWS_API_KEY:
        return []
    try:
        url = "https://gnews.io/api/v4/search"
        params = {
            "q": query,
            "lang": "en",
            "max": max_results,
            "token": GNEWS_API_KEY,
        }
        r = requests.get(url, params=params, timeout=8)
        r.raise_for_status()
        articles = r.json().get("articles", [])
        return [
            {
                "title": a.get("title", ""),
                "summary": a.get("description", ""),
                "url": a.get("url", ""),
                "source": a.get("source", {}).get("name", "GNews"),
                "published": a.get("publishedAt", ""),
            }
            for a in articles if a.get("title")
        ]
    except Exception as e:
        app.logger.warning(f"GNews error: {e}")
        return []

def fetch_factcheck_org(query: str) -> list:
    """
    Scrape FactCheck.org search results.
    Returns lightweight article stubs.
    """
    try:
        search_url = f"https://www.factcheck.org/?s={requests.utils.quote(query)}"
        headers = {"User-Agent": "Mozilla/5.0 (compatible; TruthLensBot/1.0)"}
        r = requests.get(search_url, headers=headers, timeout=8)
        # Extract titles and links via simple regex (no BS4 dependency)
        titles = re.findall(
            r'<h2 class="entry-title"[^>]*><a href="([^"]+)"[^>]*>([^<]+)</a>',
            r.text
        )
        results = []
        for url, title in titles[:4]:
            results.append({
                "title": title.strip(),
                "summary": "Fact-check article from FactCheck.org",
                "url": url,
                "source": "FactCheck.org",
                "published": "",
            })
        return results
    except Exception as e:
        app.logger.warning(f"FactCheck.org scrape error: {e}")
        return []

def fetch_snopes(query: str) -> list:
    """Attempt to search Snopes for related fact-checks."""
    try:
        search_url = f"https://www.snopes.com/?s={requests.utils.quote(query)}"
        headers = {"User-Agent": "Mozilla/5.0 (compatible; TruthLensBot/1.0)"}
        r = requests.get(search_url, headers=headers, timeout=8)
        titles = re.findall(
            r'<a class="outer_article_link_wrapper"[^>]*href="([^"]+)"[^>]*title="([^"]+)"',
            r.text
        )
        results = []
        for url, title in titles[:3]:
            results.append({
                "title": title.strip(),
                "summary": "Fact-check article from Snopes.com",
                "url": url,
                "source": "Snopes.com",
                "published": "",
            })
        return results
    except Exception as e:
        app.logger.warning(f"Snopes scrape error: {e}")
        return []

def gather_articles(claim: str) -> list:
    """
    Aggregate articles from all sources.
    Returns deduplicated list of article dicts.
    """
    keywords = keyword_extract(claim, top_n=5)
    query = " ".join(keywords[:4]) if keywords else claim[:100]

    all_articles = []
    all_articles.extend(fetch_newsapi(query))
    all_articles.extend(fetch_gnews(query))
    all_articles.extend(fetch_factcheck_org(query))
    all_articles.extend(fetch_snopes(query))

    # Deduplicate by URL
    seen_urls = set()
    unique = []
    for a in all_articles:
        if a["url"] and a["url"] not in seen_urls:
            seen_urls.add(a["url"])
            unique.append(a)

    return unique[:12]  # cap at 12 sources

# ─────────────────────────────────────────────
# DECISION ENGINE
# ─────────────────────────────────────────────

def analyze_claim(claim: str, articles: list) -> dict:
    """
    Core verification logic.
    Returns dict with status, confidence, scores, summary.
    """
    sensational_score = detect_sensational_score(claim)
    keywords = keyword_extract(claim, top_n=8)

    # --- Similarity scoring ---
    if articles:
        corpus = [claim] + [
            f"{a['title']} {a['summary']}" for a in articles
        ]
        vectors = compute_tfidf(corpus)
        claim_vec = vectors[0]
        similarities = [
            cosine_similarity(claim_vec, vectors[i + 1])
            for i in range(len(articles))
        ]
    else:
        similarities = []

    avg_sim = sum(similarities) / len(similarities) if similarities else 0.0
    max_sim = max(similarities) if similarities else 0.0

    # Identify fact-check sources
    fact_check_sources = {"FactCheck.org", "Snopes.com", "PolitiFact", "Reuters Fact Check"}
    fc_articles = [
        a for a in articles
        if a.get("source", "") in fact_check_sources
    ]

    # --- Confidence calculation ---
    # Base: similarity to trusted articles
    confidence = avg_sim * 60 + max_sim * 40  # weighted
    confidence = min(confidence * 100, 95)    # scale 0-95

    # Penalise sensational language
    confidence -= sensational_score * 20

    # Boost if fact-checkers found matching results
    if fc_articles:
        confidence += 10

    # Ensure 0-95 range
    confidence = max(5.0, min(confidence, 95.0))

    # --- Status determination ---
    if len(articles) == 0:
        status = "Unverifiable"
        status_code = "unverifiable"
        color = "gray"
    elif fc_articles and max_sim > 0.15:
        status = "Fact-Checked"
        status_code = "fact_checked"
        color = "blue"
    elif avg_sim > 0.25 and sensational_score < 0.4:
        status = "Likely Verified"
        status_code = "verified"
        color = "green"
    elif avg_sim > 0.10 or len(articles) >= 3:
        status = "Needs Verification"
        status_code = "uncertain"
        color = "yellow"
    else:
        status = "Potentially False"
        status_code = "false"
        color = "red"

    # --- AI Explanation ---
    explanation_parts = []
    if len(articles) == 0:
        explanation_parts.append(
            "No related articles were found in our news sources for this claim. "
            "This may be because the claim is too recent, too niche, or fabricated."
        )
    else:
        explanation_parts.append(
            f"We found {len(articles)} related article(s) from various sources. "
        )
        if max_sim > 0.3:
            explanation_parts.append(
                "Several articles show strong textual overlap with the claim, suggesting it may be grounded in real reporting."
            )
        elif avg_sim > 0.1:
            explanation_parts.append(
                "There is moderate similarity with existing coverage, but not enough to confirm accuracy."
            )
        else:
            explanation_parts.append(
                "The claim shows low similarity to verified reporting, which warrants caution."
            )

    if sensational_score > 0.4:
        explanation_parts.append(
            "⚠️ The language used contains multiple sensational or emotionally charged phrases, a common pattern in misinformation."
        )
    elif sensational_score > 0.15:
        explanation_parts.append(
            "Some mildly sensational wording was detected; approach with healthy scepticism."
        )

    if fc_articles:
        explanation_parts.append(
            f"✅ {len(fc_articles)} dedicated fact-check source(s) (e.g. FactCheck.org, Snopes) have covered a related topic."
        )

    explanation_parts.append(
        "⚠️ TruthLens provides AI-assisted analysis, not absolute truth. Always cross-reference with primary sources."
    )

    explanation = " ".join(explanation_parts)

    # --- Research summary ---
    top_articles = sorted(
        zip(articles, similarities if similarities else [0]*len(articles)),
        key=lambda x: x[1], reverse=True
    )[:6]

    sources = [
        {
            "title": a["title"],
            "summary": a["summary"] or "No summary available.",
            "url": a["url"],
            "source": a["source"],
            "published": a.get("published", ""),
            "similarity": round(sim * 100, 1),
        }
        for a, sim in top_articles
    ]

    return {
        "status": status,
        "status_code": status_code,
        "color": color,
        "confidence": round(confidence, 1),
        "sensational_score": round(sensational_score * 100, 1),
        "avg_similarity": round(avg_sim * 100, 1),
        "keywords": keywords,
        "explanation": explanation,
        "sources": sources,
        "total_sources_found": len(articles),
        "fact_check_sources": len(fc_articles),
    }

# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/verify", methods=["POST"])
def verify():
    """
    POST /verify
    Body: { "news": "<claim text>" }
    Returns: JSON verification result
    """
    data = request.get_json(force=True, silent=True) or {}
    claim = (data.get("news") or "").strip()

    if not claim:
        return jsonify({"error": "No news text provided."}), 400
    if len(claim) < 15:
        return jsonify({"error": "Please provide a more detailed claim (at least 15 characters)."}), 400
    if len(claim) > 2000:
        return jsonify({"error": "Claim is too long. Please keep it under 2000 characters."}), 400

    start = time.time()

    # 1. Gather articles
    articles = gather_articles(claim)

    # 2. NLP analysis + decision
    result = analyze_claim(claim, articles)
    result["processing_time"] = round(time.time() - start, 2)
    result["claim_preview"] = claim[:200]

    return jsonify(result)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "version": "1.0.0"})


if __name__ == "__main__":
    print("=" * 55)
    print("  TruthLens – AI Fake News Verification System")
    print("  http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, port=5000)
