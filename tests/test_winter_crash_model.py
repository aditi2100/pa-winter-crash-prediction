import unittest

import pandas as pd

from src.winter_crash_model import is_winter_month, prepare_data, severe_outcome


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


if __name__ == "__main__":
    unittest.main()
