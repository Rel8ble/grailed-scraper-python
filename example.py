"""Grailed price-drop finder: which designer / streetwear listings were just marked down?

Runs the rel8ble/grailed-scraper actor on Apify (or reads a saved JSON file),
writes every listing to grailed_listings.csv and prints, per search:
  - asking-price spread (low / median / high) and the landed price with shipping
  - how many listings have been marked down, and the average discount
  - the deepest price drops (original price -> current price)

Examples:
  python example.py "nike dunk" "carhartt jacket"
  python example.py "rick owens ramones" --conditions new gently_used --price-max 600
  python example.py --designers "Maison Margiela" --categories footwear --min-drop 30
  python example.py --from-json sample.json        # offline, no token needed
"""

import argparse
import csv
import json
import os
import statistics
import sys
from collections import defaultdict

ACTOR_ID = "rel8ble/grailed-scraper"
CSV_FIELDS = [
    "searchQuery", "position", "brand", "title", "size", "condition", "price",
    "originalPrice", "discountPercent", "shippingPrice", "totalPrice",
    "favouritesCount", "country", "category", "uploadedAt", "priceUpdatedAt", "url",
]


def run_actor(args):
    from apify_client import ApifyClient  # pip install apify-client

    token = os.environ.get("APIFY_TOKEN", "<YOUR_APIFY_TOKEN>")
    if token.startswith("<"):
        sys.exit("Set APIFY_TOKEN (Apify console > Settings > API & Integrations).")
    run_input = {"maxItems": args.max_items, "sort": args.sort}
    if args.queries:
        run_input["searchQueries"] = args.queries
    if args.designers:
        run_input["designers"] = args.designers
    if args.categories:
        run_input["categories"] = args.categories
    if args.conditions:
        run_input["conditions"] = args.conditions
    if args.price_min is not None:
        run_input["priceMin"] = args.price_min
    if args.price_max is not None:
        run_input["priceMax"] = args.price_max

    client = ApifyClient(token)
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    return list(client.dataset(run["defaultDatasetId"]).iterate_items())


def usd(v):
    return "-" if v is None else f"${v:,.0f}"


def report(rows, min_drop):
    by_query = defaultdict(list)
    for r in rows:
        by_query[r.get("searchQuery") or "(filters / url)"].append(r)

    for query, items in by_query.items():
        prices = sorted(r["price"] for r in items if isinstance(r.get("price"), (int, float)))
        landed = sorted(r["totalPrice"] for r in items if isinstance(r.get("totalPrice"), (int, float)))
        dropped = [r for r in items if isinstance(r.get("discountPercent"), (int, float)) and r["discountPercent"] > 0]

        print(f"\n== {query}: {len(items)} listings ==")
        if prices:
            print(f"asking price  low {usd(prices[0])} | median {usd(statistics.median(prices))} | high {usd(prices[-1])}")
        if landed:
            print(f"with shipping low {usd(landed[0])} | median {usd(statistics.median(landed))} | high {usd(landed[-1])}")
        if dropped:
            avg = statistics.mean(r["discountPercent"] for r in dropped)
            print(f"marked down   {len(dropped)} of {len(items)} listings, average {avg:.0f}% off")

        deep = sorted((r for r in dropped if r["discountPercent"] >= min_drop),
                      key=lambda r: -r["discountPercent"])
        if deep:
            print(f"\nPrice drops of {min_drop}% or more:")
            for r in deep[:10]:
                print(f"  -{r['discountPercent']:>2.0f}%  {usd(r.get('originalPrice')):>7} -> {usd(r['price']):>6}"
                      f"  {(r.get('size') or ''):<4} {r['title'][:60]}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("queries", nargs="*", help="search words, one search each")
    p.add_argument("--designers", nargs="*", help='designer names, e.g. "Rick Owens" Nike')
    p.add_argument("--categories", nargs="*", help="e.g. footwear outerwear tops.sweatshirts_hoodies")
    p.add_argument("--conditions", nargs="*", help="new gently_used used very_worn")
    p.add_argument("--price-min", type=int)
    p.add_argument("--price-max", type=int)
    p.add_argument("--sort", default="newest",
                   choices=["relevance", "newest", "price_low_to_high", "price_high_to_low", "popular", "most_followed"])
    p.add_argument("--max-items", type=int, default=200, help="listings per search (default 200)")
    p.add_argument("--min-drop", type=float, default=30, help="list price drops of at least this percent (default 30)")
    p.add_argument("--from-json", help="read listings from a saved dataset JSON instead of calling Apify")
    p.add_argument("--out", default="grailed_listings.csv")
    args = p.parse_args()

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            rows = json.load(f)
    else:
        if not args.queries and not args.designers:
            args.queries = ["nike dunk"]
        rows = run_actor(args)

    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} listings to {args.out}")
    report(rows, args.min_drop)


if __name__ == "__main__":
    main()
