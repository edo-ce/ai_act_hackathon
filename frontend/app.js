"use strict";

const state = {
  jurisdiction: { eu: null, decision: null },
  scenario: "",
  clarifications: "",
  result: null,
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API ${path} failed (${res.status})`);
  return res.json();
}

function showStep(n) {
  $$(".step").forEach((s) => s.classList.add("hidden"));
  $(`#step-${n}`).classList.remove("hidden");
  $$("#stepper li").forEach((li) => {
    const step = Number(li.dataset.step);
    li.classList.toggle("active", step === n);
    li.classList.toggle("done", step < n);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function loading(on, text) {
  $("#loading").classList.toggle("hidden", !on);
  if (text) $("#loadingText").textContent = text;
}


$$(".toggle").forEach((toggle) => {
  toggle.addEventListener("click", (e) => {
    const btn = e.target.closest("button");
    if (!btn) return;
    const q = toggle.dataset.q;
    state.jurisdiction[q] = btn.dataset.val === "yes";
    toggle.querySelectorAll("button").forEach((b) => b.classList.remove("sel"));
    btn.classList.add("sel");
    const ready =
      state.jurisdiction.eu !== null && state.jurisdiction.decision !== null;
    $("#toScenario").disabled = !ready;
    $("#scopeError").classList.add("hidden");
  });
});

$("#toScenario").addEventListener("click", async () => {
  const res = await api("/api/jurisdiction", {
    located_in_eu: state.jurisdiction.eu,
    decision_used_in_eu: state.jurisdiction.decision,
  });
  if (!res.applicable) {
    const box = $("#scopeError");
    box.textContent = res.message;
    box.classList.remove("hidden");
    return;
  }
  showStep(2);
});


$("#toClarify").addEventListener("click", async () => {
  const text = $("#scenario").value.trim();
  if (text.length < 12) {
    $("#scenario").focus();
    return;
  }
  state.scenario = text;
  loading(true, "Reading your situation…");
  try {
    const res = await api("/api/clarify", { scenario: text, clarifications: "" });
    if (res.needs_clarification && res.questions.length) {
      renderClarify(res.questions);
      showStep(3);
    } else {
      await runAssessment();
    }
  } catch (err) {
    alert(err.message);
  } finally {
    loading(false);
  }
});

function renderClarify(questions) {
  const box = $("#clarifyQuestions");
  box.innerHTML = "";
  questions.forEach((q, i) => {
    const div = document.createElement("div");
    div.className = "clarify-q";
    div.innerHTML = `<label>${q}</label><input data-q="${i}" type="text" placeholder="Your answer…" />`;
    box.appendChild(div);
  });
}

function collectClarifications() {
  const parts = [];
  $$("#clarifyQuestions .clarify-q").forEach((row) => {
    const label = row.querySelector("label").textContent;
    const ans = row.querySelector("input").value.trim();
    if (ans) parts.push(`Q: ${label}\nA: ${ans}`);
  });
  return parts.join("\n");
}

$("#submitClarify").addEventListener("click", async () => {
  state.clarifications = collectClarifications();
  await runAssessment();
});
$("#skipClarify").addEventListener("click", async () => {
  state.clarifications = "";
  await runAssessment();
});


async function runAssessment() {
  loading(true, "Running neurosymbolic assessment…");
  try {
    const res = await api("/api/assess", {
      scenario: state.scenario,
      clarifications: state.clarifications,
    });
    state.result = res;
    renderResult(res);
    showStep(4);
  } catch (err) {
    alert(err.message);
  } finally {
    loading(false);
  }
}

function renderResult(res) {
  const o = res.overall;
  const banner = $("#overall");
  banner.className = `card overall ${o.status}`;
  const pill = { applies: "Right likely applies", does_not_apply: "Right likely does not apply",
    uncertain: "Borderline" }[o.status];
  const allPass = o.satisfied === o.total;
  banner.innerHTML = `
    <span class="verdict-pill">${pill}</span>
    <h2>${o.headline}</h2>
    <p class="score">${o.satisfied} of ${o.total} conditions satisfied</p>
    ${allPass ? '<p class="score">Human oversight is also applicable.</p>' : ''}`;

  const grid = $("#conditions");
  grid.innerHTML = "";
  res.conditions.forEach((c) => {
    const validClass =
      c.valid === true ? "valid-true" : c.valid === false ? "valid-false" : "valid-null";
    const mark = c.valid === true ? "✓" : c.valid === false ? "✗" : "?";
    const card = document.createElement("div");
    card.className = `cond-card ${validClass}`;
    card.innerHTML = `
      <div class="icon">${c.icon}</div>
      <div class="ring">${mark}</div>
      <div class="label">${c.short}</div>
      <div class="conf">confidence ${(c.confidence * 100).toFixed(0)}%</div>
      <div class="tap">tap for reference &amp; explanation</div>`;
    card.addEventListener("click", () => openModal(c));
    grid.appendChild(card);
  });

  $("#generateRequest").classList.toggle("hidden", res.overall.status !== "applies");
}

function openModal(c) {
  const validClass = c.valid === true ? "true" : c.valid === false ? "false" : "null";
  const label = c.valid === true ? "Satisfied" : c.valid === false ? "Not satisfied" : "Unclear";
  const ref = c.reference || {};
  $("#modalBody").innerHTML = `
    <h3>${c.icon} ${c.title}</h3>
    <span class="pill ${validClass}">${label} &middot; ${(c.confidence * 100).toFixed(0)}% confidence</span>

    <h4>Explanation</h4>
    <p class="explanation">${escapeHtml(c.explanation)}</p>

    <h4>Legal reference</h4>
    <p class="explanation">Article 86: &ldquo;${escapeHtml(ref.citation || "")}&rdquo;</p>
    <p class="explanation"><strong>${escapeHtml(ref.source || "")}</strong></p>
    <p class="explanation">${escapeHtml(ref.snippet || "")}</p>`;
  $("#modal").classList.remove("hidden");
}

$("#modalClose").addEventListener("click", () => $("#modal").classList.add("hidden"));
$("#modal").addEventListener("click", (e) => {
  if (e.target.id === "modal") $("#modal").classList.add("hidden");
});


$("#generateRequest").addEventListener("click", async () => {
  loading(true, "Drafting your Art. 86 request…");
  try {
    const res = await api("/api/generate-request", {
      summary: state.result.summary,
      conditions: state.result.conditions,
      overall: state.result.overall,
    });
    $("#requestText").textContent = res.text;
    showStep(5);
  } catch (err) {
    alert(err.message);
  } finally {
    loading(false);
  }
});

$("#backToAssessment").addEventListener("click", () => showStep(4));

$("#copyRequest").addEventListener("click", () => {
  const text = $("#requestText").textContent;
  navigator.clipboard.writeText(text).then(() => {
    const btn = $("#copyRequest");
    const orig = btn.textContent;
    btn.textContent = "Copied!";
    setTimeout(() => { btn.textContent = orig; }, 2000);
  });
});

$("#restart").addEventListener("click", () => {
  state.scenario = "";
  state.clarifications = "";
  state.result = null;
  $("#scenario").value = "";
  showStep(1);
});

function escapeHtml(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
