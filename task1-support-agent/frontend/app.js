const SESSION_KEY = "novacart_support_session_id";

let sessionId = localStorage.getItem(SESSION_KEY) || `sess-${Math.random().toString(36).slice(2, 10)}`;
localStorage.setItem(SESSION_KEY, sessionId);

const els = {
  brandTitle: document.getElementById("brandTitle"),
  ollamaStatus: document.getElementById("ollamaStatus"),
  escBadge: document.getElementById("escBadge"),
  sessionIdLabel: document.getElementById("sessionIdLabel"),
  messages: document.getElementById("messages"),
  chatForm: document.getElementById("chatForm"),
  messageInput: document.getElementById("messageInput"),
  sendBtn: document.getElementById("sendBtn"),
  micBtn: document.getElementById("micBtn"),
  traceToggle: document.getElementById("traceToggle"),
  ttsToggle: document.getElementById("ttsToggle"),
  newChatBtn: document.getElementById("newChatBtn"),
  openDashboardBtn: document.getElementById("openDashboardBtn"),
  refreshDashBtn: document.getElementById("refreshDashBtn"),
  sideTicketList: document.getElementById("sideTicketList"),
  ticketList: document.getElementById("ticketList"),
  escalationList: document.getElementById("escalationList"),
  policiesContent: document.getElementById("policiesContent"),
};

els.sessionIdLabel.textContent = sessionId;

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderMarkdownLite(text) {
  return escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/`(.+?)`/g, "<code>$1</code>");
}

function switchTab(tabName) {
  document.querySelectorAll(".tab").forEach((btn) => btn.classList.toggle("active", btn.dataset.tab === tabName));
  document.querySelectorAll(".view").forEach((view) => view.classList.toggle("active", view.id === `view-${tabName}`));
  if (tabName === "dashboard") loadDashboard();
  if (tabName === "policies") loadPolicies();
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});
els.openDashboardBtn.addEventListener("click", () => switchTab("dashboard"));
els.refreshDashBtn.addEventListener("click", loadDashboard);

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    els.messageInput.value = chip.dataset.prompt;
    els.chatForm.dispatchEvent(new Event("submit"));
  });
});

function appendMessage(role, content, meta = {}) {
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;
  wrap.innerHTML = renderMarkdownLite(content);

  if (role === "assistant" && (meta.mode || (meta.tool_calls && meta.tool_calls.length))) {
    const info = document.createElement("div");
    info.className = "msg-meta";
    if (meta.mode) {
      const tag = document.createElement("span");
      tag.className = `mode-tag ${meta.mode}`;
      tag.textContent =
        meta.mode === "ollama"
          ? `Ollama · ${meta.model || "llama3.2:3b"}`
          : meta.mode === "guardrail_escalation"
          ? "Escalation Guardrail"
          : "Offline Fallback Mode";
      info.appendChild(tag);
    }
    wrap.appendChild(info);

    if (els.traceToggle.checked && meta.tool_calls && meta.tool_calls.length) {
      const details = document.createElement("details");
      details.className = "tool-trace";
      details.open = true;
      const names = meta.tool_calls.map((t) => t.name).join(", ");
      details.innerHTML = `<summary>Tool Calls: ${escapeHtml(names)}</summary><pre>${escapeHtml(
        JSON.stringify(meta.tool_calls, null, 2)
      )}</pre>`;
      wrap.appendChild(details);
    }
  }

  els.messages.appendChild(wrap);
  els.messages.scrollTop = els.messages.scrollHeight;
}

