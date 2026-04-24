# SmartOrderPro — Browser Extension

Compare prices across **Amazon**, **Flipkart**, **Croma**, and **Reliance Digital** from one place. Uses your IP — no backend servers. Results sorted **cheapest to expensive**.

## How It Works

1. **Single page** — Click the extension icon to open the search page.
2. **Enter a product** — Type your search (e.g. "iPhone 15", "Sony headphones") and click Search.
3. **Tabs open** — Amazon, Flipkart, Croma, Reliance Digital open in new tabs; pages load with your IP.
4. **Results appear** — As each page loads, products are extracted and shown in the search page, sorted cheapest first.

## Installation

1. **Create icons** (required for Chrome):
   ```bash
   cd extension
   python scripts/create_icons.py
   ```

2. **Load in Chrome**:
   - Open `chrome://extensions`
   - Enable **Developer mode**
   - Click **Load unpacked**
   - Select the `extension` folder

3. Pin the extension to the toolbar for easy access.

## Usage

1. Click the extension icon → the search page opens.
2. Enter a product name (e.g. "iPhone 15", "MacBook", "Sony WH-1000XM5") and click **Search**.
3. Tabs open for Amazon, Flipkart, Croma, Reliance Digital. Keep them open until pages load.
4. Results appear on the search page as tabs load — **sorted cheapest first**.
5. Click a product card to open it on the store.

## Supported Sites

- `amazon.in/s?k=*`
- `flipkart.com/search*`
- `croma.com/search*`
- `reliancedigital.in/search*`

## Entity Resolution (SBERT-style)

The extension groups products from different retailers using **text similarity** (Dice coefficient on tokens, threshold 0.9). Example:

- Amazon: "Apple iPhone 15 (128 GB) - Blue"
- Croma: "iPhone 15 128GB Blue Mobile"
- **→ Grouped together** for side-by-side price comparison

For production SBERT-quality resolution, use the Python backend:
```bash
pip install sentence-transformers
# See entity_resolution.py for cluster_products()
```

## Files

```
extension/
├── manifest.json       # Extension manifest (Manifest V3)
├── background.js       # Service worker (tab opening, result collection)
├── search/             # Single search page UI
│   ├── search.html
│   ├── search.js
│   └── search.css
├── content/content.js  # Product extraction from listing pages
├── icons/              # Extension icons (run create_icons.py first)
└── scripts/create_icons.py
```
