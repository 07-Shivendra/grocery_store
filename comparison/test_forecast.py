import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from demo_forecast import sample
from main import ForecastRequest, app
from record_quotes import record


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.data = sample()

    def result(self):
        response = self.client.post("/forecast", json=self.data)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_walk_forward_and_discount(self):
        self.data["history"].reverse()
        result = self.result()
        self.assertEqual(result["forecast_date"], "2026-12-24")
        milk = result["estimates"][0]
        self.assertEqual(milk["estimate"], 6000)
        self.assertEqual(milk["validation_mae"], {"dma20": 200, "last_price": 400})
        rice = result["estimates"][4]
        self.assertEqual(rice["estimate"], 10500)
        self.assertEqual(rice["method"], "last_price")
        self.assertEqual(rice["rsi14"], 50)
        self.assertEqual(result["projected"]["total"], 27500)

    def test_optimizer_reprices_split_order(self):
        for store in self.data["basket"]["stores"]:
            store["delivery_fee"] = 100
        result = self.result()
        self.assertEqual(result["today"]["total"], 24900)
        self.assertEqual(result["projected"]["total"], 24700)

    def test_trending_series_prefers_last_price(self):
        for i, day in enumerate(self.data["history"]):
            day["stores"][0]["offers"]["milk-toned-1L"]["price"] = 3600 + 100*i
        milk = self.result()["estimates"][0]
        self.assertEqual(milk["rsi14"], 100)
        self.assertEqual(milk["method"], "last_price")
        self.assertEqual(milk["validation_mae"]["last_price"], 100)

    def test_missing_day(self):
        del self.data["history"][-2]
        result = self.result()
        self.assertIsNone(result["projected"])
        self.assertEqual(result["insufficient_history"][0]["days"], 2)

    def test_no_substitution_across_location_pack_or_stock(self):
        a, b = self.data["history"][-1]["stores"]
        a["location"] = "other"
        b["offers"]["eggs-12"] = b["offers"].pop("eggs-6")
        b["offers"]["milk-toned-1L"]["stock"] = 0
        result = self.result()
        self.assertEqual(len(result["insufficient_history"]), 5)
        self.assertIsNone(result["projected"])

    def test_duplicate_and_future_dates_rejected(self):
        for day in [self.data["history"][1]["day"], "2026-12-24"]:
            self.data["history"][0]["day"] = day
            self.assertEqual(self.client.post("/forecast", json=self.data).status_code, 422)

    def test_record_round_trip_and_duplicate_protection(self):
        request = ForecastRequest.model_validate(self.data)
        with TemporaryDirectory() as folder:
            path = Path(folder)
            for snapshot in request.history:
                basket = request.basket.model_copy(update={"stores": snapshot.stores})
                record(path, snapshot.day, basket)
            saved = record(path, request.as_of, request.basket)
            with self.assertRaises(FileExistsError):
                record(path, request.as_of, request.basket)
            self.data = saved.model_dump(mode="json")
            self.assertEqual(self.result()["estimates"][0]["estimate"], 6000)