function speakIfEnabled(text) {
  if (!els.ttsToggle.checked || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const clean = text.replace(/[*`#]/g, "");
  const utter = new SpeechSynthesisUtterance(clean);
  utter.rate = 1.02;
  window.speechSynthesis.speak(utter);
}

async function loadHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    els.brandTitle.textContent = `${data.brand} Support`;
    if (data.ollama_online) {
      els.ollamaStatus.className = "status-pill online";
      els.ollamaStatus.textContent = `Ollama Live · ${data.ollama_model}`;
    } else {
      els.ollamaStatus.className = "status-pill offline";
      els.ollamaStatus.textContent = "Ollama Offline · Fallback Mode";
    }
    updateStatsUI(data.stats);
  } catch {
    els.ollamaStatus.className = "status-pill offline";
    els.ollamaStatus.textContent = "API Unreachable";
  }
}

function updateStatsUI(stats) {
  if (!stats) return;
  document.getElementById("miniTotal").textContent = stats.total_tickets;
  document.getElementById("miniOpen").textContent = stats.open_tickets;
  document.getElementById("miniEsc").textContent = stats.escalated_tickets;
  document.getElementById("miniRes").textContent = stats.resolved_tickets;
  document.getElementById("kpiTotal").textContent = stats.total_tickets;
  document.getElementById("kpiOpen").textContent = stats.open_tickets;
  document.getElementById("kpiPendingEsc").textContent = stats.pending_escalations;
  document.getElementById("kpiResolved").textContent = stats.resolved_tickets;
  if (stats.pending_escalations > 0) {
    els.escBadge.textContent = stats.pending_escalations;
    els.escBadge.classList.remove("hidden");
  } else {
    els.escBadge.classList.add("hidden");
  }
}

async function loadHistory() {
  const res = await fetch(`/api/chat/${encodeURIComponent(sessionId)}/history`);
  const data = await res.json();
  els.messages.innerHTML = "";
  if (!data.messages.length) {
    appendMessage(
      "assistant",
      "Hi! I'm your support assistant. I can help with **orders, refunds, password resets**, look up existing tickets (try `NC-1042A1`), add updates, or escalate you to a human specialist."
    );
    return;
  }
  for (const m of data.messages) {
    appendMessage(m.role, m.content, { tool_calls: m.tool_calls });
  }
}

async function loadSideTickets() {
  const res = await fetch("/api/tickets");
  const data = await res.json();
  updateStatsUI(data.stats);
  els.sideTicketList.innerHTML = "";
  const recent = data.tickets.slice(0, 4);
  if (!recent.length) {
    els.sideTicketList.innerHTML = `<div class="empty-state">No tickets yet.</div>`;
    return;
  }
  for (const t of recent) {
    const div = document.createElement("div");
    div.className = "mini-ticket";
    div.innerHTML = `<div class="record-top"><strong>${escapeHtml(t.ticket_id)}</strong><span class="pill ${escapeHtml(
      t.status
    )}">${escapeHtml(t.status)}</span></div><p>${escapeHtml(t.title)}</p>`;
    els.sideTicketList.appendChild(div);
  }
}

