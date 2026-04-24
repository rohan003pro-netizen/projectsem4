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

function showNoResults(query, suggestedQueries, platformsFound) {
  results.hideResultsShell();
  emptyState.classList.remove("hidden");
  
  let msg = `No products found for "${escapeHtml(query)}". `;
  if (platformsFound && platformsFound.length === 0) {
    msg += "Sites may be blocking automated access or the product may not exist yet.";
  } else {
    msg += "Try a different search term.";
  }
  
  const pMain = emptyState.querySelector("p:not(.hint)");
  const pHint = emptyState.querySelector(".hint");
  
  pMain.innerHTML = msg;
  
  if (suggestedQueries && suggestedQueries.length > 0) {
    pHint.innerHTML = `Try: ${suggestedQueries.map(s => `<a href="#" class="suggestion-link" data-query="${escapeHtml(s)}">${escapeHtml(s)}</a>`).join(", ")}`;
    pHint.querySelectorAll(".suggestion-link").forEach(link => {
      link.addEventListener("click", (e) => {
        e.preventDefault();
        searchInput.value = link.dataset.query;
        searchForm.requestSubmit();
      });
    });
  } else {
    pHint.innerHTML = "Examples: iPhone 15, Samsung Galaxy, Sony headphones, MacBook";
  }
  
  resultsInfo.classList.add("hidden");
  resultsGrid.innerHTML = "";
}

searchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = searchInput.value.trim();
  if (!query) return;

  searchBtn.disabled = true;
  searchBtn.classList.add("loading");
  emptyState.classList.add("hidden");
  resultsInfo.classList.add("hidden");
  results.hideResultsShell();
  resultsGrid.innerHTML = "";
  results.setStatus("Searching database…");

  try {
    const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || "Search failed");
    }

    results.setStatus("");

    if (!data.products || data.products.length === 0) {
      showNoResults(query, data.suggested_queries || [], data.platforms_found || []);
    } else {
      results.showResults(data.products, query);
    }
  } catch (err) {
    results.setStatus("");
    results.hideResultsShell();
    emptyState.classList.remove("hidden");
    const pMain = emptyState.querySelector("p:not(.hint)");
    pMain.textContent = err.message || "Failed to fetch results. The API returned an error.";
    const pHint = emptyState.querySelector(".hint");
    pHint.textContent = "";
  } finally {
    searchBtn.disabled = false;
    searchBtn.classList.remove("loading");
  }
});

(function autoSearch() {
  const params = new URLSearchParams(window.location.search);
  const q = params.get("q");
  if (q) {
    searchInput.value = q;
    searchForm.requestSubmit();
  }
})();
