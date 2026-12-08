import tempfile
import unittest
from pathlib import Path

import polars as pl

from convert_json_to_csv import (
    convert_json_to_csv,
    validate_delimiter,
)


class ConvertJsonToCsvTests(unittest.TestCase):
    def test_rejects_empty_delimiter(self) -> None:
        with self.assertRaisesRegex(ValueError, "exactly one character"):
            convert_json_to_csv(
                Path("input.json"),
                Path("output.csv"),
                delimiter="",
            )

    def test_rejects_multiple_character_delimiter(self) -> None:
        with self.assertRaisesRegex(ValueError, "exactly one character"):
            convert_json_to_csv(
                Path("input.json"),
                Path("output.csv"),
                delimiter="::",
            )

    def test_accepts_single_character_delimiter(self) -> None:
        self.assertEqual(validate_delimiter(","), ",")

    def convert_fixture(
        self, fixture_name: str, array_strategy: str = "explode"
    ) -> pl.DataFrame:
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "output.csv"
            input_path = Path(__file__).parent / "test_files" / fixture_name

            convert_json_to_csv(
                input_path, output_path, array_strategy=array_strategy
            )
            return pl.read_csv(output_path, separator=";")

    def test_flattens_object_nested_three_levels_deep(self) -> None:
        result = self.convert_fixture("nested_three_levels.json")

        self.assertEqual(result.columns, ["account_profile_details_name"])
        self.assertEqual(result["account_profile_details_name"].to_list(), ["Ada"])

    def test_flattens_array_of_objects_into_rows_and_columns(self) -> None:
        result = self.convert_fixture("array_of_objects.json")

        self.assertEqual(result.columns, ["order_items_sku"])
        self.assertEqual(result["order_items_sku"].to_list(), ["A1", "B2"])

    def test_explodes_two_independent_arrays_into_all_combinations(self) -> None:
        result = self.convert_fixture("two_independent_arrays.json")

        self.assertEqual(
            set(zip(result["colors"].to_list(), result["sizes"].to_list())),
            {("red", "S"), ("red", "M"), ("blue", "S"), ("blue", "M")},
        )

    def test_joins_array_items_with_commas(self) -> None:
        result = self.convert_fixture(
            "two_independent_arrays.json", array_strategy="stringify"
        )

        self.assertEqual(result.height, 1)
        self.assertEqual(result["colors"].to_list(), ["red,blue"])
        self.assertEqual(result["sizes"].to_list(), ["S,M"])

    def test_stringifies_array_of_objects_as_json(self) -> None:
        result = self.convert_fixture(
            "array_of_objects.json", array_strategy="stringify"
        )

        self.assertEqual(
            result["order_items"].to_list(),
            ['[{"sku": "A1"}, {"sku": "B2"}]'],
        )

    def test_renames_flattened_column_when_name_collides(self) -> None:
        result = self.convert_fixture("flattened_name_collision.json")

        self.assertEqual(set(result.columns), {"user_name", "user_name_1"})
        self.assertEqual(result["user_name"].to_list(), ["existing"])
        self.assertEqual(result["user_name_1"].to_list(), ["Ada"])


if __name__ == "__main__":
    unittest.main()