async function loadDashboard() {
  const [tRes, eRes] = await Promise.all([fetch("/api/tickets"), fetch("/api/escalations")]);
  const tData = await tRes.json();
  const eData = await eRes.json();
  updateStatsUI(tData.stats);

  // Escalations
  els.escalationList.innerHTML = "";
  if (!eData.escalations.length) {
    els.escalationList.innerHTML = `<div class="empty-state">No human escalations yet.</div>`;
  } else {
    for (const e of eData.escalations) {
      const card = document.createElement("div");
      card.className = "record-card";
      card.innerHTML = `
        <div class="record-top">
          <span class="record-id">${escapeHtml(e.escalation_id)}</span>
          <span class="pill ${escapeHtml(e.status)}">${escapeHtml(e.status)}</span>
        </div>
        <div class="record-title">${escapeHtml(e.reason)}</div>
        <p class="record-desc">${escapeHtml(e.summary)}</p>
        <div class="record-meta">
          <span>Ticket: <strong>${escapeHtml(e.ticket_id || "—")}</strong></span>
          <span>Sentiment: ${escapeHtml(e.sentiment)}</span>
          <span>Priority: ${escapeHtml(e.priority)}</span>
        </div>
        ${
          e.status === "pending_human"
            ? `<div class="record-actions"><button class="btn-outline" data-resolve="${escapeHtml(
                e.escalation_id
              )}">Mark Handled by Human</button></div>`
            : ""
        }
      `;
      els.escalationList.appendChild(card);
    }
    els.escalationList.querySelectorAll("[data-resolve]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await fetch(`/api/escalations/${encodeURIComponent(btn.dataset.resolve)}/resolve`, { method: "POST" });
        await loadDashboard();
        await loadSideTickets();
      });
    });
  }

  // Tickets
  els.ticketList.innerHTML = "";
  if (!tData.tickets.length) {
    els.ticketList.innerHTML = `<div class="empty-state">No tickets created yet.</div>`;
  } else {
    for (const t of tData.tickets) {
      const notesHtml = t.notes && t.notes.length
        ? `<div class="notes-list">${t.notes
            .map((n) => `<div><strong>${escapeHtml(n.author)}:</strong> ${escapeHtml(n.note)}</div>`)
            .join("")}</div>`
        : "";
      const card = document.createElement("div");
      card.className = "record-card";
      card.innerHTML = `
        <div class="record-top">
          <span class="record-id">${escapeHtml(t.ticket_id)}</span>
          <div>
            <span class="pill ${escapeHtml(t.priority)}">${escapeHtml(t.priority)}</span>
            <span class="pill ${escapeHtml(t.status)}">${escapeHtml(t.status)}</span>
          </div>
        </div>
        <div class="record-title">${escapeHtml(t.title)}</div>
        <p class="record-desc">${escapeHtml(t.description)}</p>
        <div class="record-meta">
          <span>Category: ${escapeHtml(t.category)}</span>
          <span>Order: ${escapeHtml(t.order_id || "—")}</span>
          <span>Email: ${escapeHtml(t.customer_email || "—")}</span>
        </div>
        ${notesHtml}
        <div class="record-actions">
          <label style="font-size:0.75rem;color:var(--muted);">Status:</label>
          <select data-ticket="${escapeHtml(t.ticket_id)}">
            ${["open", "in_progress", "waiting_customer", "escalated", "resolved", "closed"]
              .map((s) => `<option value="${s}" ${t.status === s ? "selected" : ""}>${s}</option>`)
              .join("")}
          </select>
        </div>
      `;
      els.ticketList.appendChild(card);
    }
    els.ticketList.querySelectorAll("select[data-ticket]").forEach((sel) => {
      sel.addEventListener("change", async () => {
        await fetch(`/api/tickets/${encodeURIComponent(sel.dataset.ticket)}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: sel.value }),
        });
        await loadDashboard();
        await loadSideTickets();
      });
    });
  }
}

async function loadPolicies() {
  const res = await fetch("/api/policies");
  const data = await res.json();
  els.policiesContent.textContent = data.policies;
}

els.chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = els.messageInput.value.trim();
  if (!message) return;
  els.messageInput.value = "";
  appendMessage("user", message);
  els.sendBtn.disabled = true;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message }),
    });
    const data = await res.json();
    appendMessage("assistant", data.reply, {
      mode: data.mode,
      model: data.model,
      tool_calls: data.tool_calls,
    });
    speakIfEnabled(data.reply);
    await loadSideTickets();
  } catch {
    appendMessage("assistant", "Sorry—could not reach the support server. Please verify the FastAPI backend is running.");
  } finally {
    els.sendBtn.disabled = false;
    els.messageInput.focus();
  }
});

els.newChatBtn.addEventListener("click", async () => {
  await fetch(`/api/chat/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
  sessionId = `sess-${Math.random().toString(36).slice(2, 10)}`;
  localStorage.setItem(SESSION_KEY, sessionId);
  els.sessionIdLabel.textContent = sessionId;
  await loadHistory();
});

// Optional Web Speech API voice input bonus
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!SpeechRecognition) {
  els.micBtn.style.display = "none";
} else {
  const rec = new SpeechRecognition();
  rec.lang = "en-IN";
  rec.interimResults = false;
  rec.onstart = () => els.micBtn.classList.add("listening");
  rec.onend = () => els.micBtn.classList.remove("listening");
  rec.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    els.messageInput.value = transcript;
    els.chatForm.dispatchEvent(new Event("submit"));
  };
  els.micBtn.addEventListener("click", () => rec.start());
}

// Initial boot
loadHealth();
loadHistory();
loadSideTickets();
