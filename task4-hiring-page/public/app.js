const form = document.getElementById("applyForm");
const submitBtn = document.getElementById("submitBtn");
const formBanner = document.getElementById("formBanner");
const successState = document.getElementById("successState");
const successMsg = document.getElementById("successMsg");
const refId = document.getElementById("refId");
const resetBtn = document.getElementById("resetBtn");
const whyFit = document.getElementById("why_fit");
const charCount = document.getElementById("charCount");

function clearErrors() {
  formBanner.classList.add("hidden");
  document.querySelectorAll("[data-err]").forEach((el) => (el.textContent = ""));
  document.querySelectorAll(".invalid").forEach((el) => el.classList.remove("invalid"));
}

function showErrors(errors, bannerMsg) {
  if (bannerMsg) {
    formBanner.textContent = bannerMsg;
    formBanner.classList.remove("hidden");
  }
  Object.entries(errors || {}).forEach(([field, msg]) => {
    const errEl = document.querySelector(`[data-err="${field}"]`);
    const inputEl = document.getElementById(field);
    if (errEl) errEl.textContent = msg;
    if (inputEl) inputEl.classList.add("invalid");
  });
}

function validateClient() {
  const errors = {};
  const name = form.name.value.trim();
  const email = form.email.value.trim();
  const phone = form.phone.value.trim();
  const url = form.portfolio_url.value.trim();
  const role = form.current_role.value.trim();
  const why = form.why_fit.value.trim();
  const file = form.resume.files[0];

  if (name.length < 2) errors.name = "Please enter your full name.";
  if (!/^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(email)) errors.email = "Enter a valid email address.";
  const digits = phone.replace(/\D/g, "");
  if (digits.length < 8 || digits.length > 15) errors.phone = "Enter a valid phone number.";
  if (!/^https?:\/\/\S+\.\S+/i.test(url)) errors.portfolio_url = "Include https:// or http://.";
  if (role.length < 2) errors.current_role = "Tell us your current role.";
  if (why.length < 30) errors.why_fit = "Please write at least 30 characters.";
  if (file) {
    if (!/\.(pdf|doc|docx)$/i.test(file.name)) errors.resume = "Only PDF, DOC, or DOCX files allowed.";
    else if (file.size > 5 * 1024 * 1024) errors.resume = "Resume must be 5 MB or smaller.";
  }
  return errors;
}

whyFit.addEventListener("input", () => {
  charCount.textContent = `${whyFit.value.trim().length} chars`;
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  const clientErrs = validateClient();
  if (Object.keys(clientErrs).length) {
    showErrors(clientErrs, "Please check the highlighted fields.");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Submitting...";
  try {
    const body = new FormData(form);
    const res = await fetch("/api/apply", { method: "POST", body });
    const data = await res.json();
    if (!res.ok) {
      const detail = data.detail || {};
      showErrors(detail.errors || {}, detail.message || "Could not submit your application.");
      return;
    }
    form.classList.add("hidden");
    successMsg.textContent = data.message;
    refId.textContent = data.submission_id;
    successState.classList.remove("hidden");
    successState.scrollIntoView({ behavior: "smooth", block: "center" });
  } catch {
    showErrors({}, "Network error—please try again.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Submit Interest →";
  }
});

resetBtn.addEventListener("click", () => {
  form.reset();
  charCount.textContent = "0 chars";
  clearErrors();
  successState.classList.add("hidden");
  form.classList.remove("hidden");
});

async function hydrateConfig() {
  try {
    const res = await fetch("/api/site");
    if (!res.ok) return;
    const cfg = await res.json();
    document.getElementById("companyName").textContent = cfg.companyName;
    document.getElementById("roleTitle").textContent = cfg.roleTitle;
    document.getElementById("roleLocation").textContent = cfg.location;
    document.getElementById("employmentType").textContent = cfg.employmentType;
    document.getElementById("tagline").textContent = cfg.tagline;
    document.getElementById("summary").textContent = cfg.summary;
    document.getElementById("footerBrand").textContent = `${cfg.companyName} — ${cfg.roleTitle}`;

    const hGrid = document.getElementById("highlightsGrid");
    hGrid.innerHTML = (cfg.highlights || [])
      .map(
        (h, i) => `<article class="info-card"><span class="num">0${i + 1}</span><h3>${h.title}</h3><p>${h.description}</p></article>`
      )
      .join("");

    const whoList = document.getElementById("whoList");
    whoList.innerHTML = (cfg.whoYouAre || []).map((w) => `<li>${w}</li>`).join("");
  } catch {
    // Graceful default HTML stays visible
  }
}

hydrateConfig();
