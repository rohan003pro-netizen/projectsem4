const searchForm = document.getElementById("searchForm");
const searchInput = document.getElementById("searchInput");
const searchBtn = document.getElementById("searchBtn");
const statusEl = document.getElementById("status");
const resultsInfo = document.getElementById("resultsInfo");
const resultsGrid = document.getElementById("resultsGrid");
const emptyState = document.getElementById("emptyState");
const resultsShell = document.getElementById("resultsShell");
const sortSelect = document.getElementById("sortSelect");
const filterMinPrice = document.getElementById("filterMinPrice");
const filterMaxPrice = document.getElementById("filterMaxPrice");
const priceRangeSummary = document.getElementById("priceRangeSummary");
const brandList = document.getElementById("brandList");
const brandSearch = document.getElementById("brandSearch");
const categoryList = document.getElementById("categoryList");
const platformList = document.getElementById("platformList");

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
  resultsWrap: null,
  resultsGrid,
  sortSelect,
  filterMinPrice,
  filterMaxPrice,
  priceRangeSummary,
  brandList,
  brandSearch,
  categoryList,
  platformList,
  statusEl,
  idPrefix: "",
});

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type === "searchResults" && msg.searchId === currentSearchId) {
    results.setStatus("");
    if (msg.products && msg.products.length > 0) {
      results.showResults(msg.products, msg.query || "");
    } else if (msg.final) {
      if (!results.lastGroups.length) {
        results.hideResultsShell();
        emptyState.classList.remove("hidden");
        emptyState.querySelector("p:not(.hint)").textContent = `No products found for "${escapeHtml(msg.query || "")}". Try a different search.`;
        const hint = emptyState.querySelector(".hint");
        if (hint) hint.textContent = "";
        resultsInfo.classList.add("hidden");
        resultsGrid.innerHTML = "";
      }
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
  results.hideResultsShell();
  resultsGrid.innerHTML = "";
  results.setStatus("Opening product pages across all 4 sites… Results appear below in ~30 seconds.");

  try {
    await chrome.runtime.sendMessage({ type: "startSearch", query, searchId: currentSearchId });
  } catch (err) {
    results.setStatus("Error: " + (err.message || "Unknown"));
  }

  searchBtn.disabled = false;
  searchBtn.classList.remove("loading");
});

(function autoSearch() {
  const params = new URLSearchParams(window.location.search);
  const q = params.get("q");
  if (q) {
    searchInput.value = q;
    searchForm.requestSubmit();
  }
})();
