# Norex Studios asset showcase

This is a small, dependency-free static site. The product list and editable site copy live in [`assets.json`](./assets.json); the page layout and styling are separate.

## Sync from the Unity Asset Store

Run this from the project folder whenever you want to refresh the catalog:

```powershell
python update_assets.py
```

To preview how many assets will be added or refreshed without changing the JSON:

```powershell
python update_assets.py --dry-run
```

The updater reads the publisher ID from `publisherUrl` in `assets.json` and fetches public listing metadata from Unity: title, category, price, sale/discount, rating, thumbnail, and asset link. It updates matching entries by `assetId`, adds newly listed assets, preserves custom descriptions/art and any unmatched entries, and writes the file atomically. It does not delete assets that disappear from the publisher listing.

## Customize an asset

Add or edit an object in the `products` array in `assets.json`. The updater fills in listing fields; `description` and `art` are yours to customize:

```json
{
  "assetId": "123456",
  "storeTitle": "My Unity Asset - A short descriptor",
  "title": "My Unity Asset",
  "subtitle": "A short descriptor",
  "category": "Tools",
  "description": "One or two lines about what it does.",
  "price": "$12.00",
  "originalPrice": "",
  "discount": 0,
  "rating": "",
  "ratingCount": 0,
  "badge": "",
  "art": "sky",
  "image": "",
  "url": "https://assetstore.unity.com/packages/..."
}
```

The category filters are generated from the catalog. The `art` value selects a built-in cover treatment: `sky`, `clouds`, `toon`, or `audio`. When Unity reports a sale, `discount` is the percent off, `originalPrice` is the regular price, and `price` is the current price. The updater obtains thumbnails from Unity's CDN; existing descriptions and art choices remain unchanged.

Leave an asset's `subtitle` empty to hide it. The publisher, support email, YouTube, and Discord links are configured at the top of `assets.json`.

## Run locally

Because the page loads `assets.json`, serve the folder over HTTP rather than opening `index.html` directly. For example, with Python installed:

```powershell
python -m http.server 8000
```

Then open <http://localhost:8000>. The folder can also be deployed to any static web host.

## Run the updater tests

```powershell
python -m unittest discover -s tests
```
