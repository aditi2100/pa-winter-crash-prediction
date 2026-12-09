import csv
import json
import math
import tempfile
import unittest
from pathlib import Path

import joblib
import pandas as pd

from src.winter_crash_model import (
    is_winter_month,
    prepare_data,
    run,
    severe_outcome,
)


class WinterCrashFeatureTests(unittest.TestCase):
    def test_winter_month_window(self):
        self.assertTrue(all(is_winter_month(month) for month in (11, 12, 1, 2, 3)))
        self.assertFalse(any(is_winter_month(month) for month in (0, 4, 6, 10, 13, "x")))

    def test_severity_codes(self):
        self.assertEqual(severe_outcome("1"), 1)
        self.assertEqual(severe_outcome("02"), 1)
        self.assertEqual(severe_outcome("0"), 0)
        self.assertEqual(severe_outcome("3"), 0)
        self.assertIsNone(severe_outcome("5"))
        self.assertIsNone(severe_outcome("8"))
        self.assertIsNone(severe_outcome("not reported"))

    def test_prepare_data_keeps_only_winter_and_excludes_severity(self):
        frame = pd.DataFrame(
            {
                "crash_year": [2022, 2022, 2023, 2023, 2018],
                "crash_month": [1, 7, 12, 4, 1],
                "county": ["A", "B", "A", "B", "A"],
                "weather_condition": ["Snow", "Clear", "Rain", "Clear", "Snow"],
                "max_severity_level": ["1", "0", "3", "2", "1"],
            }
        )
        features, target = prepare_data(frame)
        self.assertEqual(len(features), 2)
        self.assertEqual(target.tolist(), [1, 0])
        self.assertNotIn("max_severity_level", features.columns)
        self.assertIn("county", features.columns)

    def test_run_exports_a_browser_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw_dir = root / "raw"
            raw_dir.mkdir()
            source = raw_dir / "crashes.csv"
            with source.open("w", newline="") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "crash_year",
                        "crash_month",
                        "crash_time",
                        "weather_condition",
                        "max_severity_level",
                    ],
                )
                writer.writeheader()
                for year in (2022, 2023, 2024):
                    for row in range(60):
                        writer.writerow(
                            {
                                "crash_year": year,
                                "crash_month": (11, 12, 1, 2, 3)[row % 5],
                                "crash_time": f"{row % 24:02d}:00",
                                "weather_condition": None if row % 9 == 0 else ("Snow" if row % 3 == 0 else "Clear"),
                                "max_severity_level": "2" if row % 6 == 0 else "0",
                            }
                        )
            output = root / "outputs"
            results = run(raw_dir, output)
            model = json.loads((output / "model.json").read_text())
            self.assertEqual(results["test_year"], 2024)
            self.assertEqual(model["test_year"], 2024)
            self.assertIn("weather_condition", model["categorical"])
            features, _ = prepare_data(pd.read_csv(source))
            example = features.loc[features["year"] == 2024].drop(columns="year").iloc[[0]]
            score = model["intercept"]
            for name, specification in model["numeric"].items():
                value = example.iloc[0][name]
                if pd.isna(value):
                    value = specification["median"]
                score += specification["coefficient"] * (
                    (value - specification["mean"]) / specification["scale"]
                )
            for name, specification in model["categorical"].items():
                value = example.iloc[0][name]
                category = specification["default"] if pd.isna(value) else str(value)
                score += specification["coefficients"].get(category, 0)
            expected_probability = 1 / (1 + math.exp(-score))
            fitted = joblib.load(output / "model.joblib")
            actual_probability = fitted.predict_proba(example)[0, 1]
            self.assertAlmostEqual(expected_probability, actual_probability, places=10)


if __name__ == "__main__":
    unittest.main()
