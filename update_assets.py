import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
CATALOG_PATH = ROOT / "assets.json"
TOKEN_URL = (
    "https://assetstore.unity.com/api/coveo/search-token"
    "?searchHub=Assetstore_Search&anonymous=true&v=2"
)
SEARCH_URL = (
    "https://unitytechnologiesproductionmkahteav.org.coveo.com/rest/search/v2"
    "?organizationId=unitytechnologiesproductionmkahteav"
)
PAGE_SIZE = 96
FIELDS = [
    "author",
    "language",
    "urihash",
    "objecttype",
    "collection",
    "source",
    "permanentid",
    "ec_sale",
    "ec_name",
    "ec_thumbnails",
    "ec_price",
    "ec_price_filter",
    "ec_rating",
    "ec_rating_count",
    "ec_category",
    "publisher_name",
    "publisher_id",
    "ec_product_id",
    "ec_tags",
    "ec_is_new_release",
    "min_unity_version",
    "ec_flash_teaser_starts_at",
    "ec_flash_promo_starts_at",
]


def request_json(url, data=None, headers=None):
    request_headers = {"User-Agent": "NorexStudiosAssetCatalog/1.0"}
    if headers:
        request_headers.update(headers)
    request = Request(url, data=data, headers=request_headers)
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Unity Asset Store returned HTTP {error.code} for {url}: {detail}"
        ) from error
    except URLError as error:
        raise RuntimeError(f"Could not reach the Unity Asset Store: {error.reason}") from error
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Unity returned invalid JSON from {url}") from error


def parse_publisher_id(publisher_url):
    match = re.search(r"/publishers/(\d+)(?:/|$)", urlparse(publisher_url).path)
    if not match:
        raise ValueError(
            "publisherUrl in assets.json must link to a Unity publisher profile."
        )
    return match.group(1)


def fetch_publisher_assets(publisher_id):
    token_response = request_json(TOKEN_URL)
    token = token_response.get("token")
    if not token:
        raise RuntimeError("Unity did not provide an anonymous Asset Store search token.")

    assets = []
    first_result = 0
    total_count = None
    while total_count is None or first_result < total_count:
        payload = {
            "locale": "en-US",
            "debug": False,
            "tab": "default",
            "referrer": "default",
            "aq": f'@publisher_id == "{publisher_id}"',
            "context": {
                "popularity": True,
                "rating": False,
                "website": "assetstore",
                "language": "en-US",
                "engineUniqueId": "Assetstore_Listing_PublisherAssets-Profile",
                "userGroups": ["assetStoreUsers"],
                "surface": "publisherProfile",
            },
            "fieldsToInclude": FIELDS,
            "dictionaryFieldContext": {
                "ec_price": "USD",
                "ec_price_filter": "USD",
            },
            "searchHub": "Assetstore_Listing",
            "sortCriteria": "relevancy",
            "numberOfResults": PAGE_SIZE,
            "firstResult": first_result,
        }
        response = request_json(
            SEARCH_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Referer": "https://assetstore.unity.com/",
            },
        )
        results = response.get("results")
        if not isinstance(results, list):
            raise RuntimeError("Unity's listing response did not contain an asset list.")
        total_count = int(response.get("totalCount", len(results)))
        assets.extend(results)
        if not results:
            break
        first_result += len(results)

    return assets


