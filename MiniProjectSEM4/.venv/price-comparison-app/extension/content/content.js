/**
 * Content script: extracts products from product listing pages.
 * Runs in page context (user's IP). Sends extracted data to background.
 */
(function () {
  const host = window.location.hostname;

  function parsePrice(str) {
    if (!str || typeof str !== "string") return 0;
    const m = str.replace(/[^\d.]/g, "");
    const n = parseFloat(m);
    return isNaN(n) ? 0 : n;
  }

  function extractAmazon() {
    const results = [];
    const items = document.querySelectorAll('[data-component-type="s-search-result"]');
    for (const item of items) {
      try {
        const titleEl = item.querySelector("h2 a span");
        const priceEl = item.querySelector(".a-price .a-offscreen");
        const linkEl = item.querySelector("h2 a");
        const imgEl = item.querySelector("img.s-image");
        const title = titleEl ? titleEl.textContent.trim() : "";
        const priceStr = priceEl ? priceEl.textContent : "";
        let href = linkEl ? linkEl.getAttribute("href") || "" : "";
        if (href && !href.startsWith("http")) href = "https://www.amazon.in" + href;
        const img = imgEl ? imgEl.getAttribute("src") : null;
        const price = parsePrice(priceStr);
        if (title && price > 0)
          results.push({ name: title.slice(0, 200), price, url: href, platform: "Amazon", image_url: img });
      } catch (e) {}
    }
    return results;
  }

  function extractFlipkart() {
    const results = [];
    const seenUrls = new Set();
    const selectors = [
      "[data-id]",
      "div[data-tkid]",
      "._1AtVbE",
      "[class*='_2kHMtA']",
      "[class*='tUxRFH']",
      "div[class*='_75nlfW']",
      "a[href*='/p/']",
    ];
    let items = [];
    for (const sel of selectors) {
      items = document.querySelectorAll(sel);
      if (items.length > 2) break;
    }
    for (const item of items) {
      try {
        const linkEl = item.matches("a[href*='/p/']") ? item : item.querySelector("a[href*='/p/']") || item.querySelector("a[href*='flipkart.com']");
        if (!linkEl) continue;
        const root = item.matches("a") ? (item.closest("div[data-id]") || item.closest("[class*='_2kHMtA']") || item.parentElement || item) : item;
        
        // Add new KzD99D class for Flipkart's new UI rendering
        const titleEl = root.querySelector("div.KzD99D") || root.querySelector("a[title]") || root.querySelector("._4rR01T") || root.querySelector("[class*='s1Q9rs']") || linkEl;
        const imgEl = root.querySelector("img[src*='flipkart']") || root.querySelector("img");
        
        let title = "";
        if (titleEl === linkEl) {
          // If falling back to the whole anchor tag, do NOT grab the entire textContent
          title = imgEl ? (imgEl.getAttribute("alt") || "") : "";
        } else {
          title = titleEl ? (titleEl.getAttribute("title") || titleEl.textContent || "").trim() : "";
        }
        
        // Fallback cleanup
        title = title.replace(/add to compare/ig, "").trim();

        let href = linkEl.getAttribute("href") || "";
        if (href && !href.startsWith("http")) href = "https://www.flipkart.com" + href;
        const img = imgEl ? imgEl.getAttribute("src") : null;
        const priceEls = root.querySelectorAll("div.Nx9B0j, ._30jeq3, ._16Jk6d, [class*='_30jeq3']");
        let price = 0;
        for (const el of priceEls) {
          const txt = (el.textContent || "").trim();
          if (/EMI|month|mo\s*$|No Cost|Bank Offer/i.test(txt) || txt.includes("/")) continue;
          const p = parsePrice(txt);
          if (p > 1000 && p > price) price = p;
        }
        if (price === 0) {
          const fallback = root.querySelector("div.Nx9B0j, ._30jeq3, ._16Jk6d, [class*='_30jeq3']");
          if (fallback) {
            const p = parsePrice(fallback.textContent || "");
            if (p > 1000) price = p;
          }
        }
        
        // Final aggressive validation to ensure we reject layout blocks (paginators, currently unavailable strings, bare compare buttons)
        if (title.length < 8) continue;
        if (/^(add to compare|currently|unavailable|\d+\.)$/i.test(title.trim())) continue;
        
        if (title && price > 0 && !seenUrls.has(href)) {
          seenUrls.add(href);
          results.push({ name: title.slice(0, 200), price, url: href, platform: "Flipkart", image_url: img });
        }
      } catch (e) {}
    }
    return results;
  }

  function extractCroma() {
    const results = [];
    const seen = new Set();
    const selectors = [
      "li.product-item",
      "[class*='product-item']",
      "[class*='plp-product']",
      ".cp-product",
      "ul.product-grid li",
      "div[data-product]",
      "div[class*='product-card']",
      "a[href*='/p/']",
    ];
    let items = [];
    for (const sel of selectors) {
      items = document.querySelectorAll(sel);
      if (items.length > 2) break;
    }
    for (const item of items) {
      try {
        const linkEl = item.matches("a[href*='/p/']") ? item : item.querySelector("a[href*='/p/']");
        if (!linkEl) continue;
        let href = linkEl.getAttribute("href") || "";
        if (href && !href.startsWith("http")) href = "https://www.croma.com" + href;
        if (seen.has(href)) continue;
        const card = item.matches("a") ? item.closest("li, [class*='product'], div[class*='card']") || item.parentElement || item : item;
        const titleEl = card ? (card.querySelector("h3") || card.querySelector("h2") || linkEl) : linkEl;
        const title = (titleEl ? titleEl.textContent : linkEl.textContent || "").trim().split("\n")[0].trim();
        const priceEl = card ? card.querySelector("[class*='amount'], [class*='price'], [class*='Price']") : null;
        const priceStr = priceEl ? priceEl.textContent : (card ? card.innerText : "");
        const price = parsePrice(priceStr);
        const imgEl = (card || item).querySelector("img");
        let img = null;
        if (imgEl) {
          img = imgEl.getAttribute("data-src") || imgEl.getAttribute("src");
        }
        if (title && title.length > 3 && price > 0) {
          seen.add(href);
          results.push({ name: title.slice(0, 200), price, url: href, platform: "Croma", image_url: img });
        }
      } catch (e) {}
    }
    return results;
  }

  function extractReliance() {
    const results = [];
    // Broadened selectors to catch any React-rendered product blocks
    const selectors = [
      "div.sp__grid", 
      "div[class*='product']", 
      "li.pb-item", 
      "[class*='ProductCard']", 
      ".slider-text",
      "div.blck__prod",
      "a[href*='/product']"
    ];
    
    let items = [];
    for (const sel of selectors) {
      items = document.querySelectorAll(sel);
      if (items.length > 2) break;
    }
    
    for (const item of items) {
      try {
        const titleEl = item.querySelector("p.sp__name, .sp__name, .pdp__title, [class*='product-title'], [class*='name'], p, h2, [class*='head']");
        const priceEl = item.querySelector("[class*='price'], .slp__prc, span[class*='Amount'], .TextWeb__Text, .TextWeb__Text-sc-1");
        const linkEl = item.matches("a") ? item : item.querySelector("a[href*='/product']");
        const imgEl = item.querySelector("img");
        
        const title = titleEl ? titleEl.textContent.trim() : "";
        const priceStr = priceEl ? priceEl.textContent : "";
        
        let href = linkEl ? linkEl.getAttribute("href") || "" : "";
        if (href && !href.startsWith("http")) href = "https://www.reliancedigital.in" + href;
        
        const img = imgEl ? (imgEl.getAttribute("data-src") || imgEl.getAttribute("src")) : null;
        const price = parsePrice(priceStr);
        
        if (title && price > 0 && title.length > 3) {
          results.push({ name: title.slice(0, 200), price, url: href, platform: "Reliance Digital", image_url: img });
        }
      } catch (e) {}
    }
    return results;
  }

  function runAndSend() {
    let products = [];
    if (host.includes("amazon.in")) products = extractAmazon();
    else if (host.includes("flipkart.com")) products = extractFlipkart();
    else if (host.includes("croma.com")) products = extractCroma();
    else if (host.includes("reliancedigital.in")) products = extractReliance();
    
    if (products.length > 0) {
      chrome.runtime.sendMessage({ type: "productsExtracted", products });
      return true; // found products
    }
    return false; // nothing yet
  }

  // Brave/Chrome aggressive shields and React lazy loading can delay elements.
  // Poll every 1.5s for up to 15 seconds, stopping early if we get a good batch.
  let attempts = 0;
  function attemptPolling() {
    attempts++;
    const found = runAndSend();
    // If we haven't found anything (or want to keep checking for late-loaders)
    // and we haven't hit our 10 attempt limit (~15 seconds), try again.
    if (attempts < 10) {
      setTimeout(attemptPolling, 1500);
    }
  }

  // Start polling immediately
  attemptPolling();
})();
