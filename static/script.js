/**
 * TruthLens – Frontend Script
 * Handles: theme toggle, textarea state,
 *          fetch → /verify, result rendering.
 */

"use strict";

// ── DOM refs ──────────────────────────────
const newsInput      = document.getElementById("newsInput");
const charCount      = document.getElementById("charCount");
const verifyBtn      = document.getElementById("verifyBtn");
const loadingState   = document.getElementById("loadingState");
const loadStep       = document.getElementById("loadStep");
const errorState     = document.getElementById("errorState");
const errorMsg       = document.getElementById("errorMsg");
const resultsSection = document.getElementById("resultsSection");
const themeToggle    = document.getElementById("themeToggle");

// Result sub-elements
const verdictBanner   = document.getElementById("verdictBanner");
const verdictIcon     = document.getElementById("verdictIcon");
const verdictStatus   = document.getElementById("verdictStatus");
const ringFill        = document.getElementById("ringFill");
const confValue       = document.getElementById("confValue");
const metSources      = document.getElementById("metSources");
const metSimilarity   = document.getElementById("metSimilarity");
const metSensational  = document.getElementById("metSensational");
const metFactCheck    = document.getElementById("metFactCheck");
const aiExplanation   = document.getElementById("aiExplanation");
const keywordsContainer = document.getElementById("keywordsContainer");
const sourcesContainer  = document.getElementById("sourcesContainer");

// ── Theme Toggle ──────────────────────────
const THEME_KEY = "truthlens_theme";

function applyTheme(theme) {
  document.body.classList.toggle("light", theme === "light");
  localStorage.setItem(THEME_KEY, theme);
}

themeToggle.addEventListener("click", () => {
  const isLight = document.body.classList.contains("light");
  applyTheme(isLight ? "dark" : "light");
});

// Restore saved theme
applyTheme(localStorage.getItem(THEME_KEY) || "dark");

// ── Char counter ──────────────────────────
newsInput.addEventListener("input", () => {
  charCount.textContent = newsInput.value.length;
});

// ── Example chips ─────────────────────────
document.querySelectorAll(".example-chip").forEach(chip => {
  chip.addEventListener("click", () => {
    newsInput.value = chip.dataset.text;
    charCount.textContent = newsInput.value.length;
    newsInput.focus();
  });
});

// ── Loading step messages ─────────────────
const LOAD_STEPS = [
  "🔍 Searching news databases…",
  "📡 Querying fact-check sources…",
  "🧠 Running NLP similarity analysis…",
  "📊 Calculating confidence scores…",
  "✅ Preparing your results…",
];

let loadStepIndex = 0;
let loadStepInterval = null;

function startLoadingSteps() {
  loadStepIndex = 0;
  loadStep.textContent = LOAD_STEPS[0];
  loadStepInterval = setInterval(() => {
    loadStepIndex = (loadStepIndex + 1) % LOAD_STEPS.length;
    loadStep.textContent = LOAD_STEPS[loadStepIndex];
    loadStep.style.animation = "none";
    requestAnimationFrame(() => {
      loadStep.style.animation = "";
    });
  }, 1800);
}

function stopLoadingSteps() {
  clearInterval(loadStepInterval);
  loadStepInterval = null;
}

// ── UI helpers ────────────────────────────
function showEl(el)  { el.classList.remove("hidden"); }
function hideEl(el)  { el.classList.add("hidden"); }

function setLoading(on) {
  verifyBtn.disabled = on;
  if (on) {
    showEl(loadingState);
    startLoadingSteps();
    hideEl(errorState);
    hideEl(resultsSection);
  } else {
    hideEl(loadingState);
    stopLoadingSteps();
    verifyBtn.disabled = false;
  }
}

function showError(msg) {
  errorMsg.textContent = msg;
  showEl(errorState);
  hideEl(loadingState);
  hideEl(resultsSection);
}

// ── Status metadata map ───────────────────
const STATUS_META = {
  verified:     { icon: "✅", label: "Likely Verified",     cssClass: "status-verified"     },
  uncertain:    { icon: "🔎", label: "Needs Verification",  cssClass: "status-uncertain"    },
  false:        { icon: "❌", label: "Potentially False",   cssClass: "status-false"        },
  fact_checked: { icon: "🔬", label: "Fact-Checked",        cssClass: "status-fact_checked" },
  unverifiable: { icon: "❓", label: "Unverifiable",        cssClass: "status-unverifiable" },
};

// ── Confidence ring animation ─────────────
const CIRCUMFERENCE = 2 * Math.PI * 32; // r = 32

