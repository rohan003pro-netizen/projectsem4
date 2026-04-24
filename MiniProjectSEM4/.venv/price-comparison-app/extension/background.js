/**
 * Background service worker.
 * Fetches search results from all 4 platforms by:
 * 1. Opening tabs so content scripts can extract (works well for Croma)
 * 2. ALSO using fetch() + HTML parsing as a fallback for sites that
 *    block content scripts (Amazon, Flipkart, Reliance on Brave)
 */
let currentSearchId = null;
let currentQuery = "";
let collectedProducts = [];

function getSearchUrls(query) {
  const q = encodeURIComponent(query);
  const qCroma = encodeURIComponent(query + ":relevance");
  return {
    amazon: `https://www.amazon.in/s?k=${q}`,
    flipkart: `https://www.flipkart.com/search?q=${q}`,
    croma: `https://www.croma.com/searchB?q=${qCroma}&text=${q}`,
    reliance: `https://www.reliancedigital.in/search?q=${q}`,
  };
}

// ── HTML parsing helpers ──────────────────────────────────────────────────────
function parsePrice(str) {
  if (!str) return 0;
  const m = str.replace(/[^\d.]/g, "");
  return parseFloat(m) || 0;
}

function parseAmazonHtml(html) {
  const results = [];
  // Match each search result block
  const itemRegex = /data-component-type="s-search-result"[^>]*>([\s\S]*?)(?=data-component-type="s-search-result"|$)/gi;
  let match;
  while ((match = itemRegex.exec(html)) !== null) {
    try {
      const block = match[1];
      // Title
      const titleMatch = block.match(/<span[^>]*class="a-size-medium[^"]*"[^>]*>([\s\S]*?)<\/span>/i)
        || block.match(/<span[^>]*class="a-size-base-plus[^"]*"[^>]*>([\s\S]*?)<\/span>/i)
        || block.match(/<h2[^>]*>[\s\S]*?<span[^>]*>([\s\S]*?)<\/span>/i);
      if (!titleMatch) continue;
      const name = titleMatch[1].replace(/<[^>]+>/g, "").trim();
      if (!name || name.length < 5) continue;

      // Price
      const priceMatch = block.match(/<span[^>]*class="a-offscreen"[^>]*>([\s\S]*?)<\/span>/i);
      const price = priceMatch ? parsePrice(priceMatch[1]) : 0;
      if (price <= 0) continue;

      // URL
      const urlMatch = block.match(/<a[^>]*href="(\/[^"]*\/dp\/[^"]*)"/i)
        || block.match(/<h2[^>]*>[\s\S]*?<a[^>]*href="([^"]*)"/i);
      let url = urlMatch ? urlMatch[1] : "";
      if (url) url = url.replace(/&amp;/g, "&");
      if (url && url.startsWith("javascript")) url = "";
      if (url && !url.startsWith("http")) url = "https://www.amazon.in" + url;

      // Image
      const imgMatch = block.match(/<img[^>]*class="s-image"[^>]*src="([^"]*)"/i);
      const image_url = imgMatch ? imgMatch[1] : null;

      results.push({ name: name.slice(0, 200), price, url, platform: "Amazon", image_url });
    } catch (e) { }
  }
  return results;
}

