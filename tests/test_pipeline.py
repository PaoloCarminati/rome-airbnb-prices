"""Small tests on invented data: no download is needed. Run with: python -m unittest"""
import csv
import tempfile
import unittest
from pathlib import Path

import duckdb
import pandas as pd

from pipeline import model
from pipeline.prepare import prepare
from pipeline.quality import ContractError, check_contract, enforce
from pipeline.settings import load_yaml

CONFIG, CONTRACT = load_yaml("config.yaml"), load_yaml("data_contract.yaml")
LISTING = {
    "host_name": "Invented Person", "price": "$1,000.00", "price_quote_raw": '{"quote": {"currency": "EUR"}}',
    "price_quote_checkin_date": "2026-09-25", "price_quote_checkout_date": "2026-09-27",
    "room_type": "Entire home/apt", "neighbourhood_cleansed": "I Centro Storico", "accommodates": "4",
    "bedrooms": "2", "beds": "2", "bathrooms_text": "1.5 shared baths", "latitude": "41.9009", "longitude": "12.4833",
    "review_scores_rating": "4.8", "number_of_reviews": "10", "amenities": '["Pool table", "Elevator"]',
}


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.con = duckdb.connect()

    def tearDown(self):
        self.con.close()

    def load(self, *changes):
        """Prepare one invented listing for each set of changes."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "listings.csv"
            with open(path, "w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, LISTING)
                writer.writeheader()
                writer.writerows(LISTING | change for change in changes)
            prepare(self.con, CONFIG, path)
        return self.con.execute("SELECT * FROM listings").df()

    def test_values_are_read_correctly(self):
        row = self.load({}).iloc[0]
        self.assertEqual((row["price"], row["nights"], row["bathrooms"]), (1000, 2, 1.5))
        self.assertEqual((row["km_trevi"], round(row["km_vatican"], 1)), (0, 2.2))
        self.assertTrue(row["weekend"] and row["shared_bathroom"] and row["elevator"])
        self.assertFalse(row["pool"], "a pool table is not a pool")

    def test_only_comparable_quotes_are_kept(self):
        rows = self.load(
            {}, {"price": ""}, {"price_quote_checkin_date": "2027-01-10", "price_quote_checkout_date": "2027-01-12"},
            {"price_quote_checkout_date": "2026-10-26"}, {"price": "$1,000.01"}, {"room_type": "Shared room"})
        self.assertEqual(len(rows), 1)

    def test_clean_table_respects_the_contract(self):
        self.load({})
        enforce(check_contract(self.con, CONTRACT))

    def test_host_information_stops_the_pipeline(self):
        self.load({})
        self.con.execute("ALTER TABLE listings ADD COLUMN host_name VARCHAR")
        with self.assertRaisesRegex(ContractError, "no personal or identifying columns: 1"):
            enforce(check_contract(self.con, CONTRACT))

    def test_no_area_is_in_both_training_and_test(self):
        data = pd.DataFrame({"x": range(100)})
        groups = pd.Series([number // 4 for number in range(100)])
        learn, test = model.split(data, data["x"], groups, CONFIG)
        self.assertFalse(set(groups[learn]) & set(groups[test]))
        self.assertEqual(len(learn) + len(test), 100)

    def test_errors_are_measured_correctly(self):
        result = model.measure(pd.Series([100.0, 200.0]), pd.Series([110.0, 100.0]))
        self.assertEqual(result, {"average_error_eur": 55.0, "median_error_pct": 30.0, "within_20_pct": 50.0})


if __name__ == "__main__":
    unittest.main()
