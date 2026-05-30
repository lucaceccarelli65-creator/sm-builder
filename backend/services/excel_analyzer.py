import pandas as pd
from pathlib import Path
from typing import Any


def analyze_excel(file_path: str) -> dict[str, Any]:
    """
    Reads all sheets of an Excel file and returns schema + data profile
    for each sheet: column names, dtypes, sample values, cardinality, nulls.
    """
    xl = pd.ExcelFile(file_path)
    sheets: dict[str, Any] = {}

    for sheet_name in xl.sheet_names:
        df = xl.parse(sheet_name)
        columns = []
        for col in df.columns:
            series = df[col]
            unique_vals = series.dropna().unique()
            n_unique = int(len(unique_vals))
            sample = [_safe(v) for v in unique_vals[:5]]
            columns.append(
                {
                    "name": str(col),
                    "dtype": _map_dtype(series.dtype),
                    "n_rows": int(len(df)),
                    "n_unique": n_unique,
                    "n_null": int(series.isna().sum()),
                    "sample_values": sample,
                }
            )
        sheets[sheet_name] = {
            "n_rows": int(len(df)),
            "n_cols": int(len(df.columns)),
            "columns": columns,
        }

    return {"file": Path(file_path).name, "sheets": sheets}


def _map_dtype(dtype) -> str:
    name = str(dtype)
    if "int" in name:
        return "Integer"
    if "float" in name:
        return "Decimal"
    if "datetime" in name:
        return "DateTime"
    if "bool" in name:
        return "Boolean"
    return "Text"


def _safe(val) -> str:
    try:
        return str(val)
    except Exception:
        return ""