function parseFlipkartHtml(html) {
  const results = [];
  const seen = new Set();

  // Flipkart product links with titles
  const linkRegex = /<a[^>]*href="(\/[^"]*\/p\/[^"]*)\"[^>]*title="([^"]*)"/gi;
  let match;
  while ((match = linkRegex.exec(html)) !== null) {
    try {
      const url = "https://www.flipkart.com" + match[1];
      const name = match[2].trim();
      if (!name || name.length < 8 || seen.has(url)) continue;
      if (/^(add to compare|currently|unavailable|\d+\.|apple|add)$/i.test(name)) continue;
      seen.add(url);

      // Search for price near this product (look ahead in HTML)
      const startIdx = match.index;
      const searchBlock = html.substring(Math.max(0, startIdx - 2000), startIdx + 3000);
      const priceMatch = searchBlock.match(/₹\s*([\d,]+)/);
      const price = priceMatch ? parsePrice(priceMatch[1]) : 0;
      if (price <= 0) continue;

      // Image
      const imgMatch = searchBlock.match(/<img[^>]*src="(https:\/\/rukminim[^"]*)"/i);
      const image_url = imgMatch ? imgMatch[1] : null;

      results.push({ name: name.slice(0, 200), price, url, platform: "Flipkart", image_url });
    } catch (e) { }
  }

  // Fallback: try broader matching if title-based approach fails
  if (results.length === 0) {
    const altRegex = /<a[^>]*href="(\/[^"]*\/p\/[^"]*)"[^>]*>([\s\S]*?)<\/a>/gi;
    while ((match = altRegex.exec(html)) !== null) {
      try {
        const url = "https://www.flipkart.com" + match[1];
        if (seen.has(url)) continue;
        
        let inner = match[2].replace(/<[^>]+>/g, " ").trim();
        inner = inner.replace(/add to compare/ig, "").trim();
        
        let name = inner.split(/\s{2,}/)[0]?.trim();
        
        // Try extracting img alt if inner text is generic or short
        const altImgMatch = match[2].match(/<img[^>]*alt="([^"]+)"/i);
        if (altImgMatch && altImgMatch[1].length > 8) {
            name = altImgMatch[1].trim();
        }
        
        if (!name || name.length < 8) continue;
        if (/^(add to compare|currently|unavailable|\d+\.|apple|add)$/i.test(name)) continue;

        const blockAfter = html.substring(match.index, match.index + 3000);
        const priceMatch = blockAfter.match(/₹\s*([\d,]+)/);
        const price = priceMatch ? parsePrice(priceMatch[1]) : 0;
        if (price <= 0) continue;

        seen.add(url);
        const imgMatch = blockAfter.match(/<img[^>]*src="(https:\/\/rukminim[^"]*)"/i);
        results.push({ name: name.slice(0, 200), price, url, platform: "Flipkart", image_url: imgMatch?.[1] || null });
      } catch (e) { }
    }
  }
  return results;
}

function parseCromaHtml(html) {
  const results = [];
  const seen = new Set();
  // Croma product links: /p/...
  const linkRegex = /<a[^>]*href="(\/[^"]*\/p\/[^"]*)"/gi;
  let match;
  while ((match = linkRegex.exec(html)) !== null) {
    try {
      let url = "https://www.croma.com" + match[1];
      if (seen.has(url)) continue;
      seen.add(url);

      const block = html.substring(Math.max(0, match.index - 1500), match.index + 2000);

      // Title from h3 or nearby text
      const titleMatch = block.match(/<h3[^>]*>([\s\S]*?)<\/h3>/i)
        || block.match(/<h2[^>]*>([\s\S]*?)<\/h2>/i);
      const name = titleMatch ? titleMatch[1].replace(/<[^>]+>/g, "").trim().split("\n")[0].trim() : "";
      if (!name || name.length < 5) continue;

      // Price
      const priceMatch = block.match(/₹\s*([\d,]+)/);
      const price = priceMatch ? parsePrice(priceMatch[1]) : 0;
      if (price <= 0) continue;

      // Image
      const imgMatch = block.match(/<img[^>]*(?:data-src|src)="([^"]*(?:croma|media)[^"]*)"/i);

      results.push({ name: name.slice(0, 200), price, url, platform: "Croma", image_url: imgMatch?.[1] || null });
    } catch (e) { }
  }
  return results;
}