function animateRing(pct) {
  const offset = CIRCUMFERENCE * (1 - pct / 100);
  // Trigger after a short delay so CSS transition fires
  requestAnimationFrame(() => {
    setTimeout(() => {
      ringFill.style.strokeDashoffset = offset;
      confValue.textContent = Math.round(pct) + "%";
    }, 80);
  });
}

// ── Render results ────────────────────────
function renderResults(data) {
  const meta = STATUS_META[data.status_code] || STATUS_META.unverifiable;

  // 1. Verdict banner
  verdictBanner.className = `verdict-banner ${meta.cssClass}`;
  verdictIcon.textContent  = meta.icon;
  verdictStatus.textContent = meta.label;

  // 2. Confidence ring (start at 0 then animate)
  ringFill.style.strokeDashoffset = CIRCUMFERENCE;
  confValue.textContent = "0%";
  animateRing(data.confidence);

  // 3. Metrics
  metSources.textContent     = data.total_sources_found;
  metSimilarity.textContent  = data.avg_similarity + "%";
  metSensational.textContent = data.sensational_score + "%";
  metFactCheck.textContent   = data.fact_check_sources;

  // 4. AI explanation
  aiExplanation.textContent = data.explanation;

  // 5. Keywords
  keywordsContainer.innerHTML = "";
  if (data.keywords && data.keywords.length) {
    data.keywords.forEach((kw, i) => {
      const tag = document.createElement("span");
      tag.className = "keyword-tag";
      tag.style.animationDelay = `${i * 60}ms`;
      tag.textContent = kw;
      keywordsContainer.appendChild(tag);
    });
  } else {
    keywordsContainer.textContent = "No keywords detected.";
  }

  // 6. Sources
  sourcesContainer.innerHTML = "";
  if (data.sources && data.sources.length) {
    data.sources.forEach((src, i) => {
      const item = buildSourceCard(src, i);
      sourcesContainer.appendChild(item);
    });
  } else {
    const none = document.createElement("p");
    none.className = "no-sources";
    none.textContent = "No related sources were found for this claim.";
    sourcesContainer.appendChild(none);
  }

  // Show results
  showEl(resultsSection);

  // Scroll results into view smoothly
  setTimeout(() => {
    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }, 150);
}

function buildSourceCard(src, index) {
  const item = document.createElement("div");
  item.className = "source-item";
  item.style.animationDelay = `${index * 70}ms`;

  const pubDate = src.published
    ? new Date(src.published).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" })
    : "";

  item.innerHTML = `
    <div class="source-title">${escapeHtml(src.title || "Untitled")}</div>
    <div class="source-meta">
      <span class="source-name">${escapeHtml(src.source || "Unknown")}</span>
      ${pubDate ? `<span class="source-published">${pubDate}</span>` : ""}
      <span class="source-sim">Match: ${src.similarity}%</span>
    </div>
    ${src.summary && src.summary !== "No summary available."
      ? `<p class="source-summary">${escapeHtml(src.summary)}</p>`
      : ""}
    ${src.url
      ? `<a class="source-link" href="${encodeURI(src.url)}" target="_blank" rel="noopener noreferrer" title="Open source">
           <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
             <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
             <polyline points="15 3 21 3 21 9"/>
             <line x1="10" y1="14" x2="21" y2="3"/>
           </svg>
         </a>`
      : ""}
  `;

  return item;
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ── Core verify flow ──────────────────────
async function verifyClaim() {
  const claim = newsInput.value.trim();

  if (!claim) {
    newsInput.focus();
    newsInput.classList.add("shake");
    setTimeout(() => newsInput.classList.remove("shake"), 500);
    return;
  }

  if (claim.length < 15) {
    showError("Please provide a more detailed claim (at least 15 characters).");
    return;
  }

  setLoading(true);

  try {
    const response = await fetch("/verify", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ news: claim }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || `Server error ${response.status}`);
    }

    setLoading(false);
    renderResults(data);

  } catch (err) {
    setLoading(false);
    if (err.name === "TypeError") {
      showError("Could not connect to the server. Make sure the Flask app is running on port 5000.");
    } else {
      showError(err.message || "An unexpected error occurred.");
    }
  }
}

// ── Event listeners ───────────────────────
verifyBtn.addEventListener("click", verifyClaim);

newsInput.addEventListener("keydown", e => {
  // Ctrl/Cmd + Enter submits
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    verifyClaim();
  }
});

// ── Shake animation (CSS injection) ───────
const style = document.createElement("style");
style.textContent = `
@keyframes shake {
  0%,100% { transform: translateX(0); }
  20%      { transform: translateX(-6px); }
  40%      { transform: translateX(6px); }
  60%      { transform: translateX(-4px); }
  80%      { transform: translateX(4px); }
}
.shake { animation: shake 0.4s ease; }
`;
document.head.appendChild(style);
