/**
 * IndexedDB storage for products. Max 150 products.
 * FIFO eviction when full.
 */
const DB_NAME = "PriceCompareDB";
const DB_VERSION = 1;
const STORE_NAME = "products";
const MAX_PRODUCTS = 150;

function openDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onerror = () => reject(req.error);
    req.onsuccess = () => resolve(req.result);
    req.onupgradeneeded = (e) => {
      const db = e.target.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: "id", autoIncrement: true });
        store.createIndex("platform", "platform", { unique: false });
        store.createIndex("addedAt", "addedAt", { unique: false });
      }
    };
  });
}

async function getAllProducts() {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly");
    const req = tx.objectStore(STORE_NAME).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
    tx.oncomplete = () => db.close();
  });
}

async function addProducts(products) {
  let existing = await getAllProducts();

  for (const p of products) {
    const dup = existing.some(
      (e) =>
        e.url === p.url ||
        (e.name === p.name && e.platform === p.platform && Math.abs((e.price || 0) - (p.price || 0)) < 1)
    );
    if (dup) continue;

    const record = {
      name: p.name || "Unknown",
      price: p.price || 0,
      url: p.url || "",
      platform: p.platform || "Unknown",
      image_url: p.image_url || "",
      addedAt: Date.now(),
    };

    const db = await openDB();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      const store = tx.objectStore(STORE_NAME);
      const req = store.add(record);
      req.onsuccess = () => resolve();
      req.onerror = () => reject(req.error);
      tx.oncomplete = () => db.close();
    });

    existing = await getAllProducts();
    if (existing.length > MAX_PRODUCTS) {
      const db2 = await openDB();
      const sorted = existing.slice().sort((a, b) => (a.addedAt || 0) - (b.addedAt || 0));
      const toRemove = sorted.slice(0, existing.length - MAX_PRODUCTS);
      const tx = db2.transaction(STORE_NAME, "readwrite");
      const store = tx.objectStore(STORE_NAME);
      for (const r of toRemove) store.delete(r.id);
      await new Promise((res) => { tx.oncomplete = res; });
      db2.close();
      existing = await getAllProducts();
    }
  }
}

async function searchProducts(query) {
  const all = await getAllProducts();
  if (!query || !query.trim()) return all;
  const q = query.toLowerCase().trim();
  return all.filter(
    (p) =>
      (p.name && p.name.toLowerCase().includes(q)) ||
      (p.platform && p.platform.toLowerCase().includes(q))
  );
}

async function getProductCount() {
  const all = await getAllProducts();
  return all.length;
}