def parse_json_field(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [value]
    return []


def parse_datetime(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def active_sale(raw, now=None):
    now = now or datetime.now(timezone.utc)
    for sale in parse_json_field(raw.get("ec_sale")):
        dates = sale.get("dates") or {}
        starts = parse_datetime(dates.get("starts"))
        ends = parse_datetime(dates.get("ends"))
        if starts and now < starts:
            continue
        if ends and now >= ends:
            continue

        prices = sale.get("prices") or {}
        sale_price = prices.get("USD")
        if sale_price is None:
            continue
        try:
            sale_price = float(sale_price)
        except (TypeError, ValueError):
            continue
        if sale_price < 0:
            continue
        return sale, sale_price
    return None, None


def format_price(value):
    if value is None:
        return ""
    amount = float(value)
    if amount == 0:
        return "Free"
    return f"${amount:,.2f}"


def category_name(raw):
    categories = raw.get("ec_category") or []
    if isinstance(categories, str):
        categories = [categories]
    if not categories:
        return "Tools"
    category = str(categories[0]).split(">", 1)[0].strip().lower()
    known = {"tools": "Tools", "vfx": "VFX", "audio": "Audio"}
    return known.get(category, category.title())


def split_store_title(store_title):
    parts = re.split(r"\s+-\s+", store_title, maxsplit=1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return store_title.strip(), ""


def metadata_from_result(result, now=None):
    raw = result.get("raw") or {}
    product_ids = raw.get("ec_product_id") or []
    if isinstance(product_ids, str):
        product_ids = [product_ids]
    if not product_ids:
        return None

    asset_id = str(product_ids[0])
    store_title = str(raw.get("ec_name") or result.get("title") or "").strip()
    if not store_title:
        return None
    title, subtitle = split_store_title(store_title)

    regular_price = raw.get("ec_price")
    sale, sale_price = active_sale(raw, now)
    if sale is not None:
        price = sale_price
        original_price = regular_price
        discount_data = sale.get("discount") or {}
        discount = 0
        if discount_data.get("type") == "percentage":
            try:
                discount_value = float(discount_data.get("value", 0))
                discount = round(discount_value * 100 if discount_value <= 1 else discount_value)
            except (TypeError, ValueError):
                discount = 0
        if not discount and regular_price:
            discount = round((1 - sale_price / float(regular_price)) * 100)
    else:
        price = regular_price
        original_price = None
        discount = 0

    is_new_release = bool(raw.get("ec_is_new_release")) or (
        sale is not None and sale.get("type") == "new_release_discount"
    )
    rating = raw.get("ec_rating")
    rating_count = int(raw.get("ec_rating_count") or 0)
    thumbnails = raw.get("ec_thumbnails")
    if isinstance(thumbnails, list):
        thumbnails = thumbnails[0] if thumbnails else ""

    return {
        "assetId": asset_id,
        "storeTitle": store_title,
        "title": title,
        "subtitle": subtitle,
        "category": category_name(raw),
        "price": format_price(price),
        "originalPrice": format_price(original_price) if original_price is not None else "",
        "discount": min(100, max(0, discount)),
        "rating": f"{float(rating):g}" if rating else "",
        "ratingCount": rating_count,
        "isNewRelease": is_new_release,
        "image": str(thumbnails or ""),
        "url": f"https://assetstore.unity.com/packages/package/{asset_id}",
        "art": "audio" if category_name(raw) == "Audio" else (
            "toon" if category_name(raw) == "VFX" else "sky"
        ),
    }


def asset_id_for(product):
    if product.get("assetId"):
        return str(product["assetId"])
    match = re.search(r"/packages/(?:package/)?(\d+)(?:/|$)", product.get("url", ""))
    return match.group(1) if match else None


def merge_product(existing, metadata):
    if existing is None:
        return {
            "assetId": metadata["assetId"],
            "storeTitle": metadata["storeTitle"],
            "title": metadata["title"],
            "subtitle": metadata["subtitle"],
            "category": metadata["category"],
            "description": f"Available on the Unity Asset Store.",
            "price": metadata["price"],
            "originalPrice": metadata["originalPrice"],
            "discount": metadata["discount"],
            "rating": metadata["rating"],
            "ratingCount": metadata["ratingCount"],
            "badge": "New release" if metadata["isNewRelease"] else "",
            "art": metadata["art"],
            "image": metadata["image"],
            "url": metadata["url"],
        }

    old_store_title = existing.get("storeTitle")
    if old_store_title:
        old_title, old_subtitle = split_store_title(old_store_title)
        if existing.get("title") == old_title:
            existing["title"] = metadata["title"]
        if existing.get("subtitle") == old_subtitle:
            existing["subtitle"] = metadata["subtitle"]
    elif not existing.get("title"):
        existing["title"] = metadata["title"]

    for key in (
        "assetId",
        "storeTitle",
        "category",
        "price",
        "originalPrice",
        "discount",
        "rating",
        "ratingCount",
        "url",
    ):
        existing[key] = metadata[key]
    if metadata["image"]:
        existing["image"] = metadata["image"]

    if existing.get("badge") in ("", "Free", "New release"):
        if metadata["isNewRelease"]:
            existing["badge"] = "New release"
        elif metadata["price"] == "Free":
            existing["badge"] = "Free"
        else:
            existing["badge"] = ""
    return existing


def synchronize_catalog(catalog, search_results, now=None):
    products = catalog.get("products")
    if not isinstance(products, list):
        raise ValueError("assets.json must contain a products array.")

    by_id = {}
    for product in products:
        asset_id = asset_id_for(product)
        if asset_id:
            by_id[asset_id] = product

    added = 0
    updated = 0
    found_ids = set()
    for result in search_results:
        metadata = metadata_from_result(result, now)
        if metadata is None:
            continue
        asset_id = metadata["assetId"]
        if asset_id in found_ids:
            continue
        found_ids.add(asset_id)
        existing = by_id.get(asset_id)
        merged = merge_product(existing, metadata)
        if existing is None:
            products.append(merged)
            by_id[asset_id] = merged
            added += 1
        else:
            updated += 1

    return added, updated


def save_catalog(catalog):
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        newline="\n",
        dir=CATALOG_PATH.parent,
        prefix="assets.",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary_path = Path(temporary.name)
        json.dump(catalog, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
    temporary_path.replace(CATALOG_PATH)


def main():
    parser = argparse.ArgumentParser(
        description="Refresh the Unity Asset Store metadata in assets.json."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the sync result without writing assets.json.",
    )
    args = parser.parse_args()

    with CATALOG_PATH.open(encoding="utf-8") as catalog_file:
        catalog = json.load(catalog_file)
    publisher_id = parse_publisher_id(catalog.get("publisherUrl", ""))
    results = fetch_publisher_assets(publisher_id)
    added, updated = synchronize_catalog(catalog, results)

    print(
        f"Found {len(results)} publisher assets: "
        f"{added} added, {updated} refreshed."
    )
    if args.dry_run:
        print("Dry run: assets.json was not changed.")
    else:
        save_catalog(catalog)
        print(f"Updated {CATALOG_PATH.name}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Asset catalog update failed: {error}", file=sys.stderr)
        sys.exit(1)
