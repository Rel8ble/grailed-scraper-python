# Grailed Scraper in Python: designer and streetwear listings, prices and price drops as JSON / CSV

Scrape **Grailed**, the peer-to-peer marketplace for designer, streetwear and vintage fashion (about 11 million live listings), from Python: search by keyword (bulk lists are fine), designer, department, category, size, condition, seller region and price range, and get every listing back as clean JSON (designer, title, size, condition, price in USD, original price, every price drop, shipping cost, landed price, likes, seller rating and sales, photo, URL). This repo shows how to call the [Grailed Scraper & API](https://apify.com/rel8ble/grailed-scraper) on Apify with the official `apify-client`, plus a small **price-drop finder** (`example.py`) that turns a search into a price spread, a markdown list and a CSV.

> Disclosure: I built this actor; it's a paid tool on Apify ($0.40 per 1,000 listings, no start fee). Unofficial: not affiliated with or endorsed by Grailed.

## Why use it

- **Resale and flipping**: a scheduled `newest` search per designer with a price ceiling catches underpriced listings early.
- **Price drops**: every row carries `originalPrice`, `discountPercent` and the full `priceDrops` history, so you can sort a search by how far the seller has already come down.
- **Price a piece before you buy or list it**: real asking prices by designer, size and condition, with shipping to your region added (`totalPrice`).
- **Brand and market research**: supply, asking prices and likes per designer and category.
- No headless browser, no login: it reads the same public search service the Grailed shop page calls, up to 1,000 listings per request.

## Quick start (Python)

```bash
pip install "apify-client>=3"
```

```python
from apify_client import ApifyClient

client = ApifyClient("<YOUR_APIFY_TOKEN>")

run = client.actor("rel8ble/grailed-scraper").call(run_input={
    "searchQueries": ["rick owens ramones", "margiela tabi"],
    "conditions": ["new", "gently_used"],
    "priceMax": 600,
    "sort": "newest",
    "maxItems": 100,
})

for row in client.dataset(run.default_dataset_id).iterate_items():
    print(row["price"], row["originalPrice"], row["size"], row["title"])
```

Get your token in the Apify console under Settings > API & Integrations.

## Quick start (Node.js)

```js
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: '<YOUR_APIFY_TOKEN>' });
const run = await client.actor('rel8ble/grailed-scraper').call({
    designers: ['Carhartt'],
    categories: ['outerwear'],
    sort: 'newest',
    maxItems: 200,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(items.length, 'listings', items[0]);
```

## The price-drop finder (`example.py`)

```bash
pip install -r requirements.txt
export APIFY_TOKEN=<YOUR_APIFY_TOKEN>        # PowerShell: $env:APIFY_TOKEN="..."

python example.py "nike dunk" "carhartt jacket"
python example.py "rick owens ramones" --conditions new gently_used --price-max 600
python example.py --designers "Maison Margiela" --categories footwear --min-drop 30
python example.py --from-json sample.json   # offline, no token, uses the real sample below
```

It writes `grailed_listings.csv` and prints, per search: the asking-price spread, the landed price with shipping, how many listings have been marked down and by how much on average, and the listings marked down by at least `--min-drop` percent (default 30).

Real output on `sample.json` (5 rows from a real run of 2 Dec 2026, searches `nike dunk` and `carhartt jacket`):

```
Saved 5 listings to grailed_listings.csv

== carhartt jacket: 3 listings ==
asking price  low $75 | median $109 | high $253
with shipping low $100 | median $129 | high $265
marked down   2 of 3 listings, average 30% off

Price drops of 30% or more:
  -31%     $157 ->   $109  L    Carhartt Active Jacket EJ001 - Olive - Size L
  -30%     $362 ->   $253  XL   Carhartt Coat Men XL Blue Workwear Full Swing Quick Duck Fla

== nike dunk: 2 listings ==
asking price  low $127 | median $234 | high $340
with shipping low $141 | median $248 | high $356
marked down   2 of 2 listings, average 54% off

Price drops of 30% or more:
  -77%   $1,500 ->   $340  9    NIKE DUNK LOW EX ID NYC WORLD HOOPS PACK sb vlone
  -30%     $182 ->   $127  9    Nike Dunk Low Retro White Black Panda Men's Shoes Size 9 DD1
```

What that shows: 4 of these 5 listings had already been marked down, most by about 30%, which is the kind of round first cut sellers make. A 77% "drop" from $1,500 says more about the starting ask than about a bargain, so compare `price` against the median of the same search, not only against `originalPrice`. Five rows is a demo, not a market read; run 200+ per search for real numbers.

## Sample output (one row)

Real row from the same run (seller id, username and profile link are removed from `sample.json`; the actor returns them):

```json
{
  "id": "113710759",
  "url": "https://www.grailed.com/listings/113710759",
  "title": "Carhartt Active Jacket EJ001 - Olive - Size L",
  "brand": "Carhartt",
  "size": "L",
  "condition": "Gently Used",
  "conditionCode": "gently_used",
  "price": 109,
  "currency": "USD",
  "originalPrice": 157,
  "discountPercent": 31,
  "priceDrops": [157, 109],
  "shippingPrice": 20,
  "totalPrice": 129,
  "photoCount": 8,
  "favouritesCount": 0,
  "country": "Europe",
  "department": "menswear",
  "category": "outerwear",
  "categoryPath": "outerwear.heavy_coats",
  "color": "green",
  "makeOffer": true,
  "buyNow": true,
  "isSold": false,
  "uploadedAt": "2026-11-28T22:34:31.042Z",
  "priceUpdatedAt": "2026-12-02T18:26:54.609Z",
  "searchQuery": "carhartt jacket",
  "position": 1
}
```

Full rows also carry `brands`, `photoUrl`, seller rating / feedback count / transactions / trusted flag, `styles`, `segment`, `badges`, `bumpedAt` and `scrapedAt`. Field names match my [Vinted scraper](https://github.com/Rel8ble/vinted-scraper-python) (`brand`, `size`, `conditionCode`, `price`, `totalPrice`, `favouritesCount`, `searchQuery`), so one script can read both.

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `searchQueries` | array | `["nike dunk", "carhartt jacket"]` | Search words, one search each (bulk) |
| `startUrls` | array | - | Grailed search, designer or single-listing URLs |
| `designers` | array | - | Designer names, matched to Grailed's list; several = OR |
| `departments` | array | both | `menswear` and / or `womenswear` |
| `categories` | array | - | e.g. `footwear`, `outerwear`, `footwear.lowtop_sneakers` |
| `sizes` | array | - | `m`, `l`, `32`, `9.5`, `one size` |
| `conditions` | array | all | `new`, `gently_used`, `used`, `very_worn` |
| `locations` | array | worldwide | Seller region: United States, Canada, United Kingdom, Europe, Asia, Australia/NZ, Other |
| `priceMin` / `priceMax` | integer | - | Asking price range in USD |
| `postedWithinDays` | integer | - | Only listings created in the last N days |
| `sort` | string | `relevance` | `relevance`, `newest`, `price_low_to_high`, `price_high_to_low`, `popular`, `most_followed` |
| `shippingRegion` | string | `us` | Which shipping rate fills `shippingPrice` and `totalPrice` |
| `maxItems` | integer | `50` | Listings per search |

The full list (exclude keywords, total cap, concurrency) is on the actor's Input tab.

## Price

**$0.40 per 1,000 listings**, pay per result, no start fee; failed requests are never charged. A 100-listing check costs $0.04; 10,000 listings cost $4.00. New Apify accounts get monthly free credit.

## Limits

- Live listings only: no sold listings or sold prices (Grailed's robots.txt bars its sold pages), no descriptions, cover photo only.
- Prices are in USD, as Grailed lists them.
- Rows where the seller does not ship to your `shippingRegion` have `shippingPrice` and `totalPrice` set to null.

## Links

- Actor on the Apify Store: https://apify.com/rel8ble/grailed-scraper
- Related repos: [vinted-scraper-python](https://github.com/Rel8ble/vinted-scraper-python), [ebay-scraper-python](https://github.com/Rel8ble/ebay-scraper-python), [kleinanzeigen-scraper-python](https://github.com/Rel8ble/kleinanzeigen-scraper-python)

## License

MIT, see [LICENSE](LICENSE).

Need a custom scraper or a ready dataset? Hire me on Fiverr: https://www.fiverr.com/rel8ble
