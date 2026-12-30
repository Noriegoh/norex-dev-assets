import json
import unittest
from datetime import datetime, timezone

from update_assets import metadata_from_result, synchronize_catalog


class AssetSyncTests(unittest.TestCase):
    def test_reads_active_sale_metadata(self):
        result = {
            "raw": {
                "ec_product_id": ["235544"],
                "ec_name": "Toonify - 20+ Post Processing Effects",
                "ec_category": ["vfx", " vfx > shaders"],
                "ec_price": 36.0,
                "ec_sale": json.dumps(
                    [
                        {
                            "dates": {
                                "starts": "2026-12-29T12:26:00Z",
                                "ends": "2027-01-12T12:26:00Z",
                            },
                            "prices": {"USD": 18},
                            "discount": {"type": "percentage", "value": "0.50"},
                            "type": "new_release_discount",
                        }
                    ]
                ),
                "ec_rating": 0,
                "ec_rating_count": 0,
                "ec_thumbnails": "https://assets.example/image.jpg",
            }
        }

        metadata = metadata_from_result(
            result, datetime(2026, 12, 30, tzinfo=timezone.utc)
        )

        self.assertEqual(metadata["price"], "$18.00")
        self.assertEqual(metadata["originalPrice"], "$36.00")
        self.assertEqual(metadata["discount"], 50)
        self.assertEqual(metadata["category"], "VFX")
        self.assertTrue(metadata["isNewRelease"])

    def test_sync_updates_store_fields_but_preserves_custom_copy(self):
        catalog = {
            "products": [
                {
                    "assetId": "235544",
                    "storeTitle": "Toonify - Old Unity listing title",
                    "title": "Toonify",
                    "subtitle": "Custom subtitle",
                    "description": "Custom description",
                    "art": "custom-art",
                    "badge": "New release",
                },
                {"assetId": "999999", "title": "Keep manual listing"},
            ]
        }
        result = {
            "raw": {
                "ec_product_id": ["235544"],
                "ec_name": "Toonify - Updated Unity listing title",
                "ec_category": ["vfx"],
                "ec_price": 36,
                "ec_rating": 5,
                "ec_rating_count": 2,
                "ec_thumbnails": "https://assets.example/image.jpg",
            }
        }

        added, updated = synchronize_catalog(catalog, [result])

        self.assertEqual((added, updated), (0, 1))
        product = catalog["products"][0]
        self.assertEqual(product["storeTitle"], "Toonify - Updated Unity listing title")
        self.assertEqual(product["description"], "Custom description")
        self.assertEqual(product["subtitle"], "Custom subtitle")
        self.assertEqual(product["art"], "custom-art")
        self.assertEqual(product["price"], "$36.00")
        self.assertEqual(product["discount"], 0)
        self.assertEqual(len(catalog["products"]), 2)

    def test_new_assets_are_added_once(self):
        catalog = {"products": []}
        result = {
            "raw": {
                "ec_product_id": ["123"],
                "ec_name": "New Tool - A useful thing",
                "ec_category": ["tools"],
                "ec_price": 4.5,
                "ec_rating": 0,
                "ec_rating_count": 0,
            }
        }

        added, updated = synchronize_catalog(catalog, [result, result])

        self.assertEqual((added, updated), (1, 0))
        self.assertEqual(catalog["products"][0]["title"], "New Tool")
        self.assertEqual(catalog["products"][0]["price"], "$4.50")


if __name__ == "__main__":
    unittest.main()
