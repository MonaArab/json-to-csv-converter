# JSON to CSV Converter

`convert_json_to_csv` converts JSON or NDJSON data to a flat CSV file using Polars.
It handles nested objects, arrays of objects, independent arrays, and column-name
collisions, making it useful for turning semi-structured JSON exports into tabular data.

## Features

- Reads standard JSON and newline-delimited JSON (NDJSON).
- Flattens nested objects into underscore-separated column names.
- Handles nested arrays in two ways:
  - `explode` creates one row per array element.
  - `stringify` keeps array values in a single row.
- Resolves column-name collisions by adding a numeric suffix.
- Supports custom CSV delimiters.

## Installation

This project requires Python 3.10 or newer.

Install the published package from [PyPI](https://pypi.org/project/json-to-csv-converter/1.0.0/):

```bash
python -m pip install json-to-csv-converter
```

Alternatively, clone or download the project source, then create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
```

For development and test execution, install the test dependency with:

```bash
python -m pip install -e .
```

## Command-Line Usage

```bash
python convert_json_to_csv.py INPUT_JSON OUTPUT_CSV [options]
```

### Arguments

| Argument | Description |
| --- | --- |
| `INPUT_JSON` | Path to the input JSON or NDJSON file. |
| `OUTPUT_CSV` | Path where the CSV file will be written. |

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `--array-strategy` | `explode`, `stringify` | `explode` | Controls how arrays are represented. |
| `--delimiter` | One-character string | `;` | Separator used in the output CSV file. |

### Examples

Convert a JSON file using the defaults:

```bash
python convert_json_to_csv.py order.json output.csv
```

Stringify arrays and use a comma as the CSV delimiter:

```bash
python convert_json_to_csv.py order.json output.csv \
  --array-strategy stringify \
  --delimiter ","
```

Show command help:

```bash
python convert_json_to_csv.py --help
```

## Python API

The conversion function can also be imported and called from Python:

```python
from pathlib import Path

from convert_json_to_csv import convert_json_to_csv

convert_json_to_csv(
    input_path=Path("order.json"),
    output_path=Path("output.csv"),
    delimiter=";",
    array_strategy="explode",
)
```

The `array_strategy` parameter accepts `"explode"` or `"stringify"`. Any other value raises `ValueError`.

## Flattening Behavior

Nested objects are converted to underscore-separated columns:

```json
{
  "account": {
    "profile": {
      "name": "Ada"
    }
  }
}
```

produces:

```csv
account_profile_name
Ada
```

### Exploding Arrays

With `array_strategy="explode"`, array elements become separate rows.

```json
[
  {
    "colors": ["red", "blue"],
    "sizes": ["S", "M"]
  }
]
```

Two independent arrays produce their Cartesian-product combinations:

```csv
colors;sizes
red;S
red;M
blue;S
blue;M
```

Array and object combinations are also flattened. For example, an `items` array of objects can produce a column such as `order_items_sku`.

### Stringifying Arrays

With `array_strategy="stringify"`, each array remains in one row:

- Arrays of primitive values are joined with commas, such as `red,blue`.
- Arrays of objects or nested arrays are serialized as JSON strings.

Example:

```csv
colors;sizes
"red,blue";"S,M"
```

Complex array values are serialized by Polars and `json.dumps` with Unicode preserved.

## Column Name Collisions

When a flattened name is already present in the DataFrame, the converter adds a numeric suffix:

```json
{
  "user": {
    "name": "Ada"
  },
  "user_name": "existing"
}
```

The result uses `user_name` for the existing field and `user_name_1` for the flattened field.

## Error Handling

- A missing input path produces an argparse error in command-line usage.
- A delimiter that does not contain exactly one character produces an argparse error.
- Invalid JSON or NDJSON raises `ValueError` with both parser errors.
- Unknown array strategies raise `ValueError`.
- Existing output files are overwritten by `DataFrame.write_csv`.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