function parseRelianceHtml(html) {
  const results = [];
  // Reliance product links
  const linkRegex = /<a[^>]*href="([^"]*\/product[^"]*)"/gi;
  const seen = new Set();
  let match;
  while ((match = linkRegex.exec(html)) !== null) {
    try {
      let url = match[1];
      if (url && url.startsWith("javascript")) url = "";
      if (url && !url.startsWith("http")) url = "https://www.reliancedigital.in" + url;
      if (seen.has(url)) continue;
      seen.add(url);

      const block = html.substring(Math.max(0, match.index - 1500), match.index + 2500);

      // Title
      const titleMatch = block.match(/<p[^>]*class="[^"]*sp__name[^"]*"[^>]*>([\s\S]*?)<\/p>/i)
        || block.match(/<p[^>]*>([\s\S]*?)<\/p>/i);
      const name = titleMatch ? titleMatch[1].replace(/<[^>]+>/g, "").trim() : "";
      if (!name || name.length < 5 || name.length > 200) continue;

      // Price
      const priceMatch = block.match(/₹\s*([\d,]+)/);
      const price = priceMatch ? parsePrice(priceMatch[1]) : 0;
      if (price <= 0) continue;

      // Image
      const imgMatch = block.match(/<img[^>]*src="([^"]*(?:reliance|media)[^"]*)"/i)
        || block.match(/<img[^>]*src="(https:\/\/[^"]*)"/i);

      results.push({ name: name.slice(0, 200), price, url, platform: "Reliance Digital", image_url: imgMatch?.[1] || null });
    } catch (e) { }
  }
  return results;
}

// ── Fetch + parse approach ────────────────────────────────────────────────────
async function fetchAndParse(url, parser, platformName) {
  try {
    const resp = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9",
      },
    });
    if (!resp.ok) return [];
    const html = await resp.text();
    return parser(html);
  } catch (e) {
    console.log(`[PriceCompare] Fetch failed for ${platformName}:`, e.message);
    return [];
  }
}

function broadcastResults(final = false) {
  try {
    chrome.runtime.sendMessage({
      type: "searchResults",
      searchId: currentSearchId,
      query: currentQuery,
      products: [...collectedProducts],
      final,
    });
  } catch (_) { }
}

// ── Message handler ───────────────────────────────────────────────────────────
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  (async () => {
    if (msg.type === "startSearch") {
      currentSearchId = msg.searchId;
      currentQuery = msg.query || "";
      collectedProducts = [];

      const urls = getSearchUrls(currentQuery);

      // ALSO open tabs for content script extraction (as before)
      let winId = null;
      try {
        const win = await chrome.windows.create({
          url: [urls.amazon, urls.flipkart, urls.croma, urls.reliance],
          type: "normal",
          state: "minimized",
          focused: false,
        });
        winId = win.id;
      } catch (e) {
        console.log("[PriceCompare] Could not open tabs:", e.message);
      }

      // In parallel, fetch HTML directly and parse
      const fetches = [
        fetchAndParse(urls.amazon, parseAmazonHtml, "Amazon"),
        fetchAndParse(urls.flipkart, parseFlipkartHtml, "Flipkart"),
        fetchAndParse(urls.croma, parseCromaHtml, "Croma"),
        fetchAndParse(urls.reliance, parseRelianceHtml, "Reliance Digital"),
      ];

      // Process results as they come in
      for (const fetchPromise of fetches) {
        fetchPromise.then(products => {
          if (products.length > 0) {
            collectedProducts.push(...products);
            broadcastResults(false);
          }
        }).catch(() => { });
      }

      // Wait for all fetches to complete, then close tabs
      Promise.allSettled(fetches).then(async () => {
        // Wait extra time for content scripts to also report back
        setTimeout(async () => {
          try {
            if (winId != null) await chrome.windows.remove(winId);
          } catch (_) { }
          broadcastResults(true);
        }, 15000);
      });

      return { ok: true };
    }

    if (msg.type === "productsExtracted") {
      // Content script results (Croma usually works via this path)
      if (msg.products && msg.products.length > 0 && currentSearchId != null) {
        // Dedupe: don't add if we already have products from this platform via fetch
        const existingPlatforms = new Set(collectedProducts.map(p => p.platform));
        const platformOfNew = msg.products[0]?.platform;

        if (!existingPlatforms.has(platformOfNew)) {
          collectedProducts.push(...msg.products);
        } else {
          // Merge: add any products from content script not already present
          const existingUrls = new Set(collectedProducts.map(p => p.url));
          const newProducts = msg.products.filter(p => !existingUrls.has(p.url));
          collectedProducts.push(...newProducts);
        }
        broadcastResults(false);
      }
      return { ok: true };
    }

    return null;
  })().then(sendResponse);
  return true;
});
