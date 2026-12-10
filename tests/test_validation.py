"""Small data-quality regression tests; no Broker or writes to production data."""
import unittest

import pandas as pd

from src.common import read_json
from src.config import DATA
from src.validator import split_valid


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame(read_json(DATA / "raw_data.json")).head(5)

    def test_real_sample(self):
        valid, invalid, _ = split_valid(self.frame)
        self.assertEqual((len(valid), len(invalid)), (5, 0))

    def test_bool_and_numeric_string_are_rejected(self):
        frame = self.frame.copy()
        frame["magnitude"] = frame["magnitude"].astype(object)
        frame.loc[0, "magnitude"] = True
        frame.loc[1, "magnitude"] = "5.0"
        _, invalid, _ = split_valid(frame)
        self.assertEqual(set(invalid.index), {0, 1})

    def test_impossible_and_outside_dates(self):
        frame = self.frame.copy()
        frame.loc[0, "time_utc"] = "2025-01-99T00:00:00.000Z"
        frame.loc[1, "time_utc"] = "2025-02-01T00:00:00.000Z"
        _, invalid, _ = split_valid(frame)
        self.assertEqual(set(invalid.index), {0, 1})

    def test_optional_place_can_be_missing(self):
        frame = self.frame.copy()
        frame.loc[0, "place"] = None
        _, invalid, _ = split_valid(frame)
        self.assertTrue(invalid.empty)

    def test_required_column_cannot_be_missing(self):
        with self.assertRaises(ValueError):
            split_valid(self.frame.drop(columns="latitude"))

    def test_nonfinite_values_rejected(self):
        frame = self.frame.copy()
        frame.loc[0, "depth_km"] = float("inf")
        frame.loc[1, "longitude"] = float("nan")
        _, invalid, _ = split_valid(frame)
        self.assertEqual(set(invalid.index), {0, 1})


if __name__ == "__main__":
    unittest.main()
