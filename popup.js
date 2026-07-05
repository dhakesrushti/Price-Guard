// popup.js — Multi-site + device + location price analysis UI

const API_ENDPOINT = "http://localhost:8000/analyze";

const analyzeBtn  = document.getElementById("analyzeBtn");
const statusEl    = document.getElementById("status");
const productMeta = document.getElementById("productMeta");
const verdictEl   = document.getElementById("verdict");
const savingEl    = document.getElementById("saving");
const resultsArea = document.getElementById("results-area");
const vUser       = document.getElementById("v-user");
const vBest       = document.getElementById("v-best");
const vBadge      = document.getElementById("v-badge");
const reasonEl    = document.getElementById("reason");
const siteList    = document.getElementById("site-list");
const deviceList  = document.getElementById("device-list");
const locationList= document.getElementById("location-list");

// ── Tabs ──────────────────────────────────────────────────────────────────────
document.querySelectorAll(".tab").forEach(tab => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById("tab-" + tab.dataset.tab).classList.add("active");
  });
});

// ── Helpers ───────────────────────────────────────────────────────────────────
function fmt(price) {
  if (!price && price !== 0) return null;
  return "₹" + Number(price).toLocaleString("en-IN");
}

function setStatus(msg, type = "info") {
  statusEl.textContent = msg;
  statusEl.className = `status status--${type}`;
  statusEl.hidden = false;
}
function clearStatus() { statusEl.hidden = true; }

function setLoading(on) {
  analyzeBtn.disabled = on;
  analyzeBtn.textContent = on ? "Analyzing prices…" : "Compare Prices";
}

// ── Render helpers ────────────────────────────────────────────────────────────
function makeSiteRow(item, rank) {
  const isFirst = rank === 1 && item.price;
  const a = document.createElement("a");
  a.className = "site-row";
  a.href = item.url || "#";
  a.target = "_blank";
  a.rel = "noopener";

  const rankEl = document.createElement("div");
  rankEl.className = "site-row__rank" + (isFirst ? " site-row__rank--1" : "");
  rankEl.textContent = rank;

  const name = document.createElement("div");
  name.className = "site-row__name";
  name.textContent = item.site;

  const price = document.createElement("div");
  if (!item.price) {
    price.className = "site-row__price site-row__price--na";
    price.textContent = "Not found";
  } else {
    price.className = "site-row__price" + (isFirst ? " site-row__price--best" : "");
    price.textContent = fmt(item.price);
  }

  const arrow = document.createElement("div");
  arrow.className = "site-row__arrow";
  arrow.textContent = item.url ? "↗" : "";

  a.append(rankEl, name, price, arrow);
  return a;
}

function makeInsightRow(item) {
  const row = document.createElement("div");
  row.className = "insight-row";

  const icon = document.createElement("div");
  icon.className = "insight-row__icon";
  icon.textContent = item.icon;

  const info = document.createElement("div");
  info.className = "insight-row__info";
  const label = document.createElement("div");
  label.className = "insight-row__label";
  label.textContent = item.label;
  const tip = document.createElement("div");
  tip.className = "insight-row__tip";
  tip.textContent = item.tip;
  info.append(label, tip);

  const right = document.createElement("div");
  right.className = "insight-row__right";

  const priceEl = document.createElement("div");
  priceEl.className = "insight-row__price";
  priceEl.textContent = item.price ? fmt(item.price) : "N/A";

  const diffEl = document.createElement("div");
  diffEl.className = "insight-row__diff";
  if (item.diff > 10) {
    diffEl.classList.add("diff--save");
    diffEl.textContent = `Save ${fmt(item.diff)}`;
  } else if (item.diff < -10) {
    diffEl.classList.add("diff--more");
    diffEl.textContent = `+${fmt(Math.abs(item.diff))} more`;
  } else {
    diffEl.classList.add("diff--same");
    diffEl.textContent = "Same price";
  }

  right.append(priceEl, diffEl);
  row.append(icon, info, right);
  return row;
}

// ── Show results ──────────────────────────────────────────────────────────────
function showResults(r) {
  // Verdict
  vUser.textContent = fmt(r.user_price) || "—";
  vBest.textContent = fmt(r.best_price) || "—";
  vBadge.className = "badge";
  const l = (r.label || "").toLowerCase();
  vBadge.classList.add(l.includes("fair") ? "badge--good" : l.includes("highly") ? "badge--bad" : "badge--neutral");
  vBadge.textContent = r.label || "—";
  verdictEl.hidden = false;

  // Saving banner
  if (r.max_saving && r.max_saving > 10) {
    savingEl.textContent = `💡 You could save up to ${fmt(r.max_saving)} with the right approach`;
    savingEl.hidden = false;
  }

  // ── Compare tab ──
  siteList.innerHTML = "";
  (r.comparison || []).forEach((item, i) => siteList.appendChild(makeSiteRow(item, i + 1)));
  reasonEl.textContent = r.suggestion || r.reason || "";

  // ── Device tab ──
  deviceList.innerHTML = "";
  if (r.device_insights && r.device_insights.length) {
    r.device_insights.forEach(item => deviceList.appendChild(makeInsightRow(item)));
  } else {
    deviceList.innerHTML = `<div style="padding:12px;font-size:12px;color:var(--muted)">No device-based price difference detected.</div>`;
  }

  // ── Location tab ──
  locationList.innerHTML = "";
  if (r.location_insights && r.location_insights.length) {
    r.location_insights.forEach(item => locationList.appendChild(makeInsightRow(item)));
  } else {
    locationList.innerHTML = `<div style="padding:12px;font-size:12px;color:var(--muted)">No location-based price difference detected.</div>`;
  }

  resultsArea.hidden = false;
}

// ── Core flow ─────────────────────────────────────────────────────────────────
async function getActiveTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) throw new Error("No active tab.");
  return tab;
}

async function extractData(tabId) {
  return new Promise((resolve, reject) => {
    chrome.tabs.sendMessage(tabId, { action: "getProductData" }, (res) => {
if (chrome.runtime.lastError) return reject(new Error(chrome.runtime.lastError.message + '. Please check browser console for details.'));
      if (!res?.success) return reject(new Error("Content script failed."));
      resolve(res.data);
    });
  });
}

analyzeBtn.addEventListener("click", async () => {
  resultsArea.hidden = true;
  verdictEl.hidden = true;
  savingEl.hidden = true;
  clearStatus();
  setLoading(true);

  try {
    const tab = await getActiveTab();
    setStatus("Extracting product details…");

    let data;
    try {
      data = await extractData(tab.id);
    } catch {
      await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
      data = await extractData(tab.id);
    }

    if (!data.title && !data.price) throw new Error("No product detected on this page.");

    productMeta.textContent = `📦 ${data.title || "Unknown"} · ${data.price || "?"} · ${data.site || "?"}`;
    productMeta.hidden = false;

    setStatus("Comparing prices across sites + devices + locations… (~20s)");

    const res = await fetch(API_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

throw new Error(`Failed to retrieve data: ${res.status}. Please check the console for details and refer to the API documentation for error codes.`);
    const result = await res.json();

    clearStatus();
    showResults(result);

  } catch (err) {
setStatus(`Error: ${err.message} (${err.code})`, 'error');
<div aria-live='polite' aria-atomic='true'><div role='alert' aria-describedby='err-desc'>An error occurred: {err.message}. Please contact support for help resolving the issue.</div><span id='err-desc'>{err.message}</span></div>
  } finally {
    setLoading(false);
  }
});
