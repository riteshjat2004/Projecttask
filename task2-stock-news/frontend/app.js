const els = {
  ollamaPill: document.getElementById("ollamaPill"),
  searchForm: document.getElementById("searchForm"),
  queryInput: document.getElementById("queryInput"),
  daysSelect: document.getElementById("daysSelect"),
  errorBox: document.getElementById("errorBox"),
  loadingBox: document.getElementById("loadingBox"),
  resultsWrap: document.getElementById("resultsWrap"),
  stockName: document.getElementById("stockName"),
  stockTickers: document.getElementById("stockTickers"),
  metaLine: document.getElementById("metaLine"),
  summaryText: document.getElementById("summaryText"),
  summaryMode: document.getElementById("summaryMode"),
  warningsBox: document.getElementById("warningsBox"),
  articlesGrid: document.getElementById("articlesGrid"),
  addWatchBtn: document.getElementById("addWatchBtn"),
  watchForm: document.getElementById("watchForm"),
  watchInput: document.getElementById("watchInput"),
  watchChips: document.getElementById("watchChips"),
  runDigestBtn: document.getElementById("runDigestBtn"),
  digestLoading: document.getElementById("digestLoading"),
  digestGrid: document.getElementById("digestGrid"),
};

let currentArticles = [];
let currentSymbol = "";
let activeSentiment = "all";

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function relativeTime(iso) {
  const diffMs = Date.now() - new Date(iso).getTime();
  const mins = Math.max(1, Math.round(diffMs / 60000));
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.round(mins / 60);
  if (hrs < 48) return `${hrs}h ago`;
  return `${Math.round(hrs / 24)}d ago`;
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${tab}`));
    if (tab === "digest") loadWatchlist();
  });
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    els.queryInput.value = chip.dataset.q;
    els.searchForm.dispatchEvent(new Event("submit"));
  });
});

document.querySelectorAll(".fbtn").forEach((btn) => {
  btn.addEventListener("click", () => {
    activeSentiment = btn.dataset.sent;
    document.querySelectorAll(".fbtn").forEach((b) => b.classList.toggle("active", b === btn));
    renderArticles();
  });
});

function renderArticles() {
  const list =
    activeSentiment === "all"
      ? currentArticles
      : currentArticles.filter((a) => (a.sentiment || "neutral") === activeSentiment);
  els.articlesGrid.innerHTML = "";
  if (!list.length) {
    els.articlesGrid.innerHTML = `<div class="alert warn">No articles match this filter.</div>`;
    return;
  }
  for (const a of list) {
    const card = document.createElement("article");
    card.className = "article-card";
    const sent = a.sentiment || "neutral";
    card.innerHTML = `
      <div>
        <div class="article-top">
          <span>${esc(a.source)}</span>
          <span class="sent-tag ${esc(sent)}">${esc(sent)}</span>
        </div>
        <h4><a href="${esc(a.url)}" target="_blank" rel="noopener noreferrer">${esc(a.title)}</a></h4>
      </div>
      <p>${esc(a.summary)}</p>
      <div class="article-foot">
        <span>${relativeTime(a.published_at)}</span>
        <a href="${esc(a.url)}" target="_blank" rel="noopener noreferrer">Read article →</a>
      </div>
    `;
    els.articlesGrid.appendChild(card);
  }
}

els.searchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = els.queryInput.value.trim();
  const days = els.daysSelect.value;
  if (!q) return;

  els.errorBox.classList.add("hidden");
  els.resultsWrap.classList.add("hidden");
  els.loadingBox.classList.remove("hidden");

  try {
    const res = await fetch(`/api/news?q=${encodeURIComponent(q)}&days=${encodeURIComponent(days)}`);
    const data = await res.json();
    if (!res.ok) {
      els.errorBox.textContent = data.detail || "Unable to fetch news for that query.";
      els.errorBox.classList.remove("hidden");
      return;
    }

    currentSymbol = data.stock.symbol;
    currentArticles = data.articles || [];
    activeSentiment = "all";
    document.querySelectorAll(".fbtn").forEach((b) => b.classList.toggle("active", b.dataset.sent === "all"));

    els.stockName.textContent = data.stock.name;
    const tickers = [data.stock.nse_ticker, data.stock.bse_ticker].filter(Boolean).join(" · ") || data.stock.symbol;
    els.stockTickers.textContent = tickers;
    els.metaLine.textContent = `Resolved "${data.stock.query}" via ${data.stock.resolved_via} · ${currentArticles.length} unique stories (${data.duplicates_removed} duplicates removed from ${data.total_raw} raw) · Sources: ${data.sources_queried.join(", ")}`;

    els.summaryText.textContent = data.overall_summary || "";
    els.summaryMode.textContent = data.summary_mode === "ollama" ? "Ollama AI Brief" : "Quick Extractive Brief";

    if (data.warnings && data.warnings.length) {
      els.warningsBox.textContent = data.warnings.join(" | ");
      els.warningsBox.classList.remove("hidden");
    } else {
      els.warningsBox.classList.add("hidden");
    }

    renderArticles();
    els.resultsWrap.classList.remove("hidden");
  } catch {
    els.errorBox.textContent = "Could not connect to the news server.";
    els.errorBox.classList.remove("hidden");
  } finally {
    els.loadingBox.classList.add("hidden");
  }
});

els.addWatchBtn.addEventListener("click", async () => {
  if (!currentSymbol) return;
  await fetch("/api/watchlist", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol: currentSymbol }),
  });
  els.addWatchBtn.textContent = "✓ In Watchlist";
  setTimeout(() => (els.addWatchBtn.textContent = "+ Add to Watchlist"), 1500);
});

async function loadWatchlist() {
  const res = await fetch("/api/watchlist");
  const data = await res.json();
  els.watchChips.innerHTML = "";
  for (const sym of data.symbols) {
    const chip = document.createElement("span");
    chip.className = "wchip";
    chip.innerHTML = `${esc(sym)} <button data-rm="${esc(sym)}" title="Remove">×</button>`;
    els.watchChips.appendChild(chip);
  }
  els.watchChips.querySelectorAll("[data-rm]").forEach((b) => {
    b.addEventListener("click", async () => {
      await fetch(`/api/watchlist/${encodeURIComponent(b.dataset.rm)}`, { method: "DELETE" });
      loadWatchlist();
    });
  });
}

els.watchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const sym = els.watchInput.value.trim();
  if (!sym) return;
  els.watchInput.value = "";
  await fetch("/api/watchlist", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol: sym }),
  });
  loadWatchlist();
});

els.runDigestBtn.addEventListener("click", async () => {
  els.digestGrid.innerHTML = "";
  els.digestLoading.classList.remove("hidden");
  try {
    const res = await fetch("/api/digest?days=5");
    const data = await res.json();
    for (const item of data.items) {
      const card = document.createElement("div");
      card.className = "digest-card";
      if (item.error) {
        card.innerHTML = `<h3>${esc(item.symbol)}</h3><p>${esc(item.error)}</p>`;
      } else {
        const list = (item.top_articles || [])
          .map((a) => `<li><a href="${esc(a.url)}" target="_blank" rel="noopener noreferrer">${esc(a.title)}</a></li>`)
          .join("");
        card.innerHTML = `<h3>${esc(item.name)} (${esc(item.symbol)}) · ${item.article_count} stories</h3><p>${esc(item.summary)}</p><ul>${list}</ul>`;
      }
      els.digestGrid.appendChild(card);
    }
  } finally {
    els.digestLoading.classList.add("hidden");
  }
});

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    if (data.ollama_online) {
      els.ollamaPill.className = "pill-status online";
      els.ollamaPill.textContent = `Ollama Live · ${data.ollama_model}`;
    } else {
      els.ollamaPill.className = "pill-status offline";
      els.ollamaPill.textContent = "Ollama Offline · Extractive Summary";
    }
  } catch {
    els.ollamaPill.textContent = "API Offline";
  }
}

checkHealth();
