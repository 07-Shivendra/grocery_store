import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from main import app


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.basket = json.loads(Path(__file__).with_name("basket.json").read_text())
        self.a, self.b = self.basket["stores"]

    def compare(self):
        response = self.client.post("/compare", json=self.basket)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_single_store_beats_cheaper_split_after_fees(self):
        result = self.compare()
        self.assertEqual(result["best"]["total"], 27500)
        self.assertEqual([order["total"] for order in result["single_store"]], [27500, 28700])

    def test_split_charges_each_store_once(self):
        self.a["delivery_fee"] = self.b["delivery_fee"] = 100
        best = self.compare()["best"]
        self.assertEqual(best["subtotal"], 24700)
        self.assertEqual(best["total"], 24900)
        self.assertEqual(len(best["delivery_fees"]), 2)

    def test_store_at_wrong_address_is_excluded(self):
        self.b["location"] = "elsewhere"
        self.assertEqual(self.compare()["best"]["total"], 28700)

    def test_short_stock_does_not_return_a_partial_total(self):
        self.basket["items"]["eggs-6"] = 4
        result = self.compare()
        self.assertEqual(result["missing"], ["eggs-6"])
        self.assertIsNone(result["best"])

    def test_distinct_pack_sizes(self):
        self.basket["items"]["eggs-12"] = 1
        self.assertEqual(self.compare()["missing"], ["eggs-12"])

    def test_discount_exceeding_price_is_invalid(self):
        self.b["offers"]["eggs-6"]["discount"] = 9000
        self.assertEqual(self.client.post("/compare", json=self.basket).status_code, 422)

    def test_four_store_split_and_quantity(self):
        for i in range(2):
            self.basket["stores"].append({"location": "demo-address", "name": f"extra{i}",
                "delivery_fee": 20, "offers": {f"sku{i}": {"price": 200, "stock": 2}}})
            self.basket["items"][f"sku{i}"] = 2
        self.assertEqual(self.compare()["best"]["total"], 28340)
