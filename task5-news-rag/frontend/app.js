const els = {
  corpusPill: document.getElementById("corpusPill"),
  ollamaPill: document.getElementById("ollamaPill"),
  sourceFilter: document.getElementById("sourceFilter"),
  companyFilter: document.getElementById("companyFilter"),
  dateFilter: document.getElementById("dateFilter"),
  clearFilters: document.getElementById("clearFilters"),
  messages: document.getElementById("messages"),
  askForm: document.getElementById("askForm"),
  qInput: document.getElementById("qInput"),
  askBtn: document.getElementById("askBtn"),
  statArticles: document.getElementById("statArticles"),
  statChunks: document.getElementById("statChunks"),
  sourceBreakdown: document.getElementById("sourceBreakdown"),
  citationsPanel: document.getElementById("citationsPanel"),
  archiveSearch: document.getElementById("archiveSearch"),
  archiveBtn: document.getElementById("archiveBtn"),
  archiveGrid: document.getElementById("archiveGrid"),
};

const history = [];

function esc(v) {
  return String(v ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function linkifyCitations(text, citations) {
  let out = esc(text);
  const byId = Object.fromEntries((citations || []).map((c) => [c.id, c]));
  out = out.replace(/\[(S\d+)\]/g, (_, id) => {
    const c = byId[id];
    if (!c) return `[${id}]`;
    return `<a class="cite-inline" href="${esc(c.url)}" target="_blank" rel="noopener noreferrer" title="${esc(c.title)}">${id}</a>`;
  });
  return out;
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${tab}`));
    if (tab === "archive") loadArchive();
  });
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    els.qInput.value = chip.dataset.q;
    els.askForm.dispatchEvent(new Event("submit"));
  });
});

els.clearFilters.addEventListener("click", () => {
  els.sourceFilter.value = "";
  els.companyFilter.value = "";
  els.dateFilter.value = "";
});

function appendUser(text) {
  const div = document.createElement("div");
  div.className = "msg user";
  div.textContent = text;
  els.messages.appendChild(div);
  els.messages.scrollTop = els.messages.scrollHeight;
}

function appendAssistant(data) {
  const div = document.createElement("div");
  div.className = `msg assistant ${data.abstained ? "abstained" : ""}`;
  div.innerHTML = linkifyCitations(data.answer, data.citations);

  const meta = document.createElement("div");
  meta.className = "msg-meta";
  meta.textContent = `Mode: ${data.mode} · Search: ${data.search_mode} · Citations: ${(data.citations || []).length}`;
  div.appendChild(meta);

  if (data.citations && data.citations.length) {
    const pills = document.createElement("div");
    pills.className = "cite-pills";
    pills.innerHTML = data.citations
      .map(
        (c) => `<a class="cite-link" href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">[${esc(c.id)}] ${esc(c.source)}: ${esc(c.title.slice(0, 48))}...</a>`
      )
      .join("");
    div.appendChild(pills);
  }

  els.messages.appendChild(div);
  els.messages.scrollTop = els.messages.scrollHeight;

  // Populate sidebar excerpts inspector
  const chunks = data.retrieved_chunks || [];
  if (!chunks.length) {
    els.citationsPanel.innerHTML = `<div class="empty">No matching articles found in archive.</div>`;
  } else {
    els.citationsPanel.innerHTML = chunks
      .map(
        (ch, i) => `
        <div class="cite-card">
          <a href="${esc(ch.url)}" target="_blank" rel="noopener noreferrer">[S${i + 1}] ${esc(ch.title)}</a>
          <div class="cite-score">${esc(ch.source)} · ${(ch.published_at || "").slice(0, 10)} · BM25=${ch.bm25_score} · vec=${ch.vec_score}</div>
          <p>${esc(ch.text.slice(0, 210))}...</p>
        </div>`
      )
      .join("");
  }
}

els.askForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = els.qInput.value.trim();
  if (!question) return;
  els.qInput.value = "";
  appendUser(question);
  els.askBtn.disabled = true;

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        history: history.slice(-6),
        source: els.sourceFilter.value || null,
        company: els.companyFilter.value.trim() || null,
        date_from: els.dateFilter.value || null,
      }),
    });
    const data = await res.json();
    history.push({ role: "user", content: question });
    history.push({ role: "assistant", content: data.answer });
    appendAssistant(data);
  } catch {
    appendAssistant({ answer: "Could not reach the RAG backend.", abstained: true, mode: "error", search_mode: "-", citations: [], retrieved_chunks: [] });
  } finally {
    els.askBtn.disabled = false;
    els.qInput.focus();
  }
});

async function loadHealth() {
  const res = await fetch("/api/health");
  const data = await res.json();
  const c = data.corpus || {};
  els.statArticles.textContent = c.articles || 0;
  els.statChunks.textContent = c.chunks || 0;
  els.corpusPill.textContent = `${c.articles || 0} Articles · ${c.embeddings_ready ? "Hybrid Vector+BM25" : "BM25 Index"}`;
  els.corpusPill.className = "pill online";
  if (data.ollama_online) {
    els.ollamaPill.textContent = `Ollama Live · ${data.ollama_model}`;
    els.ollamaPill.className = "pill online";
  } else {
    els.ollamaPill.textContent = "Ollama Offline · Extractive Cited Mode";
    els.ollamaPill.className = "pill offline";
  }
  const srcs = Object.entries(c.sources || {});
  els.sourceBreakdown.innerHTML = srcs
    .map(([name, cnt]) => `<div class="source-row"><span>${esc(name)}</span><strong>${cnt}</strong></div>`)
    .join("");
}

async function loadArchive() {
  const q = els.archiveSearch.value.trim();
  const res = await fetch(`/api/articles?q=${encodeURIComponent(q)}&limit=40`);
  const data = await res.json();
  els.archiveGrid.innerHTML = (data.articles || [])
    .map(
      (a) => `
      <div class="art-card">
        <a href="${esc(a.url)}" target="_blank" rel="noopener noreferrer">${esc(a.title)}</a>
        <div class="art-meta">${esc(a.source)} · ${(a.published_at || "").slice(0, 10)} · ${a.word_count} words</div>
      </div>`
    )
    .join("");
}

els.archiveBtn.addEventListener("click", loadArchive);

// Initial greeting
appendAssistant({
  answer: "Ask any question about Indian markets, RBI, banking, companies, or economy. Every answer cites retrieved articles from the local archive—and if the archive doesn't cover it, I'll say I don't know.",
  abstained: false,
  mode: "ready",
  search_mode: "hybrid/bm25",
  citations: [],
  retrieved_chunks: [],
});
loadHealth();
