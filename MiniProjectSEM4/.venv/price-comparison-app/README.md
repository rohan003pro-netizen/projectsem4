# Electronics Price Comparison & Checkout Automation

Find the cheapest electronics across **Amazon**, **Flipkart**, and **Croma**, and automate the "Add to Cart" process directly from the app.

## 🚀 Key Features

- **Price Comparison**: Compare real-time prices across major Indian e-commerce platforms.
- **Smart Deduplication**: Groups similar products (e.g., "iPhone 15 Black" vs "Apple iPhone 15") using name-similarity clustering.
- **Add to Cart Automation**: Trigger a visible Playwright browser session that automatically:
    - Navigates to the product page.
    - Adds the item to the cart.
    - Proceeds to the final checkout step (stopping just before "Confirm Order").
- **Chrome Extension**: Compare prices while browsing on vendor websites.

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────────────┐
│   FastAPI       │────▶│  PostgreSQL  │◀────│  Data Pipeline      │
│   (Main API)    │     │  (Live DB)   │     │  (Clean + Dedupe)   │
└─────────────────┘     └──────────────┘     └──────────▲──────────┘
        │                        │                       │
        │                        │                       │
        ▼                        │              ┌────────┴──────────┐
┌─────────────────┐              │              │  Celery / Workers │
│   Frontend UI   │              │              │  (Scrapers +      │
│   + Extension   │──────────────┴──────────────│   Automation)     │
└─────────────────┘   Redis/Celery Queue        └───────────────────┘
```

### 1. Client-Facing API (FastAPI)
- **Search**: Queries PostgreSQL for instant results.
- **Refresh**: Enqueues high-priority scraping tasks to update prices.
- **Cart Automation**: Triggers localized Playwright sessions for the "Add to Cart" demo.

### 2. Task Queue & Workers (Redis + Celery)
- Handles background scraping at scale to avoid blocking the main API.
- Supports rotating residential proxies for stealth.

### 3. Browser Automation (Playwright)
- Specialized worker in `workers/automation.py` runs visibility-enabled Chromium sessions.
- Bypasses "AutomationControlled" detection to simulate human behavior during checkout.

---

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.10+
- PostgreSQL & Redis
- Node.js (for Playwright browser installations)

### 1. Clone & Install Dependencies
```bash
# Install core requirements
pip install -r requirements.txt

# Install Playwright browsers (Crucial for automation)
playwright install chromium
```

### 2. Configure Environment
Create a `.env` file in the root directory:
```env
DATABASE_URL=postgresql://user:password@localhost/price_comparison
REDIS_URL=redis://localhost:6379/0
```

### 3. Initialize Database
```bash
python scripts/init_db.py
```

### 4. Run the Application
**Terminal 1: FastAPI Server**
```bash
uvicorn app:app --reload --port 8000
```

**Terminal 2: Celery Worker (Scraping)**
```bash
celery -A workers.celery_app worker --loglevel=info
```

---

## 🛒 Add to Cart Automation

The "Add to Cart" feature is accessible via the main search results. 
1. Search for a product.
2. Click the **🛒 Add to Cart** button next to a vendor offer.
3. A browser window will open automatically.
4. Watch as the bot navigates and adds the item.
5. The window will stay open at the checkout/cart page for **8 seconds** so you can see the result.

## 📁 Project Structure
```
price-comparison-app/
├── api/                # Search, refresh, and cart endpoints
├── workers/            # Scrapers & checkout automation logic
├── scrapers/           # Platform-specific scraping scripts
├── extension/          # Chrome extension source code
├── static/             # Vanilla CSS/JS Frontend
├── database/           # DB Models & Entity Resolution
└── app.py              # Main FastAPI entry point
```

## 📜 License
This project was developed as a Mini Project for Semester 4 (Electronics / Computer Science). 
Feel free to contribute!
## Dedupe.io

The pipeline uses simple name-similarity clustering. For production entity resolution, you can replace `pipeline/dedupe.py` with [Dedupe.io](https://dedupe.io/) or the open-source [dedupe](https://github.com/dedupeio/dedupe) library.

---

## Browser Extension (uses your IP)

A Chrome extension is available in `extension/`. It uses **your IP** to fetch product data and stores **150 products** locally so you can browse first (like BuyHatke) before searching.

### Quick Start

```bash
cd extension
python scripts/create_icons.py
# Then load the extension folder in chrome://extensions (Developer mode → Load unpacked)
```

See [extension/README.md](extension/README.md) for full usage.
