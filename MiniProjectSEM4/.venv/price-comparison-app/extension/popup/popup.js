const searchForm = document.getElementById("searchForm");
const searchInput = document.getElementById("searchInput");
const searchBtn = document.getElementById("searchBtn");
const loadingPanel = document.getElementById("loadingPanel");
const loadingBar = document.getElementById("loadingBar");
const loadingHint = document.getElementById("loadingHint");
const emptyState = document.getElementById("emptyState");
const resultsWrap = document.getElementById("resultsWrap");
const resultsInfo = document.getElementById("resultsInfo");
const resultsGrid = document.getElementById("resultsGrid");
const resultsShell = document.getElementById("resultsShell");
const sortSelect = document.getElementById("sortSelect");
const filterMinPrice = document.getElementById("filterMinPrice");
const filterMaxPrice = document.getElementById("filterMaxPrice");
const priceRangeSummary = document.getElementById("priceRangeSummary");
const brandList = document.getElementById("brandList");
const brandSearch = document.getElementById("brandSearch");
const categoryList = document.getElementById("categoryList");
const openFullPage = document.getElementById("openFullPage");

let currentSearchId = null;

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text || "";
  return div.innerHTML;
}

const results = PriceCompareResults.createController({
  emptyState,
  resultsInfo,
  resultsShell,
  resultsWrap,
  resultsGrid,
  sortSelect,
  filterMinPrice,
  filterMaxPrice,
  priceRangeSummary,
  brandList,
  brandSearch,
  categoryList,
  statusEl: null,
  idPrefix: "popup-",
});

let progressTimer = null;
let progressStart = null;
const TOTAL_MS = 35000;

function startProgress() {
  progressStart = Date.now();
  loadingBar.style.width = "0%";
  loadingPanel.classList.remove("hidden");
  progressTimer = setInterval(() => {
    const elapsed = Date.now() - progressStart;
    const pct = Math.min((elapsed / TOTAL_MS) * 100, 95);
    loadingBar.style.width = pct + "%";
    const remaining = Math.max(0, Math.round((TOTAL_MS - elapsed) / 1000));
    loadingHint.textContent =
      remaining > 0 ? `Scanning all 4 sites… ~${remaining}s remaining` : "Finalising results…";
  }, 500);
}

function stopProgress() {
  clearInterval(progressTimer);
  progressTimer = null;
  loadingBar.style.width = "100%";
  setTimeout(() => loadingPanel.classList.add("hidden"), 400);
}

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type !== "searchResults" || msg.searchId !== currentSearchId) return;

  if (msg.products && msg.products.length > 0) {
    stopProgress();
    results.showResults(msg.products, msg.query || "");
  } else if (msg.final) {
    stopProgress();
    if (!results.lastGroups.length) {
      results.hideResultsShell();
      resultsWrap.classList.add("hidden");
      emptyState.classList.remove("hidden");
      emptyState.querySelector("p:not(.hint)").textContent = `No products found for "${escapeHtml(msg.query || "")}". Try a different search.`;
      const hint = emptyState.querySelector(".hint");
      if (hint) hint.textContent = "";
      resultsInfo.classList.add("hidden");
      resultsGrid.innerHTML = "";
    }
  }
});

searchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = searchInput.value.trim();
  if (!query) return;

  currentSearchId = Date.now();
  searchBtn.disabled = true;
  searchBtn.classList.add("loading");
  emptyState.classList.add("hidden");
  resultsInfo.classList.add("hidden");
  resultsWrap.classList.add("hidden");
  results.hideResultsShell();
  resultsGrid.innerHTML = "";
  startProgress();

  try {
    await chrome.runtime.sendMessage({ type: "startSearch", query, searchId: currentSearchId });
  } catch (err) {
    stopProgress();
    emptyState.classList.remove("hidden");
    emptyState.querySelector("p:not(.hint)").textContent = "Error: " + (err.message || "Could not start search.");
    const hint = emptyState.querySelector(".hint");
    if (hint) hint.textContent = "";
  }

  searchBtn.disabled = false;
  searchBtn.classList.remove("loading");
});

openFullPage.addEventListener("click", async () => {
  const q = searchInput.value.trim() || "";
  const searchUrl = chrome.runtime.getURL("search/search.html") + (q ? "?q=" + encodeURIComponent(q) : "");
  await chrome.tabs.create({ url: searchUrl });
});
