/**
 * Shared grouping, sort, filter, and card rendering for search page and extension popup.
 * Depends on DOM ids passed via init().
 */
(function (global) {

  // ── Inject modal styles once ──────────────────────────────────────────────
  (function injectModalCSS() {
    if (document.getElementById("pc-modal-styles")) return;
    const style = document.createElement("style");
    style.id = "pc-modal-styles";
    style.textContent = `
      .pc-modal-overlay {
        position: fixed; inset: 0; z-index: 9999;
        background: rgba(0,0,0,0.72);
        display: flex; align-items: center; justify-content: center;
        padding: 16px;
        animation: pc-fade-in 0.18s ease;
      }
      @keyframes pc-fade-in { from { opacity: 0 } to { opacity: 1 } }
      .pc-modal {
        background: #1a1d27;
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 16px;
        max-width: 560px; width: 100%;
        max-height: 90vh; overflow-y: auto;
        box-shadow: 0 24px 64px rgba(0,0,0,0.6);
        animation: pc-slide-up 0.22s cubic-bezier(0.34,1.56,0.64,1);
        font-family: inherit;
      }
      @keyframes pc-slide-up { from { transform: translateY(24px); opacity: 0 } to { transform: none; opacity: 1 } }
      .pc-modal-header {
        display: flex; align-items: flex-start; gap: 14px;
        padding: 20px 20px 16px;
        border-bottom: 1px solid rgba(255,255,255,0.08);
      }
      .pc-modal-img {
        width: 72px; height: 72px; border-radius: 10px;
        object-fit: contain; background: #2a2d3a; flex-shrink: 0;
      }
      .pc-modal-img-placeholder {
        width: 72px; height: 72px; border-radius: 10px;
        background: #2a2d3a; display: flex; align-items: center;
        justify-content: center; font-size: 28px; flex-shrink: 0;
      }
      .pc-modal-title-block { flex: 1; min-width: 0; }
      .pc-modal-brand { font-size: 11px; color: #8b8fa8; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px; }
      .pc-modal-name { font-size: 15px; font-weight: 600; color: #e8eaf6; line-height: 1.4; }
      .pc-modal-close {
        background: none; border: none; cursor: pointer;
        color: #8b8fa8; font-size: 22px; line-height: 1;
        padding: 2px 4px; flex-shrink: 0; margin-left: auto;
        transition: color 0.15s;
      }
      .pc-modal-close:hover { color: #e8eaf6; }
      .pc-modal-body { padding: 16px 20px 20px; }
      .pc-modal-subtitle {
        font-size: 11px; color: #8b8fa8; text-transform: uppercase;
        letter-spacing: 0.07em; margin-bottom: 12px;
      }
      .pc-platform-rows { display: flex; flex-direction: column; gap: 10px; }
      .pc-platform-row {
        display: flex; align-items: center; gap: 12px;
        background: #23263a; border-radius: 10px;
        padding: 12px 14px;
        border: 1px solid rgba(255,255,255,0.06);
        transition: border-color 0.15s;
      }
      .pc-platform-row.pc-cheapest {
        border-color: rgba(0,212,140,0.4);
        background: rgba(0,212,140,0.07);
      }
      .pc-cheapest-badge {
        display: inline-block; font-size: 10px; font-weight: 700;
        color: #00d48c; background: rgba(0,212,140,0.15);
        border-radius: 20px; padding: 2px 8px;
        margin-left: 6px; vertical-align: middle;
        text-transform: uppercase; letter-spacing: 0.05em;
      }
      .pc-plat-name { font-size: 13px; font-weight: 600; color: #c8ccdf; flex: 1; }
      .pc-plat-price { font-size: 16px; font-weight: 700; color: #e8eaf6; }
      .pc-plat-price.pc-cheapest-price { color: #00d48c; }
      .pc-buy-btn {
        display: inline-block; padding: 6px 14px;
        background: #00d48c; color: #0d0f1a;
        border-radius: 8px; font-size: 12px; font-weight: 700;
        text-decoration: none; flex-shrink: 0;
        transition: background 0.15s, transform 0.1s;
      }
      .pc-buy-btn:hover { background: #00e89a; transform: translateY(-1px); }
      .pc-no-offers { color: #8b8fa8; font-size: 14px; text-align: center; padding: 20px 0; }
    `;
    document.head.appendChild(style);
  })();

  const PLATFORM_CLASS = {
    Amazon: "platform-amazon",
    Flipkart: "platform-flipkart",
    Croma: "platform-croma",
    "Reliance Digital": "platform-reliance",
  };

  function formatPrice(price) {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(price || 0);
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
  }

  function escapeRegExp(s) {
    return String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function relevanceScore(name, query) {
    const n = (name || "").toLowerCase();
    const q = (query || "").toLowerCase().trim();
    if (!q) return 0;
    if (n === q) return 1000;
    if (n.startsWith(q)) return 500;
    if (n.includes(q)) return 300;
    const qWords = q.split(/\s+/).filter(Boolean);
    const nWords = new Set(n.split(/\s+/));
    const matchCount = qWords.filter((w) => nWords.has(w) || n.includes(w)).length;
    if (matchCount === qWords.length) return 100 + matchCount * 10;
    return matchCount * 5;
  }

  const NOISE_WORDS = new Set(["mobile", "smartphone", "phone", "add", "compare", "to"]);

  function tokenize(name) {
    return (name || "")
      .toLowerCase()
      .replace(/(\d+)\s*(gb|mb|tb|mm|inch|kg|g|ml|l)/gi, "$1 $2")
      .replace(/[^\w\s]/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .split(" ")
      .filter((w) => w.length > 0 && !NOISE_WORDS.has(w));
  }

  function textSimilarity(a, b) {
    const ta = new Set(tokenize(a));
    const tb = new Set(tokenize(b));
    if (ta.size === 0 && tb.size === 0) return 1;
    if (ta.size === 0 || tb.size === 0) return 0;
    let intersect = 0;
    for (const w of ta) if (tb.has(w)) intersect++;
    
    // Use a blended metric: traditional Dice coefficient + Sub-containment match
    // This allows a differently formatted title (Amazon) to match a concise one (Flipkart/Croma)
    const dice = (2 * intersect) / (ta.size + tb.size);
    const containment = intersect / Math.min(ta.size, Math.max(1, tb.size));
    
    return Math.max(dice, containment);
  }

  function clusterBySimilarity(products, threshold, requireSamePlatform = false) {
    const t = threshold != null ? threshold : 0.55;
    const parent = products.map((_, i) => i);
    const find = (i) => (parent[i] === i ? i : (parent[i] = find(parent[i])));
    const union = (i, j) => {
      parent[find(i)] = find(j);
    };
    for (let i = 0; i < products.length; i++) {
      for (let j = i + 1; j < products.length; j++) {
        if (requireSamePlatform && products[i].platform !== products[j].platform) continue;
        if (inferCategory(products[i].name) !== inferCategory(products[j].name)) continue;
        if (textSimilarity(products[i].name, products[j].name) >= t) union(i, j);
      }
    }
    const clusters = new Map();
    for (let i = 0; i < products.length; i++) {
      const root = find(i);
      if (!clusters.has(root)) clusters.set(root, []);
      clusters.get(root).push(products[i]);
    }
    return clusters;
  }

  function inferCategory(name) {
    const n = (name || "").toLowerCase();
    
    // Check for accessories explicitly BEFORE phones, since accessories often contain phone names (e.g. "iPhone charger")
    if (/case|cover|wallet|flip\s|back\s*cover|glass|protector|guard|tempered/i.test(n)) return "Cases & covers";
    if (/charger|adapter|cable|usb|c-?type|type-?c|power\s*bank/i.test(n)) return "Chargers & cables";
    if (/headphone|earbud|airpods|neckband|headset|audio/i.test(n)) return "Audio";
    if (/watch|band|fitness/i.test(n)) return "Wearables";
    if (/\btv\b|television/i.test(n)) return "Television";
    if (/laptop|macbook/i.test(n)) return "Laptops";
    
    // Default matching for main phone queries
    if (/iphone|galaxy|pixel|smartphone|oneplus|nothing phone|redmi|poco|realme|oppo|vivo|moto\s|motorola/i.test(n)) {
      return "Smartphones";
    }
    
    return "Other";
  }

  function brandFromGroupName(name) {
    const first = (name || "").trim().split(/\s+/)[0] || "Other";
    return first;
  }

  function buildGroups(products, query) {
    const q = (query || "").trim();
    // Group only within the same platform for the main UI blocks
    const clusters = clusterBySimilarity(products, 0.55, true);
    const groups = [];
    for (const cluster of clusters.values()) {
      const g = { name: cluster[0].name, image_url: cluster[0].image_url, offers: [] };
      const seenOffer = (o) => g.offers.some((x) => x.platform === o.platform && x.url === o.url);
      for (const p of cluster) {
        if (!seenOffer(p)) g.offers.push({ platform: p.platform, price: Number(p.price) || 0, url: p.url });
        if (!g.image_url && p.image_url) g.image_url = p.image_url;
        if (p.name.length > g.name.length && textSimilarity(p.name, g.name) >= 0.55) g.name = p.name;
      }
      g.offers.sort((a, b) => a.price - b.price);
      g.minPrice = g.offers[0]?.price || 0;
      g.brand = brandFromGroupName(g.name);
      g.category = inferCategory(g.name);
      groups.push(g);
    }
    groups.sort((a, b) => {
      const ra = relevanceScore(a.name, q);
      const rb = relevanceScore(b.name, q);
      if (ra !== rb) return rb - ra;
      return a.minPrice - b.minPrice;
    });
    return groups;
  }

  function sortGroups(groups, mode, query) {
    const q = (query || "").trim();
    const copy = [...groups];
    if (mode === "price-asc") {
      copy.sort((a, b) => a.minPrice - b.minPrice || a.name.localeCompare(b.name));
    } else if (mode === "price-desc") {
      copy.sort((a, b) => b.minPrice - a.minPrice || a.name.localeCompare(b.name));
    } else if (mode === "name-asc") {
      copy.sort((a, b) => a.name.localeCompare(b.name));
    } else {
      copy.sort((a, b) => {
        const ra = relevanceScore(a.name, q);
        const rb = relevanceScore(b.name, q);
        if (ra !== rb) return rb - ra;
        return a.minPrice - b.minPrice;
      });
    }
    return copy;
  }

  function getSelectedValues(container, inputName) {
    if (!container) return [];
    const boxes = container.querySelectorAll(`input[name="${inputName}"]:checked`);
    return [...boxes].map((el) => el.value);
  }

  function parseBound(raw, kind) {
    const t = raw.trim();
    if (t === "") return kind === "min" ? -Infinity : Infinity;
    const n = Number(t);
    return Number.isFinite(n) ? n : kind === "min" ? -Infinity : Infinity;
  }

  // ── Compare Modal ─────────────────────────────────────────────────────────
  function showCompareModal(group, allProducts) {
    const existing = document.getElementById("pc-compare-modal-overlay");
    if (existing) existing.remove();

    // Dynamically find cross-platform matches and keep ONLY the cheapest per platform
    const bestByPlatform = new Map();

    function maybeAddOffer(o) {
      if (!bestByPlatform.has(o.platform) || o.price < bestByPlatform.get(o.platform).price) {
        bestByPlatform.set(o.platform, o);
      }
    }
    
    group.offers.forEach(maybeAddOffer);

    if (allProducts) {
      allProducts.forEach(p => {
        if (p.platform !== group.offers[0].platform && textSimilarity(group.name, p.name) >= 0.55) {
          maybeAddOffer({ platform: p.platform, price: Number(p.price) || 0, url: p.url });
        }
      });
    }

    const crossPlatformOffers = Array.from(bestByPlatform.values());
    crossPlatformOffers.sort((a, b) => a.price - b.price);

    const minPrice = crossPlatformOffers.length ? Math.min(...crossPlatformOffers.map(o => o.price)) : null;

    const imgHtml = group.image_url
      ? `<img class="pc-modal-img" src="${escapeHtml(group.image_url)}" alt="" loading="lazy" onerror="this.outerHTML='<div class=\\'pc-modal-img-placeholder\\'>📦</div>'">`
      : `<div class="pc-modal-img-placeholder">📦</div>`;

    const brandName = group.brand || "";
    let displayName = group.name.replace(new RegExp("^" + escapeRegExp(brandName) + "\\s*"), "").trim();
    if (!displayName) displayName = group.name;

    const rowsHtml = crossPlatformOffers.length
      ? crossPlatformOffers.map(o => {
          const isCheapest = o.price === minPrice;
          const badge = isCheapest ? `<span class="pc-cheapest-badge">Best Price</span>` : "";
          return `
            <div class="pc-platform-row ${isCheapest ? 'pc-cheapest' : ''}">
              <span class="pc-plat-name">${escapeHtml(o.platform)}${badge}</span>
              <span class="pc-plat-price ${isCheapest ? 'pc-cheapest-price' : ''}">${formatPrice(o.price)}</span>
              ${o.url ? `<a href="${escapeHtml(o.url)}" target="_blank" rel="noopener noreferrer" class="pc-buy-btn">Buy Now</a>` : ""}
            </div>`;
        }).join("")
      : `<p class="pc-no-offers">No offers available.</p>`;

    const overlay = document.createElement("div");
    overlay.id = "pc-compare-modal-overlay";
    overlay.className = "pc-modal-overlay";
    overlay.innerHTML = `
      <div class="pc-modal" role="dialog" aria-modal="true" aria-label="Compare prices">
        <div class="pc-modal-header">
          ${imgHtml}
          <div class="pc-modal-title-block">
            ${brandName ? `<div class="pc-modal-brand">${escapeHtml(brandName)}</div>` : ""}
            <div class="pc-modal-name">${escapeHtml(displayName)}</div>
          </div>
          <button class="pc-modal-close" id="pc-modal-close-btn" aria-label="Close">✕</button>
        </div>
        <div class="pc-modal-body">
          <div class="pc-modal-subtitle">Price comparison across platforms</div>
          <div class="pc-platform-rows">${rowsHtml}</div>
        </div>
      </div>`;

    document.body.appendChild(overlay);
    document.getElementById("pc-modal-close-btn").addEventListener("click", () => overlay.remove());
    overlay.addEventListener("click", (e) => { if (e.target === overlay) overlay.remove(); });
    document.addEventListener("keydown", function onEsc(e) {
      if (e.key === "Escape") { overlay.remove(); document.removeEventListener("keydown", onEsc); }
    });
  }

  function createController(els) {
    let lastGroups = [];
    let renderedGroups = [];
    let cachedQuery = "";
    let cachedProducts = [];

    function applyFilters() {
      const minNum = parseBound(els.filterMinPrice.value, "min");
      const maxNum = parseBound(els.filterMaxPrice.value, "max");
      const selectedBrands = getSelectedValues(els.brandList, "brand");
      const selectedCats = getSelectedValues(els.categoryList, "category");
      const selectedPlatforms = getSelectedValues(els.platformList, "platform");

      return lastGroups.filter((g) => {
        if (g.minPrice < minNum || g.minPrice > maxNum) return false;
        if (selectedBrands.length > 0 && !selectedBrands.includes(g.brand)) return false;
        if (selectedCats.length > 0 && !selectedCats.includes(g.category)) return false;
        if (selectedPlatforms.length > 0 && !selectedPlatforms.includes(g.offers[0].platform)) return false;
        return true;
      });
    }

    function renderProductCards(groups) {
      renderedGroups = groups;
      const platformClass = (p) => PLATFORM_CLASS[p] || "platform-amazon";
      return groups
        .map((g, idx) => {
          const img = g.image_url
            ? `<img src="${escapeHtml(g.image_url)}" alt="" loading="lazy" onerror="this.parentElement.innerHTML='<div class=\\'placeholder\\'>📦</div>'">`
            : '<div class="placeholder">📦</div>';
          const brandName = g.brand;
          let formattedName = g.name.replace(new RegExp("^" + escapeRegExp(brandName) + "\\s*"), "").trim();
          if (!formattedName) formattedName = g.name;

          const offersHtml = g.offers
            .map((o) => {
              const pClass = platformClass(o.platform);
              return `<div class="platform-price-row">
          <a href="${escapeHtml(o.url)}" target="_blank" rel="noopener noreferrer" class="platform-link">
            <span class="platform-badge ${pClass}">${escapeHtml(o.platform)}</span>
            <span class="platform-price-val">${formatPrice(o.price)}</span>
          </a>
          <button
            class="atc-btn"
            data-url="${escapeHtml(o.url)}"
            data-platform="${escapeHtml(o.platform)}"
            data-name="${escapeHtml(g.name)}"
            title="Add to cart on ${escapeHtml(o.platform)}"
          >🛒 Add to Cart</button>
        </div>`;
            })
            .join("");
          return `
      <div class="product-card">
        <div class="product-image-container">
          <div class="product-image">${img}</div>
          <button type="button" class="compare-btn" data-idx="${idx}">Compare</button>
        </div>
        <div class="product-body">
          <div class="brand-name">${escapeHtml(brandName)}</div>
          <div class="product-name">${escapeHtml(formattedName)}</div>
          <div class="product-prices-list">${offersHtml}</div>
        </div>
      </div>
    `;
        })
        .join("");
    }

    function updatePriceSummary() {
      if (!lastGroups.length) {
        els.priceRangeSummary.textContent = "";
        return;
      }
      const prices = lastGroups.map((g) => g.minPrice);
      const lo = Math.min(...prices);
      const hi = Math.max(...prices);
      els.priceRangeSummary.textContent = `Range: ${formatPrice(lo)} – ${formatPrice(hi)}`;
    }

    function populateFilterLists() {
      const brands = [...new Set(lastGroups.map((g) => g.brand))].sort((a, b) => a.localeCompare(b));
      const cats = [...new Set(lastGroups.map((g) => g.category))].sort((a, b) => a.localeCompare(b));
      const platforms = [...new Set(lastGroups.map((g) => g.offers[0]?.platform).filter(Boolean))].sort((a, b) => a.localeCompare(b));

      const idPrefix = els.idPrefix || "";

      if (els.platformList) {
        els.platformList.innerHTML = platforms
          .map(
            (p, i) => `
    <div class="filter-check-row sub">
      <input type="checkbox" name="platform" value="${escapeHtml(p)}" id="${idPrefix}plat-cb-${i}" />
      <label for="${idPrefix}plat-cb-${i}">${escapeHtml(p)}</label>
    </div>`
          )
          .join("");
      }

      els.brandList.innerHTML = brands
        .map(
          (b, i) => `
    <div class="filter-check-row brand-row" data-brand-text="${escapeHtml(b.toLowerCase())}">
      <input type="checkbox" name="brand" value="${escapeHtml(b)}" id="${idPrefix}brand-cb-${i}" />
      <label for="${idPrefix}brand-cb-${i}">${escapeHtml(b)}</label>
    </div>`
        )
        .join("");

      els.categoryList.innerHTML = cats
        .map(
          (c, i) => `
    <div class="filter-check-row sub">
      <input type="checkbox" name="category" value="${escapeHtml(c)}" id="${idPrefix}cat-cb-${i}" />
      <label for="${idPrefix}cat-cb-${i}">${escapeHtml(c)}</label>
    </div>`
        )
        .join("");

      const prices = lastGroups.map((g) => g.minPrice);
      const lo = Math.min(...prices);
      const hi = Math.max(...prices);
      els.filterMinPrice.value = String(Math.floor(lo));
      els.filterMaxPrice.value = String(Math.ceil(hi));
      updatePriceSummary();
      filterBrandRows();
    }

    function filterBrandRows() {
      const q = (els.brandSearch.value || "").trim().toLowerCase();
      els.brandList.querySelectorAll(".brand-row").forEach((row) => {
        const text = row.getAttribute("data-brand-text") || "";
        row.style.display = !q || text.includes(q) ? "" : "none";
      });
    }

    function refreshResultsView() {
      if (!lastGroups.length) return;
      const mode = els.sortSelect.value;
      const filtered = applyFilters();
      const sorted = sortGroups(filtered, mode, cachedQuery);
      els.resultsGrid.innerHTML = renderProductCards(sorted);
      const platforms = [...new Set(cachedProducts.map((p) => p.platform))];
      const totalOffers = cachedProducts.length;
      els.resultsInfo.innerHTML = `Showing <strong>${sorted.length}</strong> of <strong>${lastGroups.length}</strong> products (${totalOffers} offers) for "${escapeHtml(cachedQuery)}" — <strong>${platforms.join(", ")}</strong>`;
    }

    function showResults(products, query) {
      cachedProducts = products;
      cachedQuery = query || "";
      lastGroups = buildGroups(products, cachedQuery);

      els.sortSelect.value = "popularity";
      els.brandSearch.value = "";

      els.emptyState.classList.add("hidden");
      els.resultsInfo.classList.remove("hidden");
      els.resultsShell.classList.remove("hidden");
      if (els.resultsWrap) els.resultsWrap.classList.remove("hidden");

      populateFilterLists();
      refreshResultsView();
    }

    function hideResultsShell() {
      els.resultsShell.classList.add("hidden");
      if (els.resultsWrap) els.resultsWrap.classList.add("hidden");
      lastGroups = [];
      cachedProducts = [];
    }

    function setStatus(text) {
      if (els.statusEl) els.statusEl.textContent = text;
    }

    function onFilterChange() {
      refreshResultsView();
    }

    // ── Add to Cart ──────────────────────────────────────────────────

    function showAtcToast(message, type) {
      const toast = document.createElement("div");
      toast.className = `atc-toast atc-toast-${type}`;
      toast.textContent = message;
      document.body.appendChild(toast);
      setTimeout(() => toast.classList.add("atc-toast-show"), 10);
      setTimeout(() => {
        toast.classList.remove("atc-toast-show");
        setTimeout(() => toast.remove(), 400);
      }, 5000);
    }

    async function handleAddToCart(btn) {
      const url      = btn.dataset.url;
      const platform = btn.dataset.platform;
      const name     = btn.dataset.name;

      btn.disabled = true;
      btn.textContent = "⏳ Opening...";
      btn.classList.remove("atc-success", "atc-error");

      // In the extension we call the local FastAPI server; on the web page it's same-origin.
      const apiBase = (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.id)
        ? "http://127.0.0.1:8000"
        : "";

      showAtcToast(`Opening ${platform} in a browser window… this may take ~30s.`, "info");

      try {
        const res = await fetch(`${apiBase}/api/cart/add`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ platform, product_url: url, product_name: name }),
        });
        const data = await res.json();
        if (data.success) {
          btn.textContent = "✅ Added!";
          btn.classList.add("atc-success");
          showAtcToast(data.message, "success");
        } else {
          btn.textContent = "❌ Failed";
          btn.classList.add("atc-error");
          showAtcToast(data.message || "Add to cart failed.", "error");
        }
      } catch (err) {
        btn.textContent = "❌ Error";
        btn.classList.add("atc-error");
        console.error("ATC Fetch Error:", err, "Target:", `${apiBase}/api/cart/add`);
        showAtcToast(`Error: ${err.message}. Target: ${apiBase}/api/cart/add`, "error");
      }

      setTimeout(() => {
        btn.disabled = false;
        btn.textContent = "🛒 Add to Cart";
        btn.classList.remove("atc-success", "atc-error");
      }, 5000);
    }

    function bindEvents() {
      els.sortSelect.addEventListener("change", refreshResultsView);
      els.filterMinPrice.addEventListener("input", onFilterChange);
      els.filterMaxPrice.addEventListener("input", onFilterChange);
      els.brandSearch.addEventListener("input", filterBrandRows);
      els.brandList.addEventListener("change", (e) => {
        if (e.target.matches('input[name="brand"]')) onFilterChange();
      });
      els.categoryList.addEventListener("change", (e) => {
        if (e.target.matches('input[name="category"]')) onFilterChange();
      });
      if (els.platformList) {
        els.platformList.addEventListener("change", (e) => {
          if (e.target.matches('input[name="platform"]')) onFilterChange();
        });
      }
      // Delegated Add to Cart handler — works after every re-render
      els.resultsGrid.addEventListener("click", (e) => {
        const btn = e.target.closest(".atc-btn");
        if (btn) handleAddToCart(btn);
      });
      // Delegated Compare button handler — opens price modal
      els.resultsGrid.addEventListener("click", (e) => {
        const btn = e.target.closest(".compare-btn");
        if (btn) {
          const idx = parseInt(btn.dataset.idx, 10);
          const group = renderedGroups[idx];
          if (group) showCompareModal(group, cachedProducts);
        }
      });
    }

    bindEvents();

    return {
      showResults,
      hideResultsShell,
      refreshResultsView,
      setStatus,
      get lastGroups() {
        return lastGroups;
      },
      get cachedProducts() {
        return cachedProducts;
      },
    };
  }

  global.PriceCompareResults = { createController };
})(typeof self !== "undefined" ? self : this);
