# Norex Studios asset showcase

This is a small, dependency-free static site. The product list and editable site copy live in [`assets.json`](./assets.json); the page layout and styling are separate.

## Add or update an asset

Add an object to the `products` array in `assets.json`:

```json
{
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
  "url": "https://assetstore.unity.com/packages/..."
}
```

Supported categories are `Tools`, `VFX`, and `Audio`. The `art` value selects a built-in cover treatment: `sky`, `clouds`, `toon`, or `audio`. Set `discount` to a percentage from 1 to 100 and `originalPrice` to show a sale indicator and crossed-out regular price; use `discount: 0` when the asset is not on sale. `price` should be the current sale price when a discount is active. Prices, ratings, and badges are plain text, so they can be kept current without changing the page code.

## Run locally

Because the page loads `assets.json`, serve the folder over HTTP rather than opening `index.html` directly. For example, with Python installed:

```powershell
python -m http.server 8000
```

Then open <http://localhost:8000>. The folder can also be deployed to any static web host.
