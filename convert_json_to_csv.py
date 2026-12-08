import argparse
import json
from pathlib import Path
from typing import Literal

import polars as pl


ArrayStrategy = Literal["explode", "stringify"]


def validate_delimiter(delimiter: str) -> str:
    if len(delimiter) != 1:
        raise argparse.ArgumentTypeError(
            "Delimiter must contain exactly one character"
        )
    return delimiter


def flatten(
    df: pl.DataFrame, array_strategy: ArrayStrategy = "explode"
) -> pl.DataFrame:
    if array_strategy not in ("explode", "stringify"):
        raise ValueError(f"Unknown array strategy: {array_strategy}")

    while True:
        for name, dtype in df.schema.items():
            reserved_names = set(df.columns)
            if isinstance(dtype, pl.Struct):
                fields = []
                for field in dtype.fields:
                    base_column_name = f"{name}_{field.name}"
                    column_name = base_column_name
                    suffix = 1
                    while column_name in reserved_names:
                        column_name = f"{base_column_name}_{suffix}"
                        suffix += 1
                    fields.append(
                        pl.col(name).struct.field(field.name).alias(column_name)
                    )
                df = df.with_columns(fields).drop(name)
                break

            if isinstance(dtype, (pl.List, pl.Array)):
                if array_strategy == "stringify":
                    if isinstance(dtype.inner, (pl.Struct, pl.List, pl.Array)):
                        df = df.with_columns(
                            pl.col(name).map_elements(
                                lambda values: json.dumps(
                                    values.to_list(), ensure_ascii=False
                                ),
                                return_dtype=pl.String,
                            )
                        )
                    else:
                        df = df.with_columns(
                            pl.col(name).cast(pl.List(pl.String)).list.join(",")
                        )
                else:
                    df = df.explode(name)

                break
        else:
            return df


def read_json_auto(path: str | Path) -> pl.DataFrame:
    try:
        return pl.read_ndjson(path)
    except pl.exceptions.PolarsError as ndjson_error:
        try:
            return pl.read_json(path)
        except pl.exceptions.PolarsError as json_error:
            raise ValueError(
                f"Cannot parse '{path}' as NDJSON or JSON.\n"
                f"NDJSON error: {ndjson_error}\n"
                f"JSON error: {json_error}"
            ) from json_error


def convert_json_to_csv(
    input_path: Path,
    output_path: Path,
    delimiter: str = ";",
    array_strategy: ArrayStrategy = "explode",
) -> None:
    if len(delimiter) != 1:
        raise ValueError("Delimiter must contain exactly one character")
    df = read_json_auto(input_path)
    df = flatten(df, array_strategy)
    df.write_csv(output_path, separator=delimiter)


def main() -> None:
    parser = argparse.ArgumentParser(
       description="Convert a JSON file to CSV using Polars."
    )
    parser.add_argument("input_json", type=Path, help="Path to the input JSON file")
    parser.add_argument("output_csv", type=Path, help="Path to the output CSV file")
    parser.add_argument(
        "--array-strategy",
        choices=("explode", "stringify"),
        default="explode",
        help="How to handle arrays: explode them into rows or stringify them",
    )
    parser.add_argument(
        "--delimiter",
        type=validate_delimiter,
        default=";",
        help="Delimiter to use when creating output CSV file. Default is ';'.",
    )
    args = parser.parse_args()
    if not args.input_json.is_file():
       parser.error(
        f"Input file does not exist: {args.input_json}"
       )

    convert_json_to_csv(
        args.input_json, args.output_csv, args.delimiter, args.array_strategy
    )


if __name__ == "__main__":
    main()
